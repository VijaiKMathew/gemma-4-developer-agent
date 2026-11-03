"""Submit a frozen candidate through a CPU notebook, with a full audit trail.

The competition accepts ``submission.zip``. We materialise the exact frozen bytes in
a private CPU-only Kaggle notebook, verify the downloaded output is byte-identical,
then submit the notebook output. This avoids any upload/encoding drift.
"""

from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

from harness import guard, ledger

ROOT = Path(__file__).resolve().parent.parent
COMP = "gemma-4-developer-agent"
KERNEL_DIR = ROOT / "kernels" / "submit"
KERNEL_ID = "vijaikm/g4-agent-submit"
CANDIDATES = ROOT / "candidates"


def kaggle(*args: str, timeout: int = 600) -> str:
    exe = shutil.which("kaggle")
    if not exe:
        raise RuntimeError("kaggle CLI not found on PATH")
    r = subprocess.run([exe, *args], capture_output=True, text=True, timeout=timeout, check=False)
    if r.returncode != 0:
        raise RuntimeError(f"kaggle {' '.join(args)} failed: {(r.stderr or r.stdout).strip()[-1200:]}")
    return r.stdout


def pending() -> list[str]:
    out = kaggle("competitions", "submissions", COMP, "--csv")
    lines = out.splitlines()
    start = next((i for i, ln in enumerate(lines) if ln.startswith("ref,")), None)
    if start is None:
        if "No submissions found" in out or not out.strip():
            return []
        raise RuntimeError(f"unexpected submissions output: {out[-500:]}")
    rows = list(csv.DictReader(lines[start:]))
    return [
        f"{r.get('fileName')} {r.get('date')}"
        for r in rows
        if str(r.get("status", "")).upper() not in ("COMPLETE", "SUBMISSIONSTATUS.COMPLETE", "ERROR", "SUBMISSIONSTATUS.ERROR")
    ]


def notebook(zip_bytes: bytes, sha: str, tag: str) -> dict:
    b64 = base64.b64encode(zip_bytes).decode()
    src = f'''# Frozen candidate {tag} (sha256 {sha}).
import base64, hashlib, zipfile
from pathlib import Path
ZIP = base64.b64decode("{b64}")
assert hashlib.sha256(ZIP).hexdigest() == "{sha}", "bundle corrupted"
out = Path("/kaggle/working/submission.zip")
out.write_bytes(ZIP)
with zipfile.ZipFile(out) as z:
    assert z.testzip() is None
    names = z.namelist()
    assert "agent.yaml" in names
print("wrote", out, len(ZIP), "bytes;", names)
'''
    return {
        "cells": [
            {
                "cell_type": "code",
                "execution_count": None,
                "id": "submit",
                "metadata": {},
                "outputs": [],
                "source": src.splitlines(keepends=True),
            }
        ],
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python"},
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }


def write_kernel(zip_bytes: bytes, sha: str, tag: str) -> None:
    KERNEL_DIR.mkdir(parents=True, exist_ok=True)
    (KERNEL_DIR / "submit.ipynb").write_text(json.dumps(notebook(zip_bytes, sha, tag), indent=1), encoding="utf-8")
    meta = {
        "id": KERNEL_ID,
        "title": "g4-agent-submit",
        "code_file": "submit.ipynb",
        "language": "python",
        "kernel_type": "notebook",
        "is_private": True,
        "enable_gpu": False,
        "enable_tpu": False,
        "enable_internet": False,
        "dataset_sources": [],
        "competition_sources": [COMP],
        "kernel_sources": [],
        "model_sources": [],
    }
    (KERNEL_DIR / "kernel-metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")


def budget_gate(info: dict, summary_path: Path | None = None) -> tuple[bool, str]:
    """A proven 8-min budget may ship only with a measured panel that fits 12 h."""
    worst = float(info.get("worst_case_hours", 99))
    if worst <= 11.5:
        return True, f"worst case {worst} h fits"
    if summary_path and summary_path.exists():
        g = guard.from_summary(summary_path)
        return bool(g["ok"]), f"projected {g['projected_hours']} h from {summary_path}"
    return False, f"worst case {worst} h; no measured panel summary"


def submit(tag: str, hypothesis: str, dry_run: bool = False, measured_summary: Path | None = None) -> int:
    cand = CANDIDATES / tag
    man = cand / "MANIFEST.json"
    if not man.exists():
        raise SystemExit(f"no frozen candidate {tag}; run harness.build_submission --tag {tag} first")
    manifest = json.loads(man.read_text(encoding="utf-8"))
    bundle = cand / "bundle"
    from harness import build_submission

    # Rebuild from the frozen bundle and require the recorded sha.
    info = build_submission.build(bundle, ROOT / "build", "dev")
    if info["zip_sha256"] != manifest["zip_sha256"]:
        raise SystemExit(f"rebuilt sha {info['zip_sha256'][:12]} != frozen {manifest['zip_sha256'][:12]}")
    summary = measured_summary or (ROOT / "build" / f"kernel_{tag}" / "agent_eval" / "summary.json")
    ok, why = budget_gate(info, summary)
    print(f"budget gate for {tag}: {'OK' if ok else 'REFUSED'} - {why}")
    if not ok:
        raise SystemExit(f"{tag} fails the 12 h budget gate: {why}")
    if tag in ledger.tags():
        raise SystemExit(f"tag {tag} already appears in runs.csv")
    pend = pending()
    if pend:
        raise SystemExit(f"a submission is still pending: {pend}")
    zip_bytes = (ROOT / "build" / "submission.zip").read_bytes()
    write_kernel(zip_bytes, info["zip_sha256"], tag)
    if dry_run:
        print(f"dry run ok: {tag} sha {info['zip_sha256'][:12]}")
        return 0
    out = kaggle("kernels", "push", "-p", str(KERNEL_DIR))
    m = re.search(r"version (\d+)", out)
    version = m.group(1) if m else None
    for _ in range(120):
        time.sleep(15)
        st = kaggle("kernels", "status", KERNEL_ID)
        if re.search(r"complete", st, re.IGNORECASE):
            break
        if re.search(r"error|cancel", st, re.IGNORECASE):
            raise SystemExit(f"submit kernel failed: {st.strip()}")
    else:
        raise SystemExit("submit kernel did not finish in 30 min")
    dl = ROOT / "build" / "kernel_out"
    dl.mkdir(parents=True, exist_ok=True)
    kaggle("kernels", "output", KERNEL_ID, "-p", str(dl), "--force")
    got = hashlib.sha256((dl / "submission.zip").read_bytes()).hexdigest()
    if got != info["zip_sha256"]:
        raise SystemExit(f"kernel output sha {got[:12]} != local {info['zip_sha256'][:12]}")
    args = ["competitions", "submit", COMP, "-k", KERNEL_ID, "-f", "submission.zip", "-m", f"{tag} sha={info['zip_sha256'][:12]} | {hypothesis[:200]}"]
    if version:
        args += ["-v", version]
    print(kaggle(*args).strip())
    ledger.append(tag, info["zip_sha256"], "PENDING", f"kernel v{version}; {hypothesis}")
    print(f"submitted {tag} ({info['zip_sha256'][:12]}), kernel version {version}")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--hypothesis", required=True)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--measured-summary", type=Path)
    a = ap.parse_args(argv)
    return submit(a.tag, a.hypothesis, a.dry_run, a.measured_summary)


if __name__ == "__main__":
    sys.exit(main())
