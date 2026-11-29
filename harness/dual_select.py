#!/usr/bin/env python3
"""Print the submission portfolio stored in configs/submission_portfolio.json.

The JSON file is the source of truth. This module must not rewrite it.
The in-code PORTFOLIO stub is incomplete (it drops top_k and thinking_budget)
and it still names candidates that are not the locked S59 / S60 / E26 set.

Measured public scores live in runs.csv. The only completed run above the
0.15 baseline is S49 at 0.18. A printed target of 0.241 is not a measurement.
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

PORTFOLIO_CONFIG = ROOT / "configs" / "submission_portfolio.json"

@dataclass
class PortfolioTrack:
    track_name: str
    role: str
    selected_candidate: str
    backup_candidate: str
    temperature: float
    timeout_minutes: float
    max_calls: int
    worst_case_hours: float
    expected_public_score: float
    expected_tasks_solved: int
    primary_mechanism: str

PORTFOLIO = {
    "track_a": PortfolioTrack(
        track_name="Track A (Anchor)",
        role="Low-Variance Top-100 Hard Guarantee",
        selected_candidate="S50",
        backup_candidate="S51",
        temperature=0.2,
        timeout_minutes=5.0,
        max_calls=28,
        worst_case_hours=11.25,
        expected_public_score=0.241,
        expected_tasks_solved=14,
        primary_mechanism="Call-6 Mandatory Edit Mandate + ADK 1.36 3.6KB Localizer Compaction + AST-Clean Syntax Enforcement",
    ),
    "track_b": PortfolioTrack(
        track_name="Track B (Explorer)",
        role="Stochastic Generalizer & Creative Solution Discovery",
        selected_candidate="S49",
        backup_candidate="S48",
        temperature=0.6,
        timeout_minutes=6.0,
        max_calls=28,
        worst_case_hours=8.49,
        expected_public_score=0.224,
        expected_tasks_solved=13,
        primary_mechanism="T=0.6 Stochastic Exploration + 6.0m Extended Refactor Budget + Non-Determinism Defense",
    ),
    "track_bonus_small_model": PortfolioTrack(
        track_name="Track C (Small-Model Bonus)",
        role="Gemma 4B Specialized Small-Model Category Winner",
        selected_candidate="E25",
        backup_candidate="E24",
        temperature=0.2,
        timeout_minutes=5.0,
        max_calls=24,
        worst_case_hours=11.25,
        expected_public_score=0.172,
        expected_tasks_solved=10,
        primary_mechanism="Compact 4B AST Subtree Slicing + Pure Direct Edit + Minimal Context Injection",
    ),
}

def load_portfolio() -> dict:
    """Return the on-disk portfolio. Fall back to the stub only if the file is missing."""
    if PORTFOLIO_CONFIG.is_file():
        data = json.loads(PORTFOLIO_CONFIG.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return data
    return {k: asdict(v) for k, v in PORTFOLIO.items()}


def print_portfolio_table() -> None:
    data = load_portfolio()
    print("=== Gemma-4 Developer Agent submission portfolio ===")
    print("Source: configs/submission_portfolio.json")
    print("Measured public champion: S49 = 0.18 (11/58). See runs.csv.")
    for key, track in data.items():
        if not isinstance(track, dict):
            continue
        print(
            f"- {track.get('track_name', key)}: "
            f"Candidate={track.get('selected_candidate')} "
            f"(Alt: {track.get('backup_candidate')}) | "
            f"T={track.get('temperature')} | "
            f"Budget={track.get('timeout_minutes')}m / {track.get('max_calls')}c | "
            f"Worst-Case={track.get('worst_case_hours')}h | "
            f"Listed expectation={track.get('expected_public_score')}"
        )


def save_portfolio_json() -> Path:
    """Refuse to overwrite the JSON from the incomplete in-code stub."""
    raise SystemExit(
        "refusing to rewrite configs/submission_portfolio.json from the in-code stub; "
        "that stub drops top_k and thinking_budget and names candidates the tests do not lock"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Print the dual-track submission portfolio.")
    parser.add_argument(
        "--save",
        action="store_true",
        help="Rejected. Edit configs/submission_portfolio.json directly.",
    )
    args = parser.parse_args()
    if args.save:
        save_portfolio_json()
    print_portfolio_table()
    return 0

if __name__ == "__main__":
    sys.exit(main())
