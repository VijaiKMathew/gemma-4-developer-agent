"""Tests for the parallel/cached fast paths in verify and local_sandbox."""

from __future__ import annotations

import json
import sys
import tarfile
from pathlib import Path
from types import SimpleNamespace

from harness import build_submission, grade, local_sandbox, verify


def _bundle(tmp_path: Path) -> Path:
    bundle = tmp_path / "bundle"
    bundle.mkdir()
    (bundle / "agent.yaml").write_text("name: test\n")
    return bundle


def test_bundle_digest_tracks_content(tmp_path: Path) -> None:
    bundle = _bundle(tmp_path)
    first = build_submission.bundle_digest(bundle)
    assert first == build_submission.bundle_digest(bundle)
    (bundle / "agent.yaml").write_text("name: changed\n")
    assert build_submission.bundle_digest(bundle) != first


def test_official_check_cache_hit_and_bypass(tmp_path: Path, monkeypatch) -> None:
    bundle = _bundle(tmp_path)
    monkeypatch.setattr(build_submission, "OFFICIAL_CACHE", tmp_path / "cache")
    calls: list[list[str]] = []

    def fake_run(args, **kwargs):
        calls.append(args)
        return SimpleNamespace(returncode=0, stdout='{"tools": ["run_command"]}', stderr="")

    monkeypatch.setattr("harness.official.run", fake_run)
    first = build_submission.official_check(bundle)
    second = build_submission.official_check(bundle)
    assert first == second == {"tools": ["run_command"]}
    assert len(calls) == 1
    third = build_submission.official_check(bundle, use_cache=False)
    assert third == first
    assert len(calls) == 2


def test_verify_parallel_preserves_manifest_order(tmp_path: Path, monkeypatch, capsys) -> None:
    root = tmp_path / "candidates"
    for tag in ("B", "A"):
        d = root / tag
        d.mkdir(parents=True)
        (d / "bundle").mkdir()
        (d / "MANIFEST.json").write_text(json.dumps({"zip_sha256": "f" * 64}))
    monkeypatch.setattr(verify, "CANDIDATES", root)

    def fake_build(agent, out, tag, allow_unproven=False, use_cache=True):
        return {
            "zip_sha256": "f" * 64,
            "models": ["m"],
            "worst_case_hours": 11.25,
            "official": {"tools": ["t"]},
        }

    monkeypatch.setattr(build_submission, "build", fake_build)
    assert verify.main(["--jobs", "2", "--no-cache"]) == 0
    tags = [line.split()[0] for line in capsys.readouterr().out.splitlines()]
    assert tags == ["A", "B"]


def test_grade_sandbox_reuses_and_resets_workspace(tmp_path: Path, monkeypatch) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "pyproject.toml").write_text("[project]\nname='demo'\n")
    (repo / "hello.txt").write_text("base\n")
    snapshots = tmp_path / "snapshots"
    snapshots.mkdir()
    with tarfile.open(snapshots / "t.tgz", "w:gz") as tf:
        tf.add(repo, arcname="repo")

    calls: list[int] = []
    real_extract = grade.extract_snapshot

    def counting_extract(*args, **kwargs):
        calls.append(1)
        return real_extract(*args, **kwargs)

    seen: list[str] = []

    def fake_run_tests(workspace, test_patch, python, timeout=300):
        seen.append((workspace / "hello.txt").read_text())
        return grade.GradeResult(True, 0, "ok", [])

    monkeypatch.setattr(grade, "extract_snapshot", counting_extract)
    monkeypatch.setattr(local_sandbox, "ensure_env", lambda *a, **k: Path(sys.executable))
    monkeypatch.setattr(grade, "run_tests", fake_run_tests)
    patch = "diff --git a/hello.txt b/hello.txt\n--- a/hello.txt\n+++ b/hello.txt\n@@ -1 +1 @@\n-base\n+patched\n"
    task = {"instance_id": "t", "repo": "demo/repo"}
    workdir = tmp_path / "work"
    assert local_sandbox.grade_sandbox(task, patch, workdir, snapshots=snapshots).resolved
    (workdir / "t_sbox" / "repo" / "hello.txt").write_text("dirty\n")
    assert local_sandbox.grade_sandbox(task, patch, workdir, snapshots=snapshots).resolved
    assert len(calls) == 1
    assert seen == ["patched\n", "patched\n"]


def test_regrade_parallel_matches_serial(tmp_path: Path) -> None:
    eval_dir = tmp_path / "eval"
    eval_dir.mkdir()
    rows = [
        {
            "id": "a",
            "repo": "r",
            "agent": {"resolved": True, "exit": 0, "test_output_tail": "1 passed", "patch": "diff --git a/x b/x\n+++ b/x\n"},
            "gold": {"resolved": True},
        },
        {
            "id": "b",
            "repo": "r",
            "agent": {"resolved": False, "exit": 0, "test_output_tail": "1 failed", "patch": "diff --git a/y b/y\n+++ b/y\n"},
            "gold": {"resolved": True},
        },
    ]
    (eval_dir / "per_task.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    (eval_dir / "summary.json").write_text(json.dumps({"tag": "T"}))
    serial = local_sandbox.regrade_kernel_run(eval_dir, run_live_if_snapshot=False, jobs=1)
    parallel = local_sandbox.regrade_kernel_run(eval_dir, run_live_if_snapshot=False, jobs=2)
    assert [r["id"] for r in parallel["rows"]] == [r["id"] for r in serial["rows"]] == ["a", "b"]
    assert parallel == serial
