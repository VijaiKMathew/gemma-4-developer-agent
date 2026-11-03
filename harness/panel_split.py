"""Deterministic dev/holdout split of the gold-solvable panel.

The 21-task solvable pool is our only measured dev environment, and arm designs
(cohort failures, prompt tuning) are all derived from it. Without a split, every
promotion is validated on the tasks it was tuned on - selection noise toward the
panel instead of the hidden ~120-task scoring set.

This produces a seeded, repo-stratified split recorded to configs/panel_split.json:

    dev      (~15 tasks)  - arms are measured and tuned here (3+ runs)
    holdout  (~6 tasks)   - touched ONLY to confirm a promoted finalist
                           (never for cohort analysis or prompt iteration)

    uv run python -m harness.panel_split [--seed 0]

The split is stable under regeneration: same inputs, same seed, same output
(re-verification belongs in tests/test_panel_split.py).
"""

from __future__ import annotations

import argparse
import json
import random
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOLVABLE = ROOT / "configs" / "panel_solvable.json"
SPLIT = ROOT / "configs" / "panel_split.json"
CREATED = "2026-11-03"
HOLDOUT_SIZES = {"fastapi": 2, "rich": 3, "requests": 0}  # requests pool has 1 task
SEED = 0


def split(solvable: list[str], seed: int = SEED, holdout_sizes: dict[str, int] | None = None) -> tuple[list[str], list[str]]:
    holdout_sizes = holdout_sizes or HOLDOUT_SIZES
    by_repo: dict[str, list[str]] = defaultdict(list)
    for tid in solvable:
        by_repo[tid.split("_", 1)[0]].append(tid)
    holdout: list[str] = []
    for repo, size in sorted(holdout_sizes.items()):
        pool = sorted(by_repo.get(repo, []))
        take = min(size, len(pool))
        if take:
            holdout.extend(random.Random(f"{seed}:{repo}").sample(pool, take))
    dev = sorted(set(solvable) - set(holdout))
    return dev, sorted(holdout)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seed", type=int, default=SEED)
    a = ap.parse_args(argv)
    solvable = json.loads(SOLVABLE.read_text(encoding="utf-8"))
    dev, holdout = split(solvable, seed=a.seed)
    doc = {
        "created": CREATED,
        "rule": "repo-stratified deterministic split of configs/panel_solvable.json; holdout is confirmation-only",
        "seed": a.seed,
        "dev": dev,
        "holdout": holdout,
    }
    SPLIT.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"dev": len(dev), "holdout": len(holdout), "file": str(SPLIT)}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
