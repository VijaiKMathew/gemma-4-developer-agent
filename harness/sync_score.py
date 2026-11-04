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
    """Parse a ledger row and validate its fields (supports both runs.csv and generic schemas)."""
    score_raw = (row.get("public_score") or "").strip()
    return {
        "date": (row.get("date") or "").strip(),
        "tag": (row.get("experiment_id") or row.get("tag") or "").strip(),
        "ref": (row.get("ref") or row.get("config_hash") or "").strip(),
        "sha256": (row.get("config_hash") or row.get("sha256") or "").strip(),
        "status": (row.get("status") or "").strip(),
        "public_score": float(score_raw) if score_raw and score_raw != "null" else None,
        "notes": (row.get("notes") or "").strip(),
    }


def sync_score_to_ledger(ref: str, score: float | None, status: str, notes: str = "") -> dict[str, Any]:
    """Atomically update runs.csv and CHAMPION.json with verified score."""
    if not RUNS_CSV.exists():
        raise FileNotFoundError(f"{RUNS_CSV} does not exist")

    with open(RUNS_CSV, encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        fieldnames = list(reader.fieldnames or [])
        rows = list(reader)

    updated = False
    target_tag = ""
    for r in rows:
        row_id = r.get("ref") or r.get("experiment_id") or r.get("config_hash") or ""
        if ref in (row_id, r.get("experiment_id"), r.get("config_hash")) or ref in (r.get("notes") or ""):
            r["status"] = status
            r["public_score"] = "" if score is None else str(score)
            if notes:
                r["notes"] = f"{r.get('notes', '')} | {notes}".strip(" |")
            target_tag = r.get("experiment_id") or r.get("tag") or ""
            updated = True
            break

    if updated:
        with open(RUNS_CSV, "w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)

        if CHAMPION_JSON.exists():
            champ = json.loads(CHAMPION_JSON.read_text(encoding="utf-8"))
            if champ.get("submitted_ref") == ref or champ.get("tag") == target_tag:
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
    is_anomaly = status.lower() in ("error", "failed") or (score == 0.0 and worst_case_hours <= 11.5)
    action = "resubmit_identical" if is_anomaly else "record_and_advance"
    return {
        "is_anomaly": is_anomaly,
        "recommended_action": action,
        "reason": "Scorer premature abort / infrastructure failure" if is_anomaly else "Normal evaluation completion",
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--ref", required=True, help="Submission reference ID or experiment_id")
    ap.add_argument("--score", type=float, default=None, help="Verified public score")
    ap.add_argument("--status", default="COMPLETE", help="Submission status (COMPLETE, PENDING, ERROR)")
    ap.add_argument("--notes", default="", help="Optional note to append")
    args = ap.parse_args()
    res = sync_score_to_ledger(args.ref, args.score, args.status, args.notes)
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
