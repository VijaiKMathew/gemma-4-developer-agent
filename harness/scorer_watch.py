#!/usr/bin/env python3
"""Scorer-Failure Wave Monitor & Diagnostic Detector (E-2).

Scans submission logs and ledger for the known Kaggle scorer failure pattern
(thread 751339: premature container exit yielding blank or 0.0 scores with 0 wall-clock runtime).
Triggers automated alert and recommends the byte-identical resubmission protocol.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
RUNS_CSV = ROOT / "runs.csv"


def check_submission_health(row: dict[str, str]) -> dict[str, Any]:
    score_str = (row.get("public_score") or "").strip()
    status = (row.get("status") or "").strip().lower()
    ref = (row.get("ref") or row.get("experiment_id") or row.get("config_hash") or "").strip()

    is_failed = status in ("error", "failed")
    is_blank = status == "complete" and not score_str
    is_zero = score_str in ("0.0", "0")

    is_anomaly = is_failed or is_blank or is_zero
    return {
        "ref": ref,
        "status": status,
        "score": score_str or None,
        "is_anomaly": is_anomaly,
        "action": "RESUBMIT_BYTE_IDENTICAL" if is_anomaly else "HEALTHY",
    }


def audit_ledger_failures() -> list[dict[str, Any]]:
    if not RUNS_CSV.exists():
        return []
    with open(RUNS_CSV, encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    return [check_submission_health(r) for r in rows]


def main() -> int:
    reports = audit_ledger_failures()
    print(json.dumps(reports, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
