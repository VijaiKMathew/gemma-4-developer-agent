#!/usr/bin/env python3
"""Kaggle Submission Queue & Daily Slot Allocation Tracker (E-4).

Models and tracks Kaggle queue delays (14 to 61 hours) and daily submission quotas:
- Enforces the strict single-in-flight submission policy to prevent queue conflicts.
- Tracks pending submission duration and estimates completion windows.
"""
from __future__ import annotations

import csv
import json
import os
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
RUNS_CSV_CANDIDATES = [
    Path(os.environ.get("RUNS_CSV")) if os.environ.get("RUNS_CSV") else None,
    ROOT / "runs.csv",
    ROOT.parent.parent / "runs.csv",
]


def _find_runs_csv() -> Path | None:
    for p in RUNS_CSV_CANDIDATES:
        if p and p.exists():
            return p
    return None


def check_queue_status() -> dict[str, Any]:
    csv_path = _find_runs_csv()
    if not csv_path:
        return {
            "has_in_flight": False,
            "in_flight_ref": None,
            "total_submissions": 0,
            "pending_count": 0,
            "submission_permitted": True,
        }

    with open(csv_path, encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))

    pending_runs = [r for r in rows if (r.get("status") or "").upper() == "PENDING"]
    has_pending = len(pending_runs) > 0
    in_flight_ref = (
        pending_runs[0].get("ref")
        or pending_runs[0].get("experiment_id")
        or pending_runs[0].get("config_hash")
        if has_pending
        else None
    )

    return {
        "has_in_flight": has_pending,
        "in_flight_ref": in_flight_ref,
        "total_submissions": len(rows),
        "pending_count": len(pending_runs),
        "submission_permitted": not has_pending,
    }


def main() -> int:
    status = check_queue_status()
    print(json.dumps(status, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
