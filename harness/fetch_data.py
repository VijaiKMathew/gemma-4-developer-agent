"""Download competition, reference, and official-compiler data.

Every download is idempotent: an existing destination file is left untouched unless
``--force`` is passed. Competition data is written under ``data/`` which is gitignored.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

from harness.grade import safe_task_id

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
COMP = "gemma-4-developer-agent"
WHEELHOUSE = "metric/gemma-4-developer-agent-wheelhouse"
SOUNDNESS = "dmitriigluzdov/gemma-4-task-soundness-and-local-results"

COMPETITION_FILES = [
    "tasks.jsonl",
    "HARNESS_README.md",
    "sample_submission/agent.yaml",
    "sample_submission/eval_config.yaml",
    "sample_submission/prompts/system.md",
    "sample_submission/prompts/analyzer.md",
    "sample_submission/configs/sampling.yaml",
    "sample_submission/sub_agents/code_analyzer.yaml",
]

WHEEL_NAMES = [
    "swegemma-0.2.11-py3-none-any.whl",
    "adk_submission-0.2.13-py3-none-any.whl",
    "adk_eval_core-0.1.0-py3-none-any.whl",
    "google_adk-1.36.1-py3-none-any.whl",
]

REFERENCE_FILES = [
    "README.md",
    "TECHNICAL_NOTES.md",
    "task_soundness.csv",
    "task_discrimination.csv",
    "task_features.csv",
    "validation_tasks.jsonl",
    "validation_index.csv",
    "runtime_budget_summary.csv",
    "config_ablation_summary.csv",
    "solve_time_curve.csv",
]


def kaggle(*args: str, timeout: int = 600) -> str:
    exe = shutil.which("kaggle")
    if not exe:
        raise RuntimeError("kaggle CLI not found on PATH")
    r = subprocess.run([exe, *args], capture_output=True, text=True, timeout=timeout, check=False)
    if r.returncode != 0:
        raise RuntimeError(f"kaggle {' '.join(args)} failed: {(r.stderr or r.stdout).strip()[-800:]}")
    return r.stdout


def _download_competition_file(name: str, force: bool = False) -> Path:
    dest = DATA / "raw" / name
    if dest.exists() and not force:
        return dest
    (DATA / "raw").mkdir(parents=True, exist_ok=True)
    # The CLI mirrors the archive's relative path under -p, so stage at data/raw
    # and then verify the exact file landed where the rest of the harness expects.
    kaggle("competitions", "download", "-c", COMP, "-f", name, "-p", str(DATA / "raw"), "--force")
    if not dest.exists():
        matches = [p for p in (DATA / "raw").rglob(Path(name).name) if p.is_file()]
        if not matches:
            raise RuntimeError(f"download did not produce {dest}")
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(matches[0]), dest)
    return dest


def fetch_competition_files(force: bool = False) -> dict[str, Path]:
    out = {name: _download_competition_file(name, force) for name in COMPETITION_FILES}
    lead = DATA / "raw" / f"{COMP}-publicleaderboard.csv"
    if force or not lead.exists():
        kaggle("competitions", "leaderboard", "-c", COMP, "--download", "-p", str(DATA / "raw"))
        zips = sorted((DATA / "raw").glob(f"{COMP}-publicleaderboard-*.csv"))
        if zips:
            shutil.copy2(zips[-1], lead)
    return out


def _safe_extract_zip(archive: Path, destination: Path) -> None:
    """Extract a Kaggle dataset archive without letting member paths escape the destination."""
    destination.mkdir(parents=True, exist_ok=True)
    base = destination.resolve()
    with zipfile.ZipFile(archive) as z:
        for member in z.infolist():
            if not member.filename or member.is_dir():
                continue
            target = (base / member.filename).resolve()
            if target != base and base not in target.parents:
                raise RuntimeError(f"unsafe zip member path: {member.filename}")
        for member in z.infolist():
            target = (base / member.filename).resolve()
            if member.is_dir():
                if target != base and base not in target.parents:
                    raise RuntimeError(f"unsafe zip directory path: {member.filename}")
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            z.extract(member, destination)

def _download_dataset_file(dataset: str, name: str, dest_dir: Path, force: bool = False) -> Path:
    dest = dest_dir / Path(name).name
    if dest.exists() and not force:
        return dest
    dest_dir.mkdir(parents=True, exist_ok=True)
    staging = dest_dir / "_staging"
    staging.mkdir(exist_ok=True)
    kaggle("datasets", "download", "-d", dataset, "-f", name, "-p", str(staging), "--force")
    archive = staging / f"{dataset.split('/')[-1]}.zip"
    if archive.exists():
        _safe_extract_zip(archive, staging)
        archive.unlink()
    produced = staging / name
    if not produced.exists():
        matches = list(staging.rglob(Path(name).name))
        if not matches:
            raise RuntimeError(f"dataset file {name} not found after download")
        produced = matches[0]
    shutil.move(str(produced), dest)
    shutil.rmtree(staging, ignore_errors=True)
    return dest


def fetch_wheelhouse(force: bool = False) -> list[Path]:
    dest = DATA / "wheels"
    return [_download_dataset_file(WHEELHOUSE, name, dest, force) for name in WHEEL_NAMES]


def fetch_snapshots(ids: list[str], force: bool = False) -> list[Path]:
    dest_dir = DATA / "snapshots"
    dest_dir.mkdir(parents=True, exist_ok=True)
    out = []
    for task_id in ids:
        task_id = safe_task_id(task_id)
        dest = dest_dir / f"{task_id}.tgz"
        if dest.exists() and not force:
            out.append(dest)
            continue
        kaggle("competitions", "download", "-c", COMP, "-f", f"snapshots/{task_id}.tgz", "-p", str(dest_dir), "--force")
        if not dest.exists():
            matches = [p for p in dest_dir.rglob(f"{task_id}.tgz") if p.is_file()]
            if not matches:
                raise RuntimeError(f"snapshot {task_id} did not download")
            shutil.move(str(matches[0]), dest)
        out.append(dest)
    return out


def fetch_reference(force: bool = False) -> dict[str, Path]:
    dest = DATA / "reference" / "soundness"
    out = {}
    for name in REFERENCE_FILES:
        try:
            out[name] = _download_dataset_file(SOUNDNESS, name, dest, force)
        except RuntimeError as e:
            print(f"warning: {name}: {e}", file=sys.stderr)
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--competition", action="store_true")
    ap.add_argument("--wheelhouse", action="store_true")
    ap.add_argument("--reference", action="store_true")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--snapshots", nargs="+", metavar="TASK_ID")
    ap.add_argument("--panel", default=None, help="download snapshots for a configs/panel.json panel")
    ap.add_argument("--n", type=int, default=3)
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args(argv)
    if a.all:
        a.competition = a.wheelhouse = a.reference = True
    if a.panel:
        from harness.panel import select

        a.snapshots = select(a.panel, n=a.n)
    if not (a.competition or a.wheelhouse or a.reference or a.snapshots):
        ap.print_help()
        return 1
    if a.snapshots:
        print("snapshots:", ", ".join(p.name for p in fetch_snapshots(a.snapshots, a.force)))
    if a.competition:
        print("competition:", ", ".join(p.name for p in fetch_competition_files(a.force).values()))
    if a.wheelhouse:
        print("wheels:", ", ".join(p.name for p in fetch_wheelhouse(a.force)))
    if a.reference:
        print("reference:", ", ".join(fetch_reference(a.force)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
