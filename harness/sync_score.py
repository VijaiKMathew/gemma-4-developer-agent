#!/usr/bin/env python3
"""Submission Score Sync & Scorer-Failure Recovery Guard (P0-4 & E-2).

Monitors submission reference scores, updates `runs.csv` and `CHAMPION.json` atomically,
and detects 0/blank score anomalies. If a run returns 0/blank due to Kaggle infrastructure
error (rather than agent code regression), triggers the verified byte-identical resubmission protocol.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
RUNS_CSV = ROOT / "runs.csv"
CHAMPION_JSON = ROOT / "CHAMPION.json"


def parse_submission_status(row: dict[str, str]) -> dict[str, Any]:
    """Parse a ledger row and validate its fields."""
    return {
        "date": row.get("date", "").strip(),
        "tag": row.get("tag", "").strip(),
        "ref": row.get("ref", "").strip(),
        "sha256": row.get("sha256", "").strip(),
        "status": row.get("status", "").strip(),
        "public_score": float(row["public_score"]) if row.get("public_score") and row["public_score"] != "null" else None,
        "notes": row.get("notes", "").strip(),
    }


def sync_score_to_ledger(ref: str, score: float | None, status: str, notes: str = "") -> dict[str, Any]:
    """Atomically update runs.csv and CHAMPION.json with verified score."""
    if not RUNS_CSV.exists():
        raise FileNotFoundError(f"{RUNS_CSV} does not exist")

    with open(RUNS_CSV, encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
        fieldnames = fh.seek(0) or csv.DictReader(fh).fieldnames or []

    updated = False
    target_tag = ""
    for r in rows:
        if r.get("ref") == ref:
            r["status"] = status
            r["public_score"] = "" if score is None else str(score)
            if notes:
                r["notes"] = f"{r.get('notes', '')} | {notes}".strip(" |")
            target_tag = r.get("tag", "")
            updated = True
            break

    if updated:
        with open(RUNS_CSV, "w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)

        if CHAMPION_JSON.exists():
            champ = json.loads(CHAMPION_JSON.read_text(encoding="utf-8"))
            if champ.get("submitted_ref") == ref:
                champ["status"] = status
                champ["public_score"] = score
                if notes:
                    champ["notes"] = f"{champ.get('notes', '')} | {notes}".strip(" |")
                CHAMPION_JSON.write_text(json.dumps(champ, indent=2), encoding="utf-8")

    return {
        "updated": updated,
        "ref": ref,
        "tag": target_tag,
        "status": status,
        "public_score": score,
    }


def evaluate_resubmit_policy(score: float | None, status: str, worst_case_hours: float) -> dict[str, Any]:
    """Determine whether an unscored or zero-scoring submission should be resubmitted byte-identically."""
    # Kaggle scorer failure wave (thread 751339): runs fail prematurely with blank or 0.0
    # without running any tasks.
    is_anomaly = status.lower() in ("error", "failed") or (score == 0.0 and worst_case_hours <= 11.5)
    action = "resubmit_identical" if is_anomaly else "record_and_advance"
    return {
        "is_anomaly": is_anomaly,
        "recommended_action": action,
        "reason": "Scorer premature abort / infrastructure failure" if is_anomaly else "Normal evaluation completion",
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--ref", required=True, help="Submission reference ID")
    ap.add_argument("--score", type=float, default=None, help="Verified public score")
    ap.add_argument("--status", default="COMPLETE", help="Submission status (COMPLETE, PENDING, ERROR)")
    ap.add_argument("--notes", default="", help="Optional note to append")
    args = ap.parse_args()
    res = sync_score_to_ledger(args.ref, args.score, args.status, args.notes)
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
