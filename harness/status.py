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
    if r.returncode != 0:
        return f"ERROR: {(r.stderr or r.stdout).strip()[-300:] or 'kaggle call failed'}"
    return (r.stdout or r.stderr).strip()


def main() -> int:
    print("== submission ==")
    out = kaggle("competitions", "submissions", COMP, "--csv")
    for line in out.splitlines()[:4]:
        print(line)
    print("\n== leaderboard ==")
    try:
        from harness.leaderboard_watch import get_live_rank_report
        rep = get_live_rank_report(COMP)
        my = rep.get("my_standing")
        if my:
            print(f"Rank #{my['rank']} / {rep['total_teams']} | Team: {my['team_name']} | Score: {my['score']} | Cutoff Top-10: {rep['top_10_cutoff_score']}")
        else:
            print(f"Total Teams: {rep['total_teams']} | Cutoff Top-10: {rep['top_10_cutoff_score']}")
    except Exception as e:
        print(f"Leaderboard fetch unavailable: {e}")
    print("\n== eval kernel ==")
    kernel = kaggle("kernels", "status", KERNEL)
    print(kernel.splitlines()[-1] if kernel and not kernel.startswith("ERROR") else "n/a")
    print("\n== candidates ==")
    for p in sorted((ROOT / "candidates").glob("*/MANIFEST.json")):
        try:
            m = json.loads(p.read_text())
            print(f"{m['tag']:>4}  {m['zip_sha256'][:12]}  {m['zip_bytes']} bytes  {m.get('worst_case_hours')} h")
        except (ValueError, KeyError, TypeError) as e:
            print(f"{p.parent.name:>4}  CORRUPT MANIFEST: {e}")
    print("\n== ledger ==")
    runs = ROOT / "runs.csv"
    if runs.exists():
        for row in list(csv.DictReader(runs.open()))[-5:]:
            print(f"{row.get('date', '')}  {row.get('experiment_id', ''):>4}  {row.get('status', ''):>10}  {row.get('public_score', '')}")
    print("\n== panel ==")
    print(json.loads((ROOT / "configs" / "panel.json").read_text())["counts"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
