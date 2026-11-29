"""Sync leaderboard submission status/scores into runs.csv."""

from __future__ import annotations

import csv
import io
import os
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
    m = re.match(r"^\s*([A-Za-z0-9._-]+)\s+sha=", desc or "")
    return m.group(1) if m else None


def _header(ledger: Path) -> list[str]:
    with ledger.open(encoding="utf-8", newline="") as fh:
        return next(csv.reader(fh))


def update(ledger: Path, submissions: list[dict]) -> int:
    if not ledger.exists():
        return 0
    try:
        fields = _header(ledger)
    except StopIteration:
        return 0
    with ledger.open(encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    by_tag: dict[str, list[dict]] = {}
    for sub in submissions:
        tag = tag_from_description(sub.get("description", ""))
        if not tag:
            continue
        # Kaggle returns newest first. Keep that order.
        by_tag.setdefault(tag, []).append(sub)
    scored = {
        (row.get("experiment_id") or "")
        for row in rows
        if (row.get("status") or "").upper() == "COMPLETE" and (row.get("public_score") or "")
    }
    changed = 0
    for row in rows:
        tag = row.get("experiment_id") or ""
        subs = by_tag.get(tag)
        if not subs:
            continue
        # A scored draw stays as recorded. A later PENDING row for the same tag
        # is a new submission and follows the newest Kaggle row.
        if (row.get("status") or "").upper() == "COMPLETE" and (row.get("public_score") or ""):
            continue
        if tag in scored:
            hit = subs[0]
        else:
            # One open row: prefer a submission that carries a score, so a newer
            # unscored resubmit cannot wipe a known public score.
            hit = None
            for sub in subs:
                if hit is None or (not str(hit.get("publicScore") or "") and str(sub.get("publicScore") or "")):
                    hit = sub
        if not hit:
            continue
        status = str(hit.get("status", "")).replace("SubmissionStatus.", "")
        score = str(hit.get("publicScore", "") or "")
        if row.get("status") != status or (score and row.get("public_score") != score):
            row["status"] = status
            if score:
                row["public_score"] = score
            changed += 1
    # Render fully before touching the ledger: a mid-write failure (extra
    # columns, bad row) must never leave runs.csv truncated.
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=fields, extrasaction="raise", restval="")
    w.writeheader()
    w.writerows(rows)
    tmp = ledger.with_name(ledger.name + ".tmp")
    tmp.write_text(buf.getvalue(), encoding="utf-8", newline="")
    os.replace(tmp, ledger)
    return changed


def main() -> int:
    subs = parse_submissions(kaggle("competitions", "submissions", COMP, "--csv"))
    n = update(RUNS, subs)
    print(f"updated {n} row(s); {len(subs)} submission(s) on Kaggle")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
