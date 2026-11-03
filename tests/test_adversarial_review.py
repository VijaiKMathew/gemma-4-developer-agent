"""Adversarial regression tests for the submission pipeline (2026-11-03 review).

Covers: symlinked bundle sources, tag path traversal, budget-gate bypasses
(negative/non-numeric budgets, empty or stale measured summaries), zip
byte-reproducibility, submission race locking, pending-submission parsing,
ledger corruption, and pipeline misdownload guards.
"""

import csv
import hashlib
import io
import json
import os
import zipfile
from pathlib import Path

import pytest

from harness import build_submission, guard, ledger, pipeline, submit, sync
from harness.build_submission import BundleError, safe_tag, stage, validate_bundle

AGENT = """name: t
model: gemma-4-31b-it-qat-w4a16-ct
instruction: !include prompts/system.md
tools: [run_command, read_file, get_status, submit_patch]
skills: [skills/swe]
generate_content_config: {max_output_tokens: 8192}
"""

EVAL = """evaluation:
  max_time_minutes: 5.0
  timeout_seconds: 60
  max_tool_calls: 20
  max_turns: 60
"""


def make_bundle(root: Path) -> Path:
    b = root / "bundle"
    (b / "prompts").mkdir(parents=True)
    (b / "skills" / "swe").mkdir(parents=True)
    (b / "agent.yaml").write_text(AGENT)
    (b / "prompts" / "system.md").write_text("Fix the issue.\n")
    (b / "eval_config.yaml").write_text(EVAL)
    (b / "skills" / "swe" / "SKILL.md").write_text("---\nname: swe\ndescription: test\n---\n")
    return b


# ---------------------------------------------------------------- build_submission


def test_stage_refuses_symlinked_file(tmp_path):
    agent = tmp_path / "agent"
    agent.mkdir()
    (agent / "agent.yaml").write_text("name: t\n")
    secret = tmp_path / "secret.md"
    secret.write_text("credential bytes")
    (agent / "system.md").symlink_to(secret)
    with pytest.raises(BundleError, match="symlink in agent source"):
        stage(agent, tmp_path / "out" / "submission")


def test_dangling_symlink_is_bundle_error_not_crash(tmp_path):
    b = make_bundle(tmp_path)
    (b / "dead.md").symlink_to(tmp_path / "nowhere")
    with pytest.raises(BundleError, match="symlink not allowed"):
        validate_bundle(b)


@pytest.mark.parametrize("tag", ["../pwned", "a/b", "", ".hidden", "S" * 33, "..", "S5;rm"])
def test_safe_tag_rejects_traversal(tag):
    with pytest.raises(BundleError, match="invalid tag"):
        safe_tag(tag)


@pytest.mark.parametrize("tag", ["S5", "E4B", "dev", "S-1.2"])
def test_safe_tag_accepts_normal_tags(tag):
    assert safe_tag(tag) == tag


def test_freeze_rejects_traversal_tag(tmp_path, monkeypatch):
    monkeypatch.setattr(build_submission, "CANDIDATES", tmp_path / "candidates")
    staged = make_bundle(tmp_path)
    with pytest.raises(BundleError, match="invalid tag"):
        build_submission.freeze("../escape", staged, {"zip_sha256": "a" * 64})


def test_freeze_recovers_from_partial_freeze(tmp_path, monkeypatch):
    cands = tmp_path / "candidates"
    monkeypatch.setattr(build_submission, "CANDIDATES", cands)
    staged = make_bundle(tmp_path)
    (cands / "S7" / "bundle" / "leftover").parent.mkdir(parents=True)
    (cands / "S7" / "bundle" / "leftover").write_text("partial crash artifact")
    build_submission.freeze("S7", staged, {"zip_sha256": "b" * 64})
    assert (cands / "S7" / "MANIFEST.json").exists()
    assert not (cands / "S7" / "bundle" / "leftover").exists()


def test_freeze_corrupt_manifest_is_actionable(tmp_path, monkeypatch):
    cands = tmp_path / "candidates"
    monkeypatch.setattr(build_submission, "CANDIDATES", cands)
    (cands / "S8").mkdir(parents=True)
    (cands / "S8" / "MANIFEST.json").write_text("{ not json")
    with pytest.raises(BundleError, match="corrupt MANIFEST"):
        build_submission.freeze("S8", make_bundle(tmp_path), {"zip_sha256": "c" * 64})


def test_negative_budget_rejected(tmp_path):
    b = make_bundle(tmp_path)
    (b / "eval_config.yaml").write_text(EVAL.replace("5.0", "-5.0"))
    with pytest.raises(BundleError, match="out of range"):
        validate_bundle(b)


def test_non_numeric_budget_is_bundle_error(tmp_path):
    b = make_bundle(tmp_path)
    (b / "eval_config.yaml").write_text(EVAL.replace("max_time_minutes: 5.0", "max_time_minutes: soon"))
    with pytest.raises(BundleError, match="must be a number"):
        validate_bundle(b)


