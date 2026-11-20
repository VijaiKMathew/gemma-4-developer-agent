#!/usr/bin/env python3
"""Endgame Variance Simulation & Submission Allocation Model (P3-4).

Models leaderboard noise and pass@k variance across the 58 hidden tasks:
1. Simulates binomial / beta-binomial score variance across candidate submission pools.
2. Calculates confidence intervals for public vs private leaderboard shift.
3. Determines optimal submission cadence and identical-resubmit allocation
   to protect against scorer flakiness and noise.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent


def simulate_leaderboard_variance(
    p_solve: float = 0.32,
    n_tasks: int = 58,
    n_trials: int = 10000,
    seed: int = 42,
) -> dict[str, Any]:
    """Monte Carlo simulation of test score distribution on 58 hidden tasks."""
    import random
    rng = random.Random(seed)
    scores = []
    for _ in range(n_trials):
        solved = sum(1 for _ in range(n_tasks) if rng.random() < p_solve)
        scores.append(solved / n_tasks)

    scores.sort()
    mean_score = sum(scores) / len(scores)
    p05 = scores[int(0.05 * len(scores))]
    p50 = scores[int(0.50 * len(scores))]
    p95 = scores[int(0.95 * len(scores))]
    p_top100 = sum(1 for s in scores if s >= 0.22) / len(scores)
    p_top10 = sum(1 for s in scores if s >= 0.24) / len(scores)

    return {
        "p_solve": p_solve,
        "n_tasks": n_tasks,
        "mean_score": round(mean_score, 4),
        "median_score": round(p50, 4),
        "ci_90": [round(p05, 4), round(p95, 4)],
        "tasks_solved_ci_90": [int(round(p05 * n_tasks)), int(round(p95 * n_tasks))],
        "p_top100_ge_022": round(p_top100, 4),
        "p_top10_ge_024": round(p_top10, 4),
    }


def compute_portfolio_max_expectation(
    p1: float = 0.32,
    p2: float = 0.30,
    correlation: float = 0.80,
    n_tasks: int = 58,
) -> dict[str, Any]:
    """Calculate expected maximum score across two correlated submissions."""
    # Using Gaussian copula approximation for bivariate Bernoulli
    # E[max(X, Y)] = E[X] + E[Y] - E[min(X, Y)]
    joint_solve = p1 * p2 + correlation * math.sqrt(p1 * (1 - p1) * p2 * (1 - p2))
    p_union = p1 + p2 - joint_solve
    expected_tasks = round(p_union * n_tasks, 1)

    return {
        "p_single_best": p1,
        "p_portfolio_union": round(p_union, 4),
        "expected_max_tasks": expected_tasks,
        "gain_over_single": round((p_union - p1) * n_tasks, 2),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--p1", type=float, default=0.32)
    ap.add_argument("--p2", type=float, default=0.30)
    args = ap.parse_args()

    sim = simulate_leaderboard_variance(p_solve=args.p1)
    port = compute_portfolio_max_expectation(p1=args.p1, p2=args.p2)
    print(json.dumps({"simulation": sim, "portfolio": port}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
