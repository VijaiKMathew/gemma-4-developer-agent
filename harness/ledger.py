"""Append-only submission ledger."""

from __future__ import annotations

import csv
import datetime as dt
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT / "runs.csv"
FIELDS = ["date", "experiment_id", "config_hash", "public_score", "status", "notes"]


def append(tag: str, sha: str, status: str, notes: str, public_score: str = "") -> None:
    new = not RUNS.exists() or RUNS.stat().st_size == 0
    with RUNS.open("a", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        if new:
            w.writeheader()
        w.writerow(
            {
                "date": dt.datetime.now(dt.UTC).strftime("%Y-%m-%d %H:%M"),
                "experiment_id": tag,
                "config_hash": sha[:12],
                "public_score": public_score,
                "status": status,
                "notes": notes.replace("\n", " ").replace("\r", " "),
            }
        )


def _read_rows() -> list[dict]:
    if not RUNS.exists():
        return []
    with RUNS.open(encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        fields = reader.fieldnames or []
        if "experiment_id" not in fields:
            raise RuntimeError(f"{RUNS} has no experiment_id column; repair before submitting")
        return list(reader)


def tags() -> set[str]:
    """Tags already recorded; tolerates ragged rows, refuses a header-less ledger."""
    return {
        str(t).strip()
        for t in (r.get("experiment_id") for r in _read_rows())
        if t
    }


def pending_tags() -> set[str]:
    """Tags with a row that has not been scored yet. A COMPLETE tag may be submitted again."""
    return {
        str(r.get("experiment_id") or "").strip()
        for r in _read_rows()
        if (r.get("status") or "").upper() == "PENDING" and (r.get("experiment_id") or "").strip()
    }