def test_non_mapping_eval_config_is_bundle_error(tmp_path):
    b = make_bundle(tmp_path)
    (b / "eval_config.yaml").write_text("evaluation: 60\n")
    with pytest.raises(BundleError, match="must be a mapping"):
        validate_bundle(b)


def test_bad_sampling_number_is_bundle_error(tmp_path):
    b = make_bundle(tmp_path)
    (b / "agent.yaml").write_text(AGENT.replace("max_output_tokens: 8192", "max_output_tokens: lots"))
    with pytest.raises(BundleError, match="must be a number"):
        validate_bundle(b)


def test_zip_ordering_is_posix_stable_and_marked_unix(tmp_path):
    b = tmp_path / "z"
    (b / "a").mkdir(parents=True)
    (b / "a.py").write_text("print(1)\n")
    (b / "a" / "b.yaml").write_text("x: 1\n")
    data = build_submission.build_zip(b)
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        names = z.namelist()
        assert names == sorted(names) == ["a.py", "a/b.yaml"]
        assert all(i.create_system == 3 for i in z.infolist())


def test_zip_reproducible_under_renamed_dirs(tmp_path):
    b = make_bundle(tmp_path)
    assert hashlib.sha256(build_submission.build_zip(b)).hexdigest() == hashlib.sha256(
        build_submission.build_zip(make_bundle(tmp_path / "again"))
    ).hexdigest()


# ---------------------------------------------------------------------- guard/submit


def test_guard_from_summary_requires_positive_mean(tmp_path):
    empty = tmp_path / "summary.json"
    empty.write_text(json.dumps({"n": 0}))
    g = guard.from_summary(empty)
    assert g["ok"] is False and g["mean_agent_s"] is None
    flag = tmp_path / "flag.json"
    flag.write_text(json.dumps({"agent_phase_s_mean": True}))
    assert guard.from_summary(flag)["ok"] is False


def test_guard_projection_includes_fixed_setup():
    mean = 298.5
    assert round(guard.measured_hours(mean), 2) == 11.20
    assert guard.measured_hours(mean) > guard.projected_hours(mean)


def test_budget_gate_refuses_unmeasurable_summary(tmp_path):
    s = tmp_path / "summary.json"
    s.write_text(json.dumps({"n": 0}))
    ok, _why = submit.budget_gate({"worst_case_hours": 17.25}, s)
    assert not ok


def test_budget_gate_refuses_garbage_summary(tmp_path):
    s = tmp_path / "summary.json"
    s.write_text("not json at all")
    ok, _why = submit.budget_gate({"worst_case_hours": 17.25}, s)
    assert not ok and "unreadable" in _why


def test_budget_gate_measured_cap_is_11h(tmp_path):
    s = tmp_path / "summary.json"
    s.write_text(json.dumps({"agent_phase_s_mean": 298.5}))
    ok, _ = submit.budget_gate({"worst_case_hours": 17.25}, s)
    assert not ok
    s.write_text(json.dumps({"agent_phase_s_mean": 277.0}))
    ok, _ = submit.budget_gate({"worst_case_hours": 17.25}, s)
    assert ok


def test_pending_ignores_junk_and_headerless_lines(monkeypatch):
    table = (
        "Fetching 3 submissions...\n"
        "ref,fileName,date,status\n"
        "1,submission.zip,2026-11-03,SubmissionStatus.PENDING\n"
        "\n"
        "You have 5 submissions left today.\n"
    )
    monkeypatch.setattr(submit, "kaggle", lambda *a, **k: table)
    pend = submit.pending()
    assert pend == ["submission.zip 2026-11-03"]


def test_pending_treats_unknown_status_as_pending(monkeypatch):
    table = "ref,fileName,date,status\n7,submission.zip,2026-11-03,SubmissionStatus.RUNNING\n"
    monkeypatch.setattr(submit, "kaggle", lambda *a, **k: table)
    assert len(submit.pending()) == 1


def test_lock_refuses_live_holder(tmp_path, monkeypatch):
    lock = tmp_path / "build" / "submit.lock"
    monkeypatch.setattr(submit, "LOCK", lock)
    lock.parent.mkdir()
    lock.write_text(str(os.getpid()))
    with pytest.raises(SystemExit, match="another submit holds"):
        submit.acquire_lock()
    lock.write_text("999999999")  # stale pid
    submit.acquire_lock()
    submit.release_lock()
    assert not lock.exists()


def test_submit_rejects_bad_tag_before_any_side_effect(tmp_path, monkeypatch):
    monkeypatch.setattr(submit, "CANDIDATES", tmp_path)
    monkeypatch.setattr(submit, "kaggle", lambda *a, **k: pytest.fail("network used"))
    with pytest.raises(SystemExit, match="invalid tag"):
        submit.submit("../../etc/passwd", "h")
    with pytest.raises(SystemExit, match="no frozen candidate"):
        submit.submit("S9", "h")


# ---------------------------------------------------------------------- pipeline


def _fake_kaggle_writes(payload: dict | None):
    def fake(*args: str, **kw: object) -> str:
        if args[:2] == ("kernels", "output"):
            out = Path(args[args.index("-p") + 1])
            (out / "agent_eval").mkdir(parents=True, exist_ok=True)
            if payload is not None:
                (out / "agent_eval" / "summary.json").write_text(json.dumps(payload))
        return ""

    return fake


