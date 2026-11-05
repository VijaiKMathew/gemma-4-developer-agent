"""Adversarial regression tests for the second hardening round (2026-11-06).

Covers: malformed bundle configs must raise BundleError (never raw TypeError /
AttributeError / YAMLError), corrupt candidate manifests must be actionable,
symlinked freeze/zip/digest inputs must be refused, non-positive lock pids are
stale, task ids must not traverse paths, and agent patches may not escape the
workspace or create symlinks/submodules.
"""

import inspect
import json

import pytest

from harness import build_submission, fetch_data, grade, submit
from harness.build_submission import BundleError, build_zip, bundle_digest, validate_bundle
from harness.grade import safe_task_id, unsafe_patch_reason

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


def make_bundle(root):
    b = root / "bundle"
    (b / "prompts").mkdir(parents=True)
    (b / "skills" / "swe").mkdir(parents=True)
    (b / "agent.yaml").write_text(AGENT)
    (b / "prompts" / "system.md").write_text("Fix the issue.\n")
    (b / "eval_config.yaml").write_text(EVAL)
    (b / "skills" / "swe" / "SKILL.md").write_text("---\nname: swe\ndescription: test\n---\n")
    return b


# ---------------------------------------------------------------- bundle validation


def test_non_mapping_root_config_is_bundle_error(tmp_path):
    b = make_bundle(tmp_path)
    (b / "agent.yaml").write_text("- not\n- a\n- mapping\n")
    with pytest.raises(BundleError, match="must be a mapping"):
        validate_bundle(b)


def test_non_string_include_is_bundle_error(tmp_path):
    b = make_bundle(tmp_path)
    (b / "agent.yaml").write_text(AGENT.replace("!include prompts/system.md", '!include ""'))
    with pytest.raises(BundleError, match="!include target must be a non-empty string"):
        validate_bundle(b)


@pytest.mark.parametrize(
    "old,new",
    [
        ("tools: [run_command, read_file, get_status, submit_patch]", "tools: 7"),
        ("tools: [run_command, read_file, get_status, submit_patch]", "tools: [{agent_tool: {config_path: 7}}]"),
        ("skills: [skills/swe]", "skills: 7"),
        ("skills: [skills/swe]", "skills: [7]"),
        ("model: gemma-4-31b-it-qat-w4a16-ct", "model: [gemma-4-31b-it-qat-w4a16-ct]"),
        ("generate_content_config: {max_output_tokens: 8192}", "generate_content_config: []"),
        (
            "generate_content_config: {max_output_tokens: 8192}",
            "generate_content_config: {thinking_config: [1]}",
        ),
        (
            "generate_content_config: {max_output_tokens: 8192}",
            "generate_content_config: {max_output_tokens: lots}",
        ),
    ],
)
def test_malformed_agent_config_is_bundle_error(tmp_path, old, new):
    b = make_bundle(tmp_path)
    (b / "agent.yaml").write_text(AGENT.replace(old, new))
    with pytest.raises(BundleError):
        validate_bundle(b)


def test_invalid_eval_yaml_is_bundle_error(tmp_path):
    b = make_bundle(tmp_path)
    (b / "eval_config.yaml").write_text("evaluation: [\n")
    with pytest.raises(BundleError, match="not valid YAML"):
        validate_bundle(b)


def test_python_null_byte_is_bundle_error(tmp_path):
    b = make_bundle(tmp_path)
    (b / "bad.py").write_bytes(b"x = 1\x00\n")
    with pytest.raises(BundleError, match="null bytes"):
        validate_bundle(b)


def test_build_zip_and_digest_reject_symlinks(tmp_path):
    b = make_bundle(tmp_path)
    outside = tmp_path / "secret.txt"
    outside.write_text("credential bytes")
    (b / "leak.txt").symlink_to(outside)
    with pytest.raises(BundleError, match="symlink not allowed"):
        build_zip(b)
    with pytest.raises(BundleError, match="symlink not allowed"):
        bundle_digest(b)


def test_freeze_rejects_symlinked_candidate_dir(tmp_path, monkeypatch):
    cands = tmp_path / "candidates"
    cands.mkdir()
    (cands / "S7").symlink_to(tmp_path / "outside")
    monkeypatch.setattr(build_submission, "CANDIDATES", cands)
    with pytest.raises(BundleError, match="not a regular directory"):
        build_submission.freeze("S7", make_bundle(tmp_path), {"zip_sha256": "a" * 64})


# ---------------------------------------------------------------- submit manifest/lock


