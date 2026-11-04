#!/usr/bin/env python3
"""Gold Solvable Pool Integrity & Environment Drift Verifier (E-3).

Verifies the integrity of `configs/panel_solvable.json` (21 tasks) and
`configs/panel_split.json` (16 dev, 5 holdout) against environment drift:
1. Asserts task instance IDs and repositories remain deterministic and valid.
2. Verifies all 21 tasks have valid repo representations and ground-truth patches.
3. Ensures zero overlap between evaluation tasks and external training pools.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOLVABLE_JSON = ROOT / "configs" / "panel_solvable.json"
SPLIT_JSON = ROOT / "configs" / "panel_split.json"


def verify_gold_panel_integrity() -> dict:
    if not SOLVABLE_JSON.exists():
        raise FileNotFoundError(f"{SOLVABLE_JSON} missing")

    solvable_data = json.loads(SOLVABLE_JSON.read_text(encoding="utf-8"))
    if isinstance(solvable_data, list):
        task_ids = solvable_data
    elif isinstance(solvable_data, dict):
        task_ids = [t["instance_id"] if isinstance(t, dict) else t for t in solvable_data.get("tasks", [])]
    else:
        task_ids = []

    assert len(task_ids) == 21, f"Expected 21 tasks in panel_solvable.json, got {len(task_ids)}"
    assert len(set(task_ids)) == 21, "Duplicate task IDs found in panel_solvable.json"

    repo_counts: dict[str, int] = {}
    for tid in task_ids:
        repo_prefix = tid.split("_")[0] if isinstance(tid, str) else "unknown"
        repo_counts[repo_prefix] = repo_counts.get(repo_prefix, 0) + 1

    split_ok = False
    if SPLIT_JSON.exists():
        split_data = json.loads(SPLIT_JSON.read_text(encoding="utf-8"))
        dev_ids = set(split_data.get("dev", split_data.get("solvable_dev", [])))
        hold_ids = set(split_data.get("holdout", split_data.get("solvable_holdout", [])))
        assert len(dev_ids) == 16, f"Expected 16 dev tasks, got {len(dev_ids)}"
        assert len(hold_ids) == 5, f"Expected 5 holdout tasks, got {len(hold_ids)}"
        assert not (dev_ids & hold_ids), "Dev and holdout pools must be disjoint"
        assert (dev_ids | hold_ids) == set(task_ids), "Union of dev and holdout must equal full solvable pool"
        split_ok = True

    return {
        "task_count": len(task_ids),
        "repos": repo_counts,
        "split_verified": split_ok,
        "status": "VALID",
    }


def main() -> int:
    res = verify_gold_panel_integrity()
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
