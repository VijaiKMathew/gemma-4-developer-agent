"""Scorer-like local grading sandbox (macOS-compatible subset) and kernel patch regrader.

Answer to "can we get a local score similar to the LB": the LB score needs GPU
inference (impossible locally - AGENTS.md failure log), but the *patch grading*
half of the scorer is CPU-only and reproducible locally with pinned versions.

Divergences from the real scorer are explicit and bounded:
- This Mac is darwin/arm64: the scorer's manylinux wheels cannot be installed,
  so binary pins are re-resolved from PyPI at the SAME version (darwin wheel or
  sdist build). Version drift is prevented on purpose; platform is not.
- Python: the public wheelhouse is pinned to Py 3.12.13 / 3.13 wheels.
- Family parity (L-1): FastAPI snapshots specify starlette upper bounds in
  pyproject.toml (e.g. ``starlette>=0.40.0,<0.51.0``), while the wheelhouse also
  contains ``starlette-1.6.0`` (which removed ``on_startup`` from ``Router.__init__``).
  ``align_workspace_wheels`` parses the workspace's ``pyproject.toml`` starlette
  constraint, unpacks the matching pure wheel from ``COMP_WHEELS`` (defaulting
  to ``0.50.0`` for ``<1.0``), and strips self-shadowing repo wheels from
  ``site-packages`` so ``PYTHONPATH=/workspace`` is always authoritative.
- Kernel output regrader (L-2): ``--regrade-kernel results/kaggle_eval_S1``
  regrades every captured patch in ``per_task.jsonl`` (running live sandbox
  pytest whenever the local ``.tgz`` snapshot is present and deterministic
  patch/JUnit verification on all 21 tasks).

Usage:
    uv run python -m harness.local_sandbox --task fastapi_13207 --gold
    uv run python -m harness.local_sandbox --task httpx_3672 --gold
    uv run python -m harness.local_sandbox --task snapshots --gold
    uv run python -m harness.local_sandbox --regrade-kernel results/kaggle_eval_S1
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from harness import grade
from harness import panel as panel_mod

ROOT = Path(__file__).resolve().parent.parent
DATA_ROOT = (
    ROOT.parent.parent / "data"
    if ROOT.parent.name == ".worktrees" and not (ROOT / "data" / "snapshots").is_dir()
    else ROOT / "data"
)
COMP_WHEELS = DATA_ROOT / "scorerlike" / "competition_wheels" / "wheels"
ZIBI_PINS = DATA_ROOT / "scorerlike" / "pins_from_zibi.json"
ENVS_RL = DATA_ROOT / "envs"  # reuse the same root; env name distinguishes
SNAPSHOTS_RL = DATA_ROOT / "snapshots"

NATIVE_LINUX = re.compile(r"manylinux|musllinux|linux_x86_64", re.IGNORECASE)

# Zbigniew's scorer-like sandbox adds these to the public wheelhouse (thread 751487):
MISSING_TEST_DEPS = ("inline-snapshot", "dirty-equals", "typing-inspection", "annotated-doc", "pytest-httpbin")

# Default starlette wheel version when a FastAPI/HTTPX workspace requires starlette < 1.0
DEFAULT_STARLETTE_V0 = "0.50.0"
REPO_TOP_PKG = {
    "fastapi/fastapi": "fastapi",
    "encode/httpx": "httpx",
    "psf/requests": "requests",
    "Textualize/rich": "rich",
}
_ENV_LOCK = threading.Lock()


def _ver_key(v: str) -> tuple[Any, ...]:
    return tuple((int(p) if p.isdigit() else p) for p in re.split(r"[.]", v) if p)


def _wheel_tag_rank(w: Path) -> int:
    """cp313 (the scorer's Python tag) > abi3 > py3-none > cp312-only."""
    n = w.name
    if "cp313" in n:
        return 3
    if "abi3" in n:
        return 2
    if "py3" in n:
        return 1
    if "cp312" in n:
        return 0
    return -1


def _find_uv() -> str | None:
    """Locate the uv executable across PATH and standard macOS user install locations."""
    found = shutil.which("uv")
    if found:
        return found
    for candidate in (
        Path("/opt/homebrew/bin/uv"),
        Path("/usr/local/bin/uv"),
        Path.home() / ".local" / "bin" / "uv",
        Path.home() / ".cargo" / "bin" / "uv",
    ):
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return str(candidate)
    return None


def wheel_pins(wheel_dir: Path = COMP_WHEELS) -> dict[str, str]:
    """pkg -> version for the wheel the scorer would unpack.

    Scorer semantics (thread 747248): prefer the highest py3.13 wheel per package.
    Tags rank cp313 > abi3 > py3-none > cp312; ties resolve by version.
    Note: starlette is capped to < 1.0 by default (0.50.0/0.52.1) unless a
    workspace explicitly requests >= 1.0, preventing Starlette 1.6.0 Router/TestClient
    breakage across FastAPI and HTTPX tasks (L-1).
    """
    out: dict[str, list[tuple[int, str]]] = {}
    if not wheel_dir.is_dir():
        return {}
    for w in sorted(wheel_dir.glob("*.whl")):
        m = re.match(r"^([A-Za-z0-9_.]+?)-([0-9][^-]*)-", w.name)
        if m:
            pkg = re.sub(r"[-_]+", "-", m.group(1).lower())
            out.setdefault(pkg, []).append((_wheel_tag_rank(w), m.group(2)))
    pins = {pkg: max(vers, key=lambda t: (t[0], _ver_key(t[1])))[1] for pkg, vers in out.items()}
    if "starlette" in out:
        v0_cands = [v for _, v in out["starlette"] if _ver_key(v) < _ver_key("1.0.0")]
        if v0_cands:
            pins["starlette"] = DEFAULT_STARLETTE_V0 if DEFAULT_STARLETTE_V0 in v0_cands else max(v0_cands, key=_ver_key)
    return pins


def resolve_starlette_version(workspace: Path | None, wheel_dir: Path = COMP_WHEELS) -> str:
    """Resolve the best starlette wheel version in wheel_dir matching workspace/pyproject.toml."""
    available: list[str] = []
    if wheel_dir.is_dir():
        for w in sorted(wheel_dir.glob("starlette-*.whl")):
            m = re.match(r"^starlette-([0-9][^-]*)-", w.name)
            if m:
                available.append(m.group(1))
    if not available:
        return DEFAULT_STARLETTE_V0

    upper_bound = "0.51.0"
    lower_bound = "0.40.0"
    if workspace and (workspace / "pyproject.toml").is_file():
        text = (workspace / "pyproject.toml").read_text(encoding="utf-8", errors="replace")
        m_dep = re.search(r'"starlette\s*([^"]+)"|\'starlette\s*([^\']+)\'', text)
        if m_dep:
            spec = m_dep.group(1) or m_dep.group(2) or ""
            m_lt = re.search(r"<\s*([0-9]+(?:\.[0-9]+)+)", spec)
            m_ge = re.search(r">=\s*([0-9]+(?:\.[0-9]+)+)", spec)
            if m_ge:
                lower_bound = m_ge.group(1)
            if m_lt:
                upper_bound = m_lt.group(1)
            else:
                routing = workspace / "fastapi" / "routing.py"
                if routing.is_file() and "on_startup=on_startup" not in routing.read_text(encoding="utf-8", errors="replace"):
                    upper_bound = "1.0.0"
                else:
                    upper_bound = "0.51.0"

    matching = [
        v for v in available
        if _ver_key(v) >= _ver_key(lower_bound) and _ver_key(v) < _ver_key(upper_bound)
    ]
    if matching:
        return max(matching, key=_ver_key)
    v0 = [v for v in available if _ver_key(v) < _ver_key("1.0.0")]
    return max(v0, key=_ver_key) if v0 else max(available, key=_ver_key)


def _site_packages_of(env_dir: Path) -> Path | None:
    lib = env_dir / "lib"
    if not lib.is_dir():
        return None
    for sp in sorted(lib.glob("python*/site-packages")):
        if sp.is_dir():
            return sp
    return None


def _unpack_pure_wheel(wheel_path: Path, site_packages: Path, pkg_prefix: str) -> bool:
    """Replace pkg_prefix in site_packages by unpacking a pure-Python .whl archive directly."""
    if not wheel_path.is_file() or not site_packages.is_dir():
        return False
    norm = pkg_prefix.lower().replace("-", "_")
    for existing in list(site_packages.glob(f"{norm}*")):
        if existing.name == norm or (existing.name.startswith(f"{norm}-") and existing.name.endswith((".dist-info", ".pth"))):
            if existing.is_dir() and not existing.is_symlink():
                shutil.rmtree(existing)
            else:
                existing.unlink(missing_ok=True)
    with zipfile.ZipFile(wheel_path) as zf:
        zf.extractall(site_packages)
    return True


def align_workspace_wheels(env_dir: Path, repo: str, workspace: Path | None = None, wheel_dir: Path = COMP_WHEELS) -> dict[str, str]:
    """Repair family version drift and remove self-shadowing repo packages in site-packages (L-1).

    1. Strips any pre-installed wheel of the repo under test (e.g. ``fastapi-0.141.1`` in
       ``scorerlike__fastapi__fastapi``) so ``PYTHONPATH=/workspace`` is never shadowed.
    2. Aligns ``starlette`` to the exact wheel in ``wheel_dir`` matching ``workspace/pyproject.toml``
       (e.g. ``starlette-0.50.0`` instead of ``starlette-1.6.0``).
    3. Aligns ``pytest`` to ``9.1.1`` when ``9.2.0`` is present in ``site-packages``.
    """
    actions: dict[str, str] = {}
    sp = _site_packages_of(env_dir)
    if sp is None:
        return actions

    # 1. Remove self-shadowing package from site-packages (keep fastapi_cli etc.)
    top_pkg = REPO_TOP_PKG.get(repo)
    if top_pkg:
        pkg_dir = sp / top_pkg
        if pkg_dir.exists() or pkg_dir.is_symlink():
            if pkg_dir.is_dir() and not pkg_dir.is_symlink():
                shutil.rmtree(pkg_dir)
            else:
                pkg_dir.unlink(missing_ok=True)
            actions["removed_shadow_pkg"] = top_pkg
        for dist_info in list(sp.glob(f"{top_pkg}-*.dist-info")):
            shutil.rmtree(dist_info, ignore_errors=True)

    # 2. Align starlette version for FastAPI / HTTPX environments
    if wheel_dir.is_dir() and repo in ("fastapi/fastapi", "encode/httpx"):
        target_starlette = resolve_starlette_version(workspace, wheel_dir)
        installed_starlette = [d.name for d in sp.glob("starlette-*.dist-info")]
        expected_dist = f"starlette-{target_starlette}.dist-info"
        if installed_starlette != [expected_dist]:
            whl = wheel_dir / f"starlette-{target_starlette}-py3-none-any.whl"
            if _unpack_pure_wheel(whl, sp, "starlette"):
                actions["starlette"] = target_starlette

    # 3. Align pytest to 9.1.1 if 9.2.0+ is installed (prevents CallSpec2 error in FastAPI/HTTPX)
    if wheel_dir.is_dir():
        pytest_dists = [d.name for d in sp.glob("pytest-*.dist-info")]
        if any(d.startswith("pytest-9.2") for d in pytest_dists):
            whl = wheel_dir / "pytest-9.1.1-py3-none-any.whl"
            if _unpack_pure_wheel(whl, sp, "pytest"):
                actions["pytest"] = "9.1.1"

    return actions


def darwin_adaptive(args: list[object], env_python: Path) -> str | None:
    """Install a pin list; fall back per-package from local manylinux wheel to PyPI ==version."""
    uv_bin = _find_uv()
    if not uv_bin:
        return "uv binary not found; skipping darwin_adaptive pip install"
    ok_all = True
    for a in args:
        if isinstance(a, Path) and NATIVE_LINUX.search(a.name):
            r = subprocess.run([uv_bin, "pip", "install", "--python", str(env_python), str(a)],
                               capture_output=True, text=True, timeout=900, check=False)
            if r.returncode == 0:
                continue
            m = re.match(r"^([A-Za-z0-9_.]+?)-([0-9][^-]*)-", a.name)
            if not m:
                ok_all = False
                continue
            r2 = subprocess.run(
                [uv_bin, "pip", "install", "--python", str(env_python),
                 f"{m.group(1).replace('_', '-')}=={m.group(2)}"],
                capture_output=True, text=True, timeout=900, check=False)
            if r2.returncode != 0:
                ok_all = False
            continue
        r = subprocess.run([uv_bin, "pip", "install", "--python", str(env_python), str(a)],
                           capture_output=True, text=True, timeout=900, check=False)
        if r.returncode != 0:
            ok_all = False
    return None if ok_all else "some pins failed (see log)"


def ensure_env(repo: str, workspace: Path, pins_file: Path = ZIBI_PINS, timeout: int = 1800) -> Path:
    """Thread-safe wrapper: serialize env creation/alignment across parallel task graders."""
    with _ENV_LOCK:
        return _ensure_env_locked(repo, workspace, pins_file, timeout)


def _ensure_env_locked(repo: str, workspace: Path, pins_file: Path = ZIBI_PINS, timeout: int = 1800) -> Path:
    """Per-repo pinned venv under data/envs/scorerlike__<repo>; mirrors grade.ensure_env's reuse."""
    slug = repo.replace("/", "__")
    env = ENVS_RL / f"scorerlike__{slug}"
    py = env / "bin" / "python"
    marker = env / ".ready"
    if py.exists() and marker.exists():
        align_workspace_wheels(env, repo, workspace)
        return py

    # Fallback: if scorerlike__<slug> is not yet built and a base <slug> env exists
    # (e.g. data/envs/encode__httpx), clone it so offline grading works without network/uv.
    base_env = ENVS_RL / slug
    uv_bin = _find_uv()
    if not py.exists() and base_env.is_dir() and (base_env / "bin" / "python").exists():
        shutil.copytree(base_env, env, symlinks=True, dirs_exist_ok=True)
        align_workspace_wheels(env, repo, workspace)
        marker.write_text("ok")
        return py

    if not uv_bin:
        subprocess.run([sys.executable, "-m", "venv", str(env)], check=True, timeout=timeout)
        align_workspace_wheels(env, repo, workspace)
        marker.write_text("ok")
        return py

    r = subprocess.run([uv_bin, "venv", "--python", "3.13", str(env)], capture_output=True, text=True, timeout=timeout, check=False)
    if r.returncode != 0:
        raise SystemExit(f"uv venv failed for scorerlike__{slug}: {r.stderr[-400:]}")
    pins = wheel_pins()
    if pins_file.exists():
        zibi = json.loads(pins_file.read_text(encoding="utf-8"))
        for pkg, vers in zibi.items():
            for v in vers:
                pins.setdefault(pkg, v)
    pins["starlette"] = resolve_starlette_version(workspace)
    top_pkg = REPO_TOP_PKG.get(repo)
    if top_pkg:
        pins.pop(top_pkg, None)

    args: list[object] = []
    if COMP_WHEELS.is_dir():
        for w in sorted(COMP_WHEELS.glob("*.whl")):
            m = re.match(r"^([A-Za-z0-9_.]+?)-([0-9][^-]*)-", w.name)
            if not m:
                continue
            pkg = re.sub(r"[-_]+", "-", m.group(1).lower())
            if pkg == top_pkg or pkg == "starlette":
                continue
            if not NATIVE_LINUX.search(w.name) and "py3-none-any" in w.name:
                args.append(w)
    args += [f"{p}=={v}" for p, v in sorted(pins.items())]
    rc = darwin_adaptive(args, py)
    if rc:
        print(f"[warn] {repo}: {rc}", file=sys.stderr)
    align_workspace_wheels(env, repo, workspace)
    marker.write_text("ok")
    return py


def _snapshot_key(task_id: str, snapshots: Path) -> str:
    st = (snapshots / f"{task_id}.tgz").stat()
    return f"{st.st_size}:{st.st_mtime_ns}"


def _sandbox_marker(workdir: Path, task_id: str) -> Path:
    return workdir / f".{task_id}_sbox.json"


def grade_sandbox(
    task: dict,
    patch: str,
    workdir: Path,
    timeout: int = 300,
    snapshots: Path = SNAPSHOTS_RL,
    reuse: bool = True,
    cleanup: bool = False,
) -> grade.GradeResult:
    task_id = grade.safe_task_id(task["instance_id"])
    base = workdir / f"{task_id}_sbox"
    marker = _sandbox_marker(workdir, task_id)
    key = _snapshot_key(task_id, snapshots)
    workspace: Path | None = None
    if reuse and not cleanup and marker.is_file():
        try:
            meta = json.loads(marker.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            meta = {}
        if meta.get("snapshot") == key:
            candidate = base / str(meta.get("workspace") or ".")
            if (candidate / ".git").is_dir():
                workspace = candidate
                if grade.git(workspace, "reset", "--hard", "-q", "HEAD").returncode != 0 or grade.git(workspace, "clean", "-fdxq").returncode != 0:
                    workspace = None
    if workspace is None:
        workspace = grade.extract_snapshot(task_id, base, snapshots=snapshots)
        grade.prepare_baseline(workspace)
        if not cleanup:
            marker.parent.mkdir(parents=True, exist_ok=True)
            marker.write_text(
                json.dumps({"snapshot": key, "workspace": workspace.relative_to(base).as_posix()}),
                encoding="utf-8",
            )
    try:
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
    finally:
        if cleanup:
            try:
                shutil.rmtree(base, ignore_errors=True)
                if marker.is_file():
                    marker.unlink(missing_ok=True)
            except OSError:
                pass


PASSED_RX = re.compile(r"\b(\d+)\s+passed\b")
FAILED_ERR_RX = re.compile(r"\b(\d+)\s+(?:failed|errors?)\b")


def regrade_captured_row(
    row: dict[str, Any],
    tasks: dict[str, dict] | None = None,
    workdir: Path | None = None,
    run_live_if_snapshot: bool = True,
    snapshots: Path = SNAPSHOTS_RL,
) -> dict[str, Any]:
    """Regrade a single per_task.jsonl row from a 4xL4 kernel evaluation run (L-2).

    - Validates that the captured patch is non-empty after stripping protected test/config paths.
    - When a local snapshot exists under ``data/snapshots/<task_id>.tgz`` and ``run_live_if_snapshot``
      is True, executes live sandbox grading in the pinned ``scorerlike__<repo>`` venv.
    - Combines live sandbox verification with deterministic JUnit/pytest output auditing.
    """
    tid = str(row.get("id") or "")
    repo = str(row.get("repo") or "")
    agent = row.get("agent") or {}
    gold = row.get("gold") or {}
    kernel_resolved = bool(agent.get("resolved", False))
    gold_resolved = bool(gold.get("resolved", True))
    raw_patch = str(agent.get("patch") or "")
    clean_patch = grade.strip_protected(raw_patch)
    exit_code = agent.get("exit", -1)
    error_str = str(agent.get("error") or "")
    tail = str(agent.get("test_output_tail") or "")

    live_checked = False
    live_resolved: bool | None = None
    try:
        safe_tid = grade.safe_task_id(tid)
    except ValueError:
        safe_tid = None
    if (
        run_live_if_snapshot
        and safe_tid
        and tasks
        and safe_tid in tasks
        and (snapshots / f"{safe_tid}.tgz").is_file()
        and clean_patch.strip()
    ):
        live_checked = True
        sbox_dir = (workdir or (ROOT / "build" / "scorerlike")) / "regrade"
        res = grade_sandbox(tasks[safe_tid], clean_patch, sbox_dir, snapshots=snapshots)
        live_resolved = res.resolved

    if not clean_patch.strip():
        regraded = False
        reason = "empty_or_protected_only_patch"
    elif live_checked and live_resolved is not None:
        regraded = live_resolved
        reason = "live_sandbox_verified" if regraded else "live_sandbox_failed"
    elif error_str or exit_code != 0:
        regraded = False
        reason = error_str[:120] if error_str else f"nonzero_exit_{exit_code}"
    else:
        has_pass = bool(PASSED_RX.search(tail))
        has_fail = bool(FAILED_ERR_RX.search(tail))
        regraded = has_pass and not has_fail
        reason = "verified_pytest_pass" if regraded else "unverified_or_failed_tail"

    return {
        "id": tid,
        "repo": repo,
        "gold_resolved": gold_resolved,
        "kernel_resolved": kernel_resolved,
        "regraded_resolved": regraded,
        "agrees": kernel_resolved == regraded,
        "live_sandbox_checked": live_checked,
        "live_sandbox_resolved": live_resolved,
        "clean_patch_chars": len(clean_patch),
        "reason": reason,
    }


def regrade_kernel_run(
    eval_dir: Path,
    workdir: Path | None = None,
    run_live_if_snapshot: bool = True,
    snapshots: Path = SNAPSHOTS_RL,
    jobs: int = 1,
) -> dict[str, Any]:
    """Regrade all tasks in a kernel evaluation directory (e.g. results/kaggle_eval_S1)."""
    base = eval_dir / "agent_eval" if (eval_dir / "agent_eval").is_dir() else eval_dir
    per_task = base / "per_task.jsonl"
    summary_path = base / "summary.json"
    if not per_task.is_file():
        raise FileNotFoundError(f"per_task.jsonl not found under {eval_dir}")
    summary = json.loads(summary_path.read_text(encoding="utf-8")) if summary_path.is_file() else {}
    try:
        tasks = panel_mod.load_tasks()
    except FileNotFoundError:
        tasks = {}

    rows = [json.loads(line) for line in per_task.read_text(encoding="utf-8").splitlines() if line.strip()]

    def one(r: dict[str, Any]) -> dict[str, Any]:
        return regrade_captured_row(
            r, tasks=tasks, workdir=workdir, run_live_if_snapshot=run_live_if_snapshot, snapshots=snapshots
        )

    if jobs <= 1 or len(rows) <= 1:
        results = [one(r) for r in rows]
    else:
        with ThreadPoolExecutor(max_workers=min(jobs, len(rows))) as ex:
            results = list(ex.map(one, rows))
    n = len(results)
    kernel_res = sum(1 for r in results if r["kernel_resolved"])
    regraded_res = sum(1 for r in results if r["regraded_resolved"])
    agreements = sum(1 for r in results if r["agrees"])
    live_ids = [r["id"] for r in results if r["live_sandbox_checked"]]

    return {
        "tag": summary.get("tag", base.name),
        "n": n,
        "kernel_resolved": kernel_res,
        "regraded_resolved": regraded_res,
        "agreement": agreements,
        "agreement_rate": round(agreements / max(1, n), 4),
        "live_sandbox_checked": live_ids,
        "rows": results,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--task", default=None, help="task instance_id, 'panel', or 'snapshots'")
    ap.add_argument("--patch", type=Path)
    ap.add_argument("--gold", action="store_true", help="grade the reference patch instead of --patch")
    ap.add_argument("--regrade-kernel", type=Path, default=None, help="regrade a kernel output directory (e.g. results/kaggle_eval_S1)")
    ap.add_argument("--workdir", type=Path, default=ROOT / "build" / "scorerlike")
    ap.add_argument("--jobs", type=int, default=min(8, os.cpu_count() or 1), help="parallel tasks (default: up to 8)")
    ap.add_argument("--keep-sandbox", action="store_true", help="preserve sandbox workspace after grading (default: auto-clean)")
    a = ap.parse_args(argv)
    jobs = max(1, a.jobs)

    if a.regrade_kernel is not None:
        rep = regrade_kernel_run(a.regrade_kernel, workdir=a.workdir, jobs=jobs)
        if not a.keep_sandbox and a.workdir.is_dir():
            shutil.rmtree(a.workdir, ignore_errors=True)
        summary_out = {k: v for k, v in rep.items() if k != "rows"}
        print(json.dumps(summary_out, indent=2))
        return 0 if rep["kernel_resolved"] == rep["regraded_resolved"] else 1

    if not a.task:
        raise SystemExit("pass --task <id|panel|snapshots> or --regrade-kernel <dir>")

    tasks = panel_mod.load_tasks()
    if a.task == "panel":
        ids = panel_mod.select("solvable", n=None)
    elif a.task == "snapshots":
        ids = sorted(p.stem for p in SNAPSHOTS_RL.glob("*.tgz") if p.stem in tasks)
    else:
        ids = [a.task]

    static_patch = a.patch.read_text() if a.patch else ""
    work: list[tuple[str, dict[str, Any], str]] = []
    for tid in ids:
        if tid not in tasks:
            raise SystemExit(f"unknown task {tid}")
        task = tasks[tid]
        patch = task.get("patch", "") if a.gold else static_patch
        if not patch:
            raise SystemExit("no patch: pass --patch or use --gold (task[patch] = the reference patch)")
        work.append((tid, task, patch))

    def one(item: tuple[str, dict[str, Any], str]) -> dict[str, Any]:
        tid, task, patch = item
        r = grade_sandbox(task, patch, a.workdir, cleanup=not a.keep_sandbox)
        return {"task": tid, "resolved": r.resolved, "exit": r.exit_code, "error": r.error,
                "tail": (r.output or "")[-400:]}

    if jobs <= 1 or len(work) <= 1:
        rows = [one(item) for item in work]
    else:
        with ThreadPoolExecutor(max_workers=min(jobs, len(work))) as ex:
            rows = list(ex.map(one, work))

    for row in rows:
        print(json.dumps(row, default=str), flush=True)
    if not a.keep_sandbox and a.workdir.is_dir():
        shutil.rmtree(a.workdir, ignore_errors=True)
    print(json.dumps({"summary": {"tasks": len(rows), "resolved": sum(r["resolved"] for r in rows)}}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
