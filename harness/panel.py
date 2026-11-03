"""Deterministic task panels derived from the soundness/discrimination study.

Primary signal is the 40 public sound tasks that separate agent configurations.
The 10 always-resolved tasks are a sanity check; the 64 never-resolved public tasks
are excluded from promotion decisions but reported separately.
"""

from __future__ import annotations

import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PANEL = ROOT / "configs" / "panel.json"
TASKS = ROOT / "data" / "raw" / "tasks.jsonl"


def load_panel(path: Path = PANEL) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def task_ids(name: str = "discriminating", panel: dict | None = None) -> list[str]:
    panel = panel or load_panel()
    if name not in panel:
        raise KeyError(f"unknown panel {name!r}; available: {sorted(k for k in panel if isinstance(panel[k], list))}")
    return list(panel[name])


def select(name: str = "discriminating", n: int | None = None, seed: int = 0, repos: list[str] | None = None) -> list[str]:
    ids = task_ids(name)
    if repos:
        tasks = load_tasks()
        keep = set(repos)
        ids = [t for t in ids if tasks[t].get("repo") in keep]
    ids = sorted(ids)
    if n is not None and n < len(ids):
        rng = random.Random(seed)
        ids = sorted(rng.sample(ids, n))
    return ids


def load_tasks(path: Path = TASKS) -> dict[str, dict]:
    out: dict[str, dict] = {}
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                row = json.loads(line)
                out[row["instance_id"]] = row
    return out


def summary(panel: dict | None = None) -> dict:
    panel = panel or load_panel()
    return panel.get("counts", {k: len(v) for k, v in panel.items() if isinstance(v, list)})


def main() -> int:
    print(json.dumps(summary(), indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
