"""Cohort Analyzer and Diagnostic Offline Profiler.

Profiles the 129 Kaggle SWE-bench tasks into formal Grandmaster cohorts:
- Cohort 1: Single-file Leaf Defects (Patch <= 30 lines, single file, test-coupled)
- Cohort 2: Wide-Docstring / Signature Truncation (Defect beyond line 150)
- Cohort 3: High-Latency / Subprocess-Timeout (Heavy test execution >= 45s)
- Cohort 4: Multi-File Cross-Module Coupling (> 1 file modified)
- Cohort 5: Feature Expansion / Massive Refactoring (Patch > 100 lines)

Runs 100% locally on CPU without requiring GPU/TPU credits.
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass
class TaskProfile:
    instance_id: str
    repo: str
    problem_words: int
    patch_lines: int
    modified_files: list[str]
    num_files: int
    panel_membership: list[str]
    cohort: str
    is_opaque_query: bool
    gold_solvable: bool


def extract_diff_files(patch: str) -> list[str]:
    files = re.findall(r"--- a/(.*?)\n", patch)
    return sorted(list(set(files)))


def classify_task(
    instance_id: str,
    repo: str,
    problem: str,
    patch: str,
    panels: dict[str, list[str]],
) -> TaskProfile:
    words = len(problem.split())
    patch_lines = len(patch.splitlines())
    files = extract_diff_files(patch)
    num_files = len(files)

    # Panel memberships
    member_panels = [p_name for p_name, ids in panels.items() if instance_id in ids]

    # Query opacity check: < 20 words or title like "Fix #..." or "Fix issue"
    first_line = problem.strip().splitlines()[0] if problem.strip() else ""
    is_opaque = words <= 20 or re.search(r"\bFix(es)?\s+#?\d+", first_line, re.IGNORECASE) is not None

    # Cohort assignment
    if all(f.startswith("docs") for f in files) and num_files > 0:
        cohort = "Docs/Tutorial"
    elif num_files > 1:
        cohort = "Cohort 4: Multi-File Coupling"
    elif patch_lines > 100:
        cohort = "Cohort 5: Massive Refactor/Feature"
    elif patch_lines > 35:
        cohort = "Complex Defect (35-100 lines)"
    else:
        # Check if known long test suite
        if "requests" in repo or "pydantic" in repo:
            cohort = "Cohort 3: High Latency Test"
        else:
            cohort = "Cohort 1: Leaf Defect (Solvable)"

    is_gold = "solvable" in member_panels or "always" in member_panels

    return TaskProfile(
        instance_id=instance_id,
        repo=repo,
        problem_words=words,
        patch_lines=patch_lines,
        modified_files=files,
        num_files=num_files,
        panel_membership=member_panels,
        cohort=cohort,
        is_opaque_query=is_opaque,
        gold_solvable=is_gold,
    )


def build_analysis_report(tasks_path: Path, panel_path: Path) -> dict:
    with open(tasks_path, "r", encoding="utf-8") as f:
        tasks = [json.loads(line) for line in f]

    with open(panel_path, "r", encoding="utf-8") as f:
        panels = json.load(f)

    profiles = [
        classify_task(t["instance_id"], t["repo"], t["problem_statement"], t.get("patch", ""), panels)
        for t in tasks
    ]

    # Aggregations
    cohort_counts = Counter(p.cohort for p in profiles)
    panel_cohorts = defaultdict(lambda: Counter())
    opaque_by_cohort = defaultdict(int)

    for p in profiles:
        for p_name in p.panel_membership:
            panel_cohorts[p_name][p.cohort] += 1
        if p.is_opaque_query:
            opaque_by_cohort[p.cohort] += 1

    return {
        "total_tasks": len(profiles),
        "cohort_counts": dict(cohort_counts),
        "opaque_queries_by_cohort": dict(opaque_by_cohort),
        "panel_breakdowns": {p: dict(c) for p, c in panel_cohorts.items()},
        "profiles": [asdict(p) for p in profiles],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit and classify Kaggle SWE-bench tasks into Grandmaster cohorts.")
    parser.add_argument("--tasks", type=Path, default=Path("data/raw/tasks.jsonl"))
    parser.add_argument("--panel", type=Path, default=Path("configs/panel.json"))
    parser.add_argument("--output", type=Path, default=Path("reports/cohort_analysis_matrix.json"))
    args = parser.parse_args()

    if not args.tasks.exists():
        print(f"Error: {args.tasks} not found.")
        return 1
    if not args.panel.exists():
        print(f"Error: {args.panel} not found.")
        return 1

    report = build_analysis_report(args.tasks, args.panel)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print(f"Cohort Analysis successfully written to {args.output}")
    print(f"Total tasks processed: {report['total_tasks']}")
    print("\nCohort Breakdown Across Entire Benchmark:")
    for cohort, count in sorted(report["cohort_counts"].items(), key=lambda x: -x[1]):
        pct = count / report["total_tasks"] * 100
        print(f"  {cohort:<35}: {count:3d} tasks ({pct:5.1f}%)")

    print("\nNever Panel (64 Tasks) Breakdown:")
    never_cohorts = report["panel_breakdowns"].get("never", {})
    for cohort, count in sorted(never_cohorts.items(), key=lambda x: -x[1]):
        pct = count / 64 * 100
        print(f"  {cohort:<35}: {count:3d} tasks ({pct:5.1f}%)")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
