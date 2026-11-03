"""Sync leaderboard submission status/scores into runs.csv."""

from __future__ import annotations

import csv
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COMP = "gemma-4-developer-agent"
RUNS = ROOT / "runs.csv"


def kaggle(*args: str) -> str:
    exe = shutil.which("kaggle")
    if not exe:
        raise RuntimeError("kaggle CLI not found")
    r = subprocess.run([exe, *args], capture_output=True, text=True, timeout=120, check=False)
    if r.returncode != 0:
        raise RuntimeError((r.stderr or r.stdout)[-800:])
    return r.stdout


def parse_submissions(text: str) -> list[dict]:
    lines = text.splitlines()
    start = next((i for i, ln in enumerate(lines) if ln.startswith("ref,")), None)
    if start is None:
        return []
    return list(csv.DictReader(lines[start:]))


def tag_from_description(desc: str) -> str | None:
    m = re.match(r"^\s*(\w+)\s+sha=", desc or "")
    return m.group(1) if m else None


def update(ledger: Path, submissions: list[dict]) -> int:
    if not ledger.exists():
        return 0
    rows = list(csv.DictReader(ledger.open(encoding="utf-8")))
    fields = list(rows[0]) if rows else ["date", "experiment_id", "config_hash", "public_score", "status", "notes"]
    by_tag: dict[str, dict] = {}
    for sub in submissions:
        tag = tag_from_description(sub.get("description", ""))
        if tag:
            by_tag[tag] = sub
    changed = 0
    for row in rows:
        hit = by_tag.get(row["experiment_id"])
        if not hit:
            continue
        status = str(hit.get("status", "")).replace("SubmissionStatus.", "")
        score = str(hit.get("publicScore", "") or "")
        if row.get("status") != status or (score and row.get("public_score") != score):
            row["status"] = status
            if score:
                row["public_score"] = score
            changed += 1
    with ledger.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    return changed


def main() -> int:
    subs = parse_submissions(kaggle("competitions", "submissions", COMP, "--csv"))
    n = update(RUNS, subs)
    print(f"updated {n} row(s); {len(subs)} submission(s) on Kaggle")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
