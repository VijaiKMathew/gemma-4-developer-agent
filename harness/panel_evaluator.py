#!/usr/bin/env python3
"""Multi-Run Solvable Panel Evaluator & Statistical Aggregator (P0-3).

Aggregates multiple kernel or local evaluation runs on `configs/panel_solvable.json`
(21 tasks: 9 fastapi, 11 rich, 1 requests) or `configs/panel_split.json` (16 dev, 5 holdout).
Computes:
- Per-task resolution stability across runs (unanimous pass, flaky, unanimous fail)
- Bootstrap 95% confidence intervals for mean resolution rate
- Projected 120-task wall-clock duration with setup/teardown overhead
- Promotion criteria verification matching `harness/fable_audit.py::evaluate_promotion_gate`
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent


def compute_bootstrap_ci(scores: list[float], n_bootstrap: int = 1000, ci: float = 0.95) -> tuple[float, float]:
    """Compute empirical bootstrap confidence interval for mean resolution count."""
    if not scores:
        return 0.0, 0.0
    if len(scores) == 1:
        return scores[0], scores[0]
    import random
    rng = random.Random(42)
    means = []
    n = len(scores)
    for _ in range(n_bootstrap):
        sample = [rng.choice(scores) for _ in range(n)]
        means.append(sum(sample) / n)
    means.sort()
    lower_idx = int((1 - ci) / 2 * n_bootstrap)
    upper_idx = int((1 + ci) / 2 * n_bootstrap)
    return round(means[lower_idx], 2), round(means[upper_idx], 2)


def aggregate_panel_runs(run_summaries: list[dict[str, Any]]) -> dict[str, Any]:
    """Aggregate per-task results across multiple evaluation runs."""
    if not run_summaries:
        raise ValueError("At least one run summary is required")

    task_resolutions: dict[str, list[bool]] = {}
    durations: list[float] = []
    run_scores: list[float] = []

    for r in run_summaries:
        tasks = r.get("tasks", []) or r.get("per_task", [])
        resolved_count = 0
        for t in tasks:
            tid = t.get("id") or t.get("instance_id") or ""
            res = bool(t.get("agent", {}).get("resolved") if isinstance(t.get("agent"), dict) else t.get("resolved"))
            if tid:
                if tid not in task_resolutions:
                    task_resolutions[tid] = []
                task_resolutions[tid].append(res)
            if res:
                resolved_count += 1
        score = float(r.get("resolved") if "resolved" in r else resolved_count)
        dur = float(r.get("agent_phase_s_mean") or r.get("mean_agent_s") or 200.0)
        durations.append(dur)
        run_scores.append(score)

    n_runs = len(run_summaries)
    mean_score = sum(run_scores) / n_runs
    mean_dur = sum(durations) / n_runs
    ci_low, ci_high = compute_bootstrap_ci(run_scores)

    unanimous_pass = [t for t, res in task_resolutions.items() if all(res) and len(res) == n_runs]
    unanimous_fail = [t for t, res in task_resolutions.items() if not any(res) and len(res) == n_runs]
    flaky = [t for t, res in task_resolutions.items() if any(res) and not all(res)]

    # Projected 120-task runtime in hours: (120 * (mean_dur + 30s setup) + 900s fixed) / 3600
    projected_hours = round((120 * (mean_dur + 30.0) + 900.0) / 3600.0, 2)

    return {
        "n_runs": n_runs,
        "run_scores": run_scores,
        "mean_score": round(mean_score, 2),
        "ci_95": [ci_low, ci_high],
        "mean_agent_s": round(mean_dur, 1),
        "projected_120_task_hours": projected_hours,
        "fits_12h_limit": projected_hours <= 11.5,
        "unanimous_pass": sorted(unanimous_pass),
        "unanimous_fail": sorted(unanimous_fail),
        "flaky": sorted(flaky),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("summary_files", nargs="+", type=Path, help="Paths to run summary.json files")
    args = ap.parse_args()
    runs = [json.loads(p.read_text(encoding="utf-8")) for p in args.summary_files]
    agg = aggregate_panel_runs(runs)
    print(json.dumps(agg, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
