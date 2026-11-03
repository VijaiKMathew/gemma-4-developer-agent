"""Scorer-like local grading sandbox (macOS-compatible subset).

Answer to "can we get a local score similar to the LB": the LB score needs GPU
inference (impossible locally - AGENTS.md failure log), but the *patch grading*
half of the scorer is CPU-only and reproducible locally with pinned versions.

Divergences from the real scorer are explicit and bounded:
- This Mac is darwin/arm64: the scorer's manylinux wheels cannot be installed,
  so binary pins are re-resolved from PyPI at the SAME version (darwin wheel or
  sdist build). Version drift is prevented on purpose; platform is not.
- Python: the public wheelhouse is pinned to Py 3.12.13 (V31 cp312 wheels),
  while the scorer runs 3.13 - matching the caveat the author of the
  "scorer-LIKE" sandbox published with his own rebuild (thread 751487).

Usage:
    uv run python -m harness.local_sandbox --gold-tonly-build          # per-repo pinned envs
    uv run python -m harness.local_sandbox --task rich_2725 --patch p.diff
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path

from harness import grade, panel as panel_mod

ROOT = Path(__file__).resolve().parent.parent
COMP_WHEELS = ROOT / "data" / "scorerlike" / "competition_wheels"
ZIBI_PINS = ROOT / "data" / "scorerlike" / "pins_from_zibi.json"
ENVS_RL = ROOT / "data" / "envs"  # reuse the same root; env name distinguishes

NATIVE_LINUX = re.compile(r"manylinux|musllinux|linux_x86_64", re.I)

# Zbigniew's scorer-like sandbox adds these to the public wheelhouse (thread 751487):
MISSING_TEST_DEPS = ("inline-snapshot", "dirty-equals", "typing-inspection", "annotated-doc", "pytest-httpbin")


def wheel_pins(wheel_dir: Path = COMP_WHEELS) -> dict[str, str]:
    """pkg -> version for every wheel present in the local competition-wheelhouse copy."""
    pins: dict[str, str] = {}
    for w in sorted(wheel_dir.glob("*.whl")):
        m = re.match(r"^([A-Za-z0-9_.]+?)-([0-9][^-]*)-", w.name)
        if m:
            pins.setdefault(re.sub(r"[-_]+", "-", m.group(1).lower()), m.group(2))
    return pins


def darwin_adaptive(args: list[str], env_python: Path) -> subprocess.CompletedProcess[str] | None:
    """Install a pin list; fall back per-package from local manylinux wheel to PyPI ==version."""
    ok_all = True
    for a in args:
        if isinstance(a, Path) and NATIVE_LINUX.search(a.name):
            r = subprocess.run(["uv", "pip", "install", "--python", str(env_python), str(a)],
                               capture_output=True, text=True, timeout=900, check=False)
            if r.returncode == 0:
                continue
            m = re.match(r"^([A-Za-z0-9_.]+?)-([0-9][^-]*)-", a.name)
            if not m:
                ok_all = False
                continue
            r2 = subprocess.run(
                ["uv", "pip", "install", "--python", str(env_python),
                 f"{m.group(1).replace('_','-')}=={m.group(2)}"],
                capture_output=True, text=True, timeout=900, check=False)
            if r2.returncode != 0:
                ok_all = False
            continue
        r = subprocess.run(["uv", "pip", "install", "--python", str(env_python), str(a)],
                           capture_output=True, text=True, timeout=900, check=False)
        if r.returncode != 0:
            ok_all = False
    return None if ok_all else "some pins failed (see log)"


def ensure_env(repo: str, workspace: Path, pins_file: Path = ZIBI_PINS, timeout: int = 1800) -> Path:
    """Per-repo pinned venv under data/envs/scorerlike__<repo>; mirrors grade.ensure_env's reuse."""
    slug = repo.replace("/", "__")
    env = ENVS_RL / f"scorerlike__{slug}"
    py = env / "bin" / "python"
    marker = env / ".ready"
    if py.exists() and marker.exists():
        return py
    r = subprocess.run(["uv", "venv", "--python", "3.12", str(env)], capture_output=True, text=True, timeout=timeout, check=False)
    if r.returncode != 0:
        raise SystemExit(f"uv venv failed for scorerlike__{slug}: {r.stderr[-400:]}")
    pins = wheel_pins()
    if ZIBI_PINS.exists():
        zibi = json.loads(ZIBI_PINS.read_text(encoding="utf-8"))
        for pkg, vers in zibi.items():
            for v in vers:
                pins.setdefault(pkg, v)
    # Local pure wheels first (exact bytes when compatible), then PyPI ==version fallback.
    args: list[object] = []
    for w in sorted(COMP_WHEELS.glob("*.whl")):
        m = re.match(r"^([A-Za-z0-9_.]+?)-([0-9][^-]*)-", w.name)
        if m and not NATIVE_LINUX.search(w.name) and "py3-none-any" in w.name:
            args.append(w)
    args += [f"{p}=={v}" for p, v in sorted(pins.items())]
    rc = darwin_adaptive(args, py)
    if rc:
        print(f"[warn] {repo}: {rc}", file=sys.stderr)
    rr = subprocess.run(["uv", "pip", "install", "--python", str(py), "-e", str(workspace)],
                        capture_output=True, text=True, timeout=timeout, check=False)
    if rr.returncode != 0:  # rich has no install target; tolerate
        rr2 = subprocess.run(["uv", "pip", "install", "--python", str(py), "-e", f"{workspace}[dev]"],
                             capture_output=True, text=True, timeout=timeout, check=False)
        if rr2.returncode != 0:
            print(f"[warn] {repo}: workspace install failed: {(rr.stderr or rr2.stderr)[-300:]}", file=sys.stderr)
    marker.write_text("ok")
    return py


