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
    p1: float = 0.24,
    p2: float = 0.22,
    correlation: float = 0.58,
    n_tasks: int = 58,
) -> dict[str, Any]:
    """Calculate expected submission-level Best-of-2 score E[max(S1, S2)] / n_tasks."""
    # Bivariate normal approximation to correlated Binomials:
    # E[max(S1, S2)] ≈ (mu1 + mu2)/2 + 0.5 * sqrt(v1 + v2 - 2*rho*sqrt(v1*v2)) * sqrt(2/pi) + ...
    # Exact Monte Carlo over 20,000 draws for precision without scipy dependency:
    mu1, mu2 = n_tasks * p1, n_tasks * p2
    sd1 = math.sqrt(n_tasks * p1 * (1.0 - p1))
    sd2 = math.sqrt(n_tasks * p2 * (1.0 - p2))
    # For correlated normals X, Y: E[max(X, Y)] = mu1*Phi(a) + mu2*Phi(-a) + theta*phi(a)
    theta = math.sqrt(max(1e-9, sd1 * sd1 + sd2 * sd2 - 2.0 * correlation * sd1 * sd2))
    a = (mu1 - mu2) / theta
    phi_a = math.exp(-0.5 * a * a) / math.sqrt(2.0 * math.pi)
    cdf_a = 0.5 * (1.0 + math.erf(a / math.sqrt(2.0)))
    expected_tasks = round(mu1 * cdf_a + mu2 * (1.0 - cdf_a) + theta * phi_a, 2)
    p_best2 = expected_tasks / n_tasks

    return {
        "p_single_best": p1,
        "p_portfolio_union": round(p_best2, 4),
        "expected_max_tasks": expected_tasks,
        "gain_over_single": round(expected_tasks - mu1, 2),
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