@pytest.mark.parametrize(
    "payload,match",
    [
        ("{ not json", "corrupt MANIFEST"),
        (json.dumps({"tag": "S1"}), "no valid zip_sha256"),
        (json.dumps({"tag": "S1", "zip_sha256": "xyz"}), "no valid zip_sha256"),
        (json.dumps({"tag": "S2", "zip_sha256": "a" * 64}), "does not match"),
        (json.dumps(["not", "a", "mapping"]), "must be a JSON object"),
    ],
)
def test_submit_rejects_bad_manifest_before_any_side_effect(tmp_path, monkeypatch, payload, match):
    monkeypatch.setattr(submit, "CANDIDATES", tmp_path)
    cand = tmp_path / "S1"
    (cand / "bundle").mkdir(parents=True)
    (cand / "MANIFEST.json").write_text(payload)
    monkeypatch.setattr(submit, "kaggle", lambda *a, **k: pytest.fail("network used"))
    with pytest.raises(SystemExit, match=match):
        submit.submit("S1", "hypothesis")


def test_submit_rejects_symlinked_candidate_dir(tmp_path, monkeypatch):
    outside = tmp_path / "outside"
    (outside / "bundle").mkdir(parents=True)
    (outside / "MANIFEST.json").write_text(json.dumps({"tag": "S1", "zip_sha256": "a" * 64}))
    (tmp_path / "S1").symlink_to(outside)
    monkeypatch.setattr(submit, "CANDIDATES", tmp_path)
    with pytest.raises(SystemExit, match="not a regular directory"):
        submit.submit("S1", "hypothesis")


def test_lock_treats_nonpositive_pid_as_stale(tmp_path, monkeypatch):
    lock = tmp_path / "build" / "submit.lock"
    monkeypatch.setattr(submit, "LOCK", lock)
    lock.parent.mkdir()
    lock.write_text("0")
    submit.acquire_lock()
    assert lock.exists()
    submit.release_lock()
    assert not lock.exists()


# ---------------------------------------------------------------- task-id traversal


@pytest.mark.parametrize("task_id", ["../escape", "a/b", "/etc/passwd", "", "..", "a..b/c"])
def test_safe_task_id_rejects_traversal(task_id):
    with pytest.raises(ValueError, match="unsafe task id"):
        safe_task_id(task_id)


def test_safe_task_id_accepts_normal_ids():
    assert safe_task_id("rich_3521") == "rich_3521"
    assert safe_task_id("fastapi-13207") == "fastapi-13207"


def test_extract_snapshot_rejects_traversal(tmp_path):
    with pytest.raises(ValueError, match="unsafe task id"):
        grade.extract_snapshot("../escape", tmp_path / "dest", snapshots=tmp_path)


def test_grade_sandbox_rejects_traversal(tmp_path):
    with pytest.raises(ValueError, match="unsafe task id"):
        grade.grade({"instance_id": "../escape", "repo": "r"}, "patch", tmp_path, snapshots=tmp_path)


def test_fetch_snapshots_rejects_traversal(tmp_path, monkeypatch):
    monkeypatch.setattr(fetch_data, "DATA", tmp_path)
    monkeypatch.setattr(fetch_data, "kaggle", lambda *a, **k: pytest.fail("download attempted"))
    with pytest.raises(ValueError, match="unsafe task id"):
        fetch_data.fetch_snapshots(["../escape"])


# ---------------------------------------------------------------- patch safety


NORMAL_PATCH = "diff --git a/x.py b/x.py\n--- a/x.py\n+++ b/x.py\n@@ -1 +1 @@\n-a\n+b\n"


@pytest.mark.parametrize(
    "patch,match",
    [
        (
            "diff --git a/x b/x\n--- a/x\n+++ b/../evil\n@@ -1 +1 @@\n-a\n+b\n",
            "path traversal",
        ),
        (
            "diff --git a/x b/x\n--- /dev/null\n+++ b/../../etc/passwd\n@@ -0,0 +1 @@\n+x\n",
            "path traversal",
        ),
        (
            "diff --git a/l b/l\nnew file mode 120000\n--- /dev/null\n+++ b/l\n@@ -0,0 +1 @@\n+/etc/passwd\n",
            "symlink",
        ),
        (
            "diff --git a/s b/s\nnew file mode 160000\n--- /dev/null\n+++ b/s\n@@ -0,0 +1 @@\n+x\n",
            "submodule",
        ),
    ],
)
def test_unsafe_patch_reason_flags_escapes(patch, match):
    assert match in (unsafe_patch_reason(patch) or "")


def test_normal_patch_is_safe():
    assert unsafe_patch_reason(NORMAL_PATCH) is None


def test_apply_patch_rejects_unsafe_patch_before_touching_git(tmp_path):
    workspace = tmp_path / "ws"
    workspace.mkdir()
    ok, why = grade.apply_patch(
        workspace,
        "diff --git a/x b/x\n--- a/x\n+++ b/../evil\n@@ -1 +1 @@\n-a\n+b\n",
    )
    assert not ok and "unsafe patch rejected" in why
    assert not (tmp_path / "evil").exists()


def test_apply_patch_no_longer_disables_git_path_safety():
    assert "--unsafe-paths" not in inspect.getsource(grade.apply_patch)
    assert "--unsafe-paths" not in inspect.getsource(grade.run_tests)