def grade_sandbox(task: dict, patch: str, workdir: Path, timeout: int = 300) -> grade.GradeResult:
    task_id = task["instance_id"]
    base = workdir / f"{task_id}_sbox"
    workspace = grade.extract_snapshot(task_id, base)
    grade.prepare_baseline(workspace)
    ok, how = grade.apply_patch(workspace, patch)
    if not ok:
        return grade.GradeResult(False, -1, how, [], f"patch failed: {how}")
    protected = [p for p in grade.diff_paths(patch) if grade.is_protected(p)]
    if protected:
        grade.git(workspace, "checkout", "HEAD", "--", *protected)
        grade.git(workspace, "clean", "-f", "--", *protected)
    python = ensure_env(task.get("repo", "repo"), workspace)
    try:
        r = grade.run_tests(workspace, task.get("test_patch", ""), python, timeout=timeout)
    except subprocess.TimeoutExpired:
        return grade.GradeResult(False, -1, "", [], f"pytest timeout > {timeout}s")
    return r


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--task", required=True)
    ap.add_argument("--patch", type=Path)
    ap.add_argument("--gold", action="store_true", help="grade the reference patch instead of --patch")
    ap.add_argument("--workdir", type=Path, default=ROOT / "build" / "scorerlike")
    a = ap.parse_args(argv)
    ids = [a.task] if a.task != "panel" else panel_mod.select("solvable", n=None)
    tasks = panel_mod.load_tasks()
    rows = []
    for tid in ids:
        if tid not in tasks:
            raise SystemExit(f"unknown task {tid}")
        task = tasks[tid]
        patch = task.get("patch", "") if a.gold else (a.patch.read_text() if a.patch else "")
        if not patch:
            raise SystemExit("no patch: pass --patch or use --gold (task[patch] = the reference patch)")
        r = grade_sandbox(task, patch, a.workdir)
        rows.append({"task": tid, "resolved": r.resolved, "exit": r.exit_code, "error": r.error,
                     "tail": (r.output or "")[-400:]})
        print(json.dumps(rows[-1], default=str), flush=True)
    print(json.dumps({"summary": {"tasks": len(rows), "resolved": sum(r["resolved"] for r in rows)}}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
