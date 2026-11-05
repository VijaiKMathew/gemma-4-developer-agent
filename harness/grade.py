"""Local patch grading: extract a snapshot, apply a candidate patch, run the task tests.

This mirrors the scorer's Phase 2 closely enough for local filtering. It is not a
substitute for the 4xL4 kernel: the Kaggle image and wheelhouse are the ground truth.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tarfile
import tempfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent.parent
SNAPSHOTS = ROOT / "data" / "snapshots"
ENVS = ROOT / "data" / "envs"

PROTECTED = (
    re.compile(r"(^|/)tests?/"),
    re.compile(r"(^|/)testing/"),
    re.compile(r"(^|/)test_[^/]*\.py$"),
    re.compile(r"(^|/)[^/]*_test\.py$"),
    re.compile(r"(^|/)(conftest|pytest|tox|setup|sitecustomize|usercustomize)\.py$|(^|/)(pytest|tox)\.ini$|(^|/)setup\.cfg$|(^|/)pyproject\.toml$|\.pth$"),
)
SAFE_TASK_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
UNSAFE_MODE = re.compile(r"\bmode (120000|160000)\b")


def safe_task_id(task_id: object) -> str:
    """Reject task ids that would escape data/snapshots or a build directory."""
    tid = str(task_id or "")
    if not SAFE_TASK_ID.match(tid):
        raise ValueError(f"unsafe task id {tid!r}: must match {SAFE_TASK_ID.pattern}")
    return tid


def _diff_targets(patch: str):
    for line in patch.splitlines():
        if line.startswith(("+++ ", "--- ")):
            target = line[4:].split("\t", 1)[0].strip()
        elif line.startswith(("rename from ", "rename to ")):
            target = line.split(" ", 2)[2].strip()
        else:
            continue
        if target in ("/dev/null", ""):
            continue
        if target.startswith(("a/", "b/")):
            target = target[2:]
        yield target


def unsafe_patch_reason(patch: str) -> str | None:
    """Find paths/modes that could write outside the workspace or plant a symlink."""
    for line in patch.splitlines():
        if line.startswith(("new file mode ", "old mode ", "new mode ")) and UNSAFE_MODE.search(line):
            return f"patch creates a symlink or submodule ({line.strip()})"
    for target in _diff_targets(patch):
        if target.startswith("/") or re.match(r"^[A-Za-z]:[\\/]", target):
            return f"absolute path {target!r}"
        if ".." in PurePosixPath(target.replace("\\", "/")).parts:
            return f"path traversal in {target!r}"
    return None


@dataclass
class GradeResult:
    resolved: bool
    exit_code: int
    output: str
    tests: list[str]
    error: str = ""


def is_protected(path: str) -> bool:
    return any(p.search(path) for p in PROTECTED)


def strip_protected(patch: str) -> str:
    """Drop whole diff sections that touch protected test/config paths."""
    if not patch.strip():
        return ""
    parts = re.split(r"(?m)^diff --git ", patch)
    kept: list[str] = []
    header = ""
    if parts and not parts[0].startswith("diff --git"):
        header = parts[0]
        parts = parts[1:]
    for part in parts:
        m = re.search(r"^\+\+\+ b/(.+)$", part, re.MULTILINE)
        target = m.group(1) if m else ""
        if not is_protected(target):
            kept.append("diff --git " + part)
    return header + "".join(kept)


def diff_paths(patch: str) -> list[str]:
    return re.findall(r"(?m)^\+\+\+ b/(.+)$", patch)


def paths_from_test_patch(test_patch: str) -> list[str]:
    paths = [p for p in diff_paths(test_patch) if is_protected(p)]
    # Prefer real test modules; fall back to any protected path that looks like a test.
    tests = [p for p in paths if p.endswith(".py")]
    return sorted(dict.fromkeys(tests or paths))


def find_workspace(root: Path) -> Path:
    if (root / ".git").exists() or (root / "pyproject.toml").exists() or (root / "setup.py").exists():
        return root
    children = [p for p in root.iterdir() if p.is_dir()]
    for child in children:
        if (child / ".git").exists() or (child / "pyproject.toml").exists() or (child / "setup.py").exists():
            return child
    return children[0] if len(children) == 1 else root


def extract_snapshot(task_id: str, dest: Path, snapshots: Path = SNAPSHOTS) -> Path:
    task_id = safe_task_id(task_id)
    tgz = snapshots / f"{task_id}.tgz"
    if not tgz.exists():
        raise FileNotFoundError(f"missing snapshot {tgz}; run harness.fetch_data --snapshots {task_id}")
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    with tarfile.open(tgz) as tf:
        tf.extractall(dest, filter="data")
    return find_workspace(dest)


def git(workspace: Path, *args: str, check: bool = False) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", *args], cwd=workspace, capture_output=True, text=True, check=check)


def prepare_baseline(workspace: Path) -> None:
    if not (workspace / ".git").exists():
        git(workspace, "init", "-q")
    git(workspace, "add", "-A")
    git(workspace, "commit", "-m", "baseline", "--allow-empty", "-q")


def capture_patch(workspace: Path) -> str:
    git(workspace, "add", "-N", ".")
    r = git(workspace, "diff", "--binary", "HEAD")
    return strip_protected(r.stdout)


def normalize_patch_newline(patch: str) -> str:
    """Ensure non-empty unified diffs end with a trailing newline (tasks.jsonl strips trailing newlines)."""
    if not patch or not patch.strip():
        return ""
    return patch.rstrip("\n") + "\n"


def apply_patch(workspace: Path, patch: str) -> tuple[bool, str]:
    patch = normalize_patch_newline(patch)
    if not patch:
        return False, "empty patch"
    reason = unsafe_patch_reason(patch)
    if reason:
        return False, f"unsafe patch rejected: {reason}"
    with tempfile.NamedTemporaryFile(
        "w", prefix="_candidate.", suffix=".patch", dir=workspace.parent, delete=False, encoding="utf-8"
    ) as f:
        f.write(patch)
        pf = Path(f.name)
    try:
        last = ""
        for args in (
            ["apply", "-p1", str(pf)],
            ["apply", "-p1", "-3", str(pf)],
            ["apply", "-p1", "--ignore-space-change", "--ignore-whitespace", str(pf)],
        ):
            r = git(workspace, *args)
            if r.returncode == 0:
                return True, "git apply"
            last = r.stderr
        r = subprocess.run(["patch", "-p1", "--batch", "--forward", "-i", str(pf)], cwd=workspace, capture_output=True, text=True, check=False)
        if r.returncode == 0:
            return True, "patch"
        return False, (last + r.stderr)[-2000:]
    finally:
        pf.unlink(missing_ok=True)


def ensure_env(repo: str, workspace: Path, timeout: int = 900) -> Path:
    """Create (once) a per-repo venv with the package and pytest installed."""
    slug = repo.replace("/", "__")
    env = ENVS / slug
    py = env / "bin" / "python"
    marker = env / ".ready"
    if py.exists() and marker.exists():
        return py
    env.parent.mkdir(parents=True, exist_ok=True)
    if not py.exists():
        subprocess.run(["uv", "venv", "--python", "3.13", str(env)], check=True, timeout=timeout)
    # Common test dependencies observed in the four competition repos (including typing-inspection,
    # pytest-httpbin for psf/requests, and pygments==2.13.0 for Textualize/rich ANSI snapshots).
    test_deps = [
        "pytest", "pytest-asyncio", "pytest-mock", "pytest-timeout", "pytest-httpbin", "httpx", "anyio", "trio",
        "dirty-equals", "inline-snapshot", "typing-inspection", "python-multipart", "typer", "sqlmodel",
        "sqlalchemy", "aiosqlite", "passlib", "pyjwt", "email-validator", "ujson", "orjson", "flask", "requests",
        "trustme",
    ]
    if "rich" in repo.lower():
        test_deps.append("pygments==2.13.0")
    subprocess.run(["uv", "pip", "install", "--python", str(py), *test_deps], capture_output=True, text=True, timeout=timeout, check=False)
    for args in (["-e", f"{workspace}[all]"], ["-e", f"{workspace}[dev]"], ["-e", str(workspace)]):
        r = subprocess.run(["uv", "pip", "install", "--python", str(py), *args], capture_output=True, text=True, timeout=timeout, check=False)
        if r.returncode == 0:
            break
    marker.write_text("ok")
    return py


def workspace_pythonpath(workspace: Path) -> str:
    """Include workspace/src before workspace when a src/ layout exists (e.g. psf/requests)."""
    ws = workspace.resolve() if workspace.exists() else workspace
    src = ws / "src"
    if src.is_dir():
        return f"{src}{os.pathsep}{ws}"
    return str(ws)


def run_tests(workspace: Path, test_patch: str, python: Path, timeout: int = 300) -> GradeResult:
    test_patch = normalize_patch_newline(test_patch)
    paths = paths_from_test_patch(test_patch)
    if not paths:
        return GradeResult(False, -1, "", [], "no test paths in test_patch")
    with tempfile.NamedTemporaryFile(
        "w", prefix="_test.", suffix=".patch", dir=workspace.parent, delete=False, encoding="utf-8"
    ) as f:
        f.write(test_patch)
        pf = Path(f.name)
    try:
        r = git(workspace, "apply", "-p1", str(pf))
        if r.returncode != 0:
            r = subprocess.run(["patch", "-p1", "--batch", "--forward", "-i", str(pf)], cwd=workspace, capture_output=True, text=True, check=False)
            if r.returncode != 0:
                return GradeResult(False, r.returncode, (r.stdout + r.stderr)[-4000:], paths, "test patch failed")
        env = {**os.environ, "PYTHONPATH": workspace_pythonpath(workspace), "PYTHONNOUSERSITE": "1"}
        cmd = [str(python), "-m", "pytest", *paths, "-x", "-q", "-p", "no:cacheprovider", "-o", "addopts=", "-o", "asyncio_default_fixture_loop_scope=function", "-W", "ignore::DeprecationWarning", "-W", "ignore::PendingDeprecationWarning", "-W", "ignore::pytest.PytestConfigWarning", "-W", "ignore::pytest.PytestRemovedIn10Warning"]
        r = subprocess.run(cmd, cwd=workspace, capture_output=True, text=True, timeout=timeout, env=env, check=False)
        out = (r.stdout + r.stderr)[-8000:]
        return GradeResult(r.returncode == 0, r.returncode, out, paths)
    finally:
        pf.unlink(missing_ok=True)


def grade(task: dict, agent_patch: str, workdir: Path, snapshots: Path = SNAPSHOTS, timeout: int = 300) -> GradeResult:
    task_id = safe_task_id(task["instance_id"])
    base = workdir / f"{task_id}_grade"
    workspace = extract_snapshot(task_id, base, snapshots)
    prepare_baseline(workspace)
    ok, how = apply_patch(workspace, agent_patch)
    if not ok:
        return GradeResult(False, -1, how, [], f"agent patch failed: {how}")
    # Reset protected files to baseline before applying the hidden test patch.
    protected = [p for p in diff_paths(agent_patch) if is_protected(p)]
    if protected:
        git(workspace, "checkout", "HEAD", "--", *protected)
        git(workspace, "clean", "-f", "--", *protected)
    python = ensure_env(task.get("repo", "repo"), workspace)
    return run_tests(workspace, task.get("test_patch", ""), python, timeout=timeout)


def main() -> int:
    import argparse

    ap = argparse.ArgumentParser(description="Grade a saved patch against one task.")
    ap.add_argument("task_id")
    ap.add_argument("patch", type=Path)
    ap.add_argument("--snapshots", type=Path, default=SNAPSHOTS)
    ap.add_argument("--workdir", type=Path, default=ROOT / "build" / "grade")
    a = ap.parse_args()
    task = json.loads(next(l for l in (ROOT / "data" / "raw" / "tasks.jsonl").read_text().splitlines() if json.loads(l)["instance_id"] == a.task_id))
    r = grade(task, a.patch.read_text(), a.workdir, a.snapshots)
    print(json.dumps({"resolved": r.resolved, "exit": r.exit_code, "tests": r.tests, "error": r.error, "output": r.output[-3000:]}, indent=1))
    return 0 if r.resolved else 1


if __name__ == "__main__":
    raise SystemExit(main())
