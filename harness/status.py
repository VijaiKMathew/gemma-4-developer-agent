"""One-screen status: submission, kernel, candidates, and panel counts."""

from __future__ import annotations

import csv
import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COMP = "gemma-4-developer-agent"
KERNEL = "vijaikm/g4-agent-eval"


def kaggle(*args: str) -> str:
    exe = shutil.which("kaggle")
    if not exe:
        return "kaggle CLI not found"
    r = subprocess.run([exe, *args], capture_output=True, text=True, timeout=120, check=False)
    return (r.stdout or r.stderr).strip()


def main() -> int:
    print("== submission ==")
    out = kaggle("competitions", "submissions", COMP, "--csv")
    for line in out.splitlines()[:4]:
        print(line)
    print("\n== eval kernel ==")
    print(kaggle("kernels", "status", KERNEL).splitlines()[-1] if out else "n/a")
    print("\n== candidates ==")
    for p in sorted((ROOT / "candidates").glob("*/MANIFEST.json")):
        m = json.loads(p.read_text())
        print(f"{m['tag']:>4}  {m['zip_sha256'][:12]}  {m['zip_bytes']} bytes  {m.get('worst_case_hours')} h")
    print("\n== ledger ==")
    runs = ROOT / "runs.csv"
    if runs.exists():
        for row in list(csv.DictReader(runs.open()))[-5:]:
            print(f"{row['date']}  {row['experiment_id']:>4}  {row['status']:>10}  {row['public_score']}")
    print("\n== panel ==")
    print(json.loads((ROOT / "configs" / "panel.json").read_text())["counts"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