def test_download_refuses_mismatched_tag(tmp_path, monkeypatch):
    monkeypatch.setattr(pipeline, "BUILD", tmp_path)
    stale = tmp_path / "kernel_S5" / "agent_eval"
    stale.mkdir(parents=True)
    (stale / "summary.json").write_text(json.dumps({"tag": "S5", "agent_phase_s_mean": 5}))
    monkeypatch.setattr(pipeline, "kaggle", _fake_kaggle_writes({"tag": "S4", "agent_phase_s_mean": 100}))
    with pytest.raises(RuntimeError, match="never matched tag S5"):
        pipeline.download("S5", retries=2, retry_delay_s=0)
    assert json.loads((stale / "summary.json").read_text())["tag"] == "S5"


def test_download_requires_summary(tmp_path, monkeypatch):
    monkeypatch.setattr(pipeline, "BUILD", tmp_path)
    monkeypatch.setattr(pipeline, "kaggle", _fake_kaggle_writes(None))
    with pytest.raises(RuntimeError, match="cannot read"):
        pipeline.download("S6", retries=1, retry_delay_s=0)
    assert not (tmp_path / "kernel_S6").exists()


def test_download_swaps_verified_results(tmp_path, monkeypatch):
    monkeypatch.setattr(pipeline, "BUILD", tmp_path)
    old = tmp_path / "kernel_S2" / "agent_eval"
    old.mkdir(parents=True)
    (old / "summary.json").write_text(json.dumps({"tag": "S2", "agent_phase_s_mean": 900}))
    (old / "stale.log").write_text("old")
    monkeypatch.setattr(pipeline, "kaggle", _fake_kaggle_writes({"tag": "S2", "agent_phase_s_mean": 100}))
    out = pipeline.download("S2", retries=1, retry_delay_s=0)
    assert json.loads((out / "agent_eval" / "summary.json").read_text())["agent_phase_s_mean"] == 100
    assert not (out / "agent_eval" / "stale.log").exists()
    assert not (tmp_path / "kernel_S2.new").exists()


def test_download_sanitizes_evil_tag(tmp_path, monkeypatch):
    monkeypatch.setattr(pipeline, "BUILD", tmp_path)
    monkeypatch.setattr(pipeline, "kaggle", _fake_kaggle_writes({"tag": "../../escape"}))
    out = pipeline.download("../../escape", retries=1, retry_delay_s=0)
    assert out.parent == tmp_path


# ---------------------------------------------------------------------- sync/ledger


def test_sync_prefers_scored_submission_over_newer_unscored(tmp_path):
    runs = tmp_path / "runs.csv"
    runs.write_text(
        "date,experiment_id,config_hash,public_score,status,notes\n2026-11-01 00:00,S5,abc,,PENDING,kernel v9; h\n"
    )
    subs = [
        {"ref": "2", "description": "S5 sha=abc | resubmit", "status": "SubmissionStatus.COMPLETE", "publicScore": ""},
        {"ref": "1", "description": "S5 sha=abc | first", "status": "SubmissionStatus.COMPLETE", "publicScore": "63.3"},
    ]
    assert sync.update(runs, subs) == 1
    row = next(csv.DictReader(runs.open()))
    assert row["status"] == "COMPLETE" and row["public_score"] == "63.3"


def test_sync_ignores_path_like_tags(tmp_path):
    runs = tmp_path / "runs.csv"
    runs.write_text(
        "date,experiment_id,config_hash,public_score,status,notes\n2026-11-01 00:00,S5,abc,,PENDING,k\n"
    )
    subs = [{"description": "../../.ssh/id_rsa sha=x", "status": "SubmissionStatus.COMPLETE", "publicScore": "9"}]
    assert sync.update(runs, subs) == 0
    assert "PENDING" in runs.read_text()


def test_sync_failure_leaves_ledger_intact(tmp_path):
    runs = tmp_path / "runs.csv"
    original = "date,experiment_id,config_hash,public_score,status,notes\n2026-11-01 00:00,S5,abc,,PENDING,k,extra\n"
    runs.write_text(original)
    subs = [{"description": "S5 sha=abc | h", "status": "SubmissionStatus.COMPLETE", "publicScore": "10"}]
    with pytest.raises(ValueError):
        sync.update(runs, subs)
    assert runs.read_text() == original


def test_tags_tolerates_ragged_rows(tmp_path, monkeypatch):
    runs = tmp_path / "runs.csv"
    monkeypatch.setattr(ledger, "RUNS", runs)
    runs.write_text("date,experiment_id,config_hash,public_score,status,notes\n2026-11-01,S5,abc\n2026-11-02,,,,,\n")
    assert ledger.tags() == {"S5"}


def test_tags_refuses_headerless_ledger(tmp_path, monkeypatch):
    runs = tmp_path / "runs.csv"
    monkeypatch.setattr(ledger, "RUNS", runs)
    runs.write_text("garbage without a header\n")
    with pytest.raises(RuntimeError, match="experiment_id"):
        ledger.tags()
