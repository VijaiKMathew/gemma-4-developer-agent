"""Budget guards for the scorer's 12-hour sequential limit.

Two checks:
1. Worst case: every task uses its full per-task cap.
2. Measured projection: the dev panel's mean agent time x 120 + setup.

The second is the binding check for the proven 8-min family because sessions end
early on solved tasks; the first catches reckless budgets.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

TASKS = 120
SETUP_MIN_PER_TASK = 0.5
FIXED_SETUP_MIN = 15
LIMIT_H = 12.0
MARGIN_H = 0.5
MEASURED_LIMIT_H = 11.0  # AGENTS.md: measured panels must project <= 11.0 h to ship


def worst_case_hours(cap_minutes: float, tasks: int = TASKS) -> float:
    return (tasks * (cap_minutes + SETUP_MIN_PER_TASK) + FIXED_SETUP_MIN) / 60


def projected_hours(mean_agent_s: float, tasks: int = TASKS, setup_s: float = 30.0) -> float:
    return tasks * (mean_agent_s + setup_s) / 3600


def measured_hours(mean_agent_s: float, tasks: int = TASKS, setup_s: float = 30.0) -> float:
    """Projection including the fixed setup block the scorer charges once per run."""
    return projected_hours(mean_agent_s, tasks, setup_s) + FIXED_SETUP_MIN / 60


def within_limit(hours: float) -> bool:
    return hours <= LIMIT_H - MARGIN_H


def measured_within_limit(hours: float) -> bool:
    return hours <= MEASURED_LIMIT_H


def from_summary_obj(summary: object, name: str = "summary", tasks: int = TASKS) -> dict:
    if not isinstance(summary, dict):
        raise ValueError(f"{name}: summary must be a JSON object")  # noqa: TRY004
    raw = summary.get("agent_phase_s_mean")
    mean = None
    if isinstance(raw, (int, float)) and not isinstance(raw, bool) and raw > 0:
        mean = float(raw)
    hours = round(measured_hours(mean, tasks), 2) if mean is not None else 0.0
    return {
        "panel": name,
        "mean_agent_s": mean,
        "projected_hours": hours,
        "ok": mean is not None and measured_within_limit(measured_hours(mean, tasks)),
    }


def from_summary(path: Path, tasks: int = TASKS) -> dict:
    return from_summary_obj(json.loads(path.read_text(encoding="utf-8")), path.name, tasks)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--cap-minutes", type=float)
    ap.add_argument("--summary", type=Path)
    a = ap.parse_args(argv)
    if a.cap_minutes is not None:
        h = worst_case_hours(a.cap_minutes)
        print(json.dumps({"cap_minutes": a.cap_minutes, "worst_case_hours": round(h, 2), "ok": within_limit(h)}, indent=1))
    if a.summary:
        print(json.dumps(from_summary(a.summary), indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
