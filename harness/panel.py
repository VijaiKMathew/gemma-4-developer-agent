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

EMPTY_PATCH_TASKS = frozenset({"requests_7309", "requests_7315", "requests_7427", "rich_3468"})


def load_panel(path: Path | None = None) -> dict:
    return json.loads((path or PANEL).read_text(encoding="utf-8"))


def tasks_available() -> bool:
    """True when the gitignored competition tasks exist in this checkout.

    A clean worktree only checks tracked files, so ``data/raw`` is absent until
    ``harness.fetch_data`` runs or the caller symlinks it from the main checkout.
    Callers (tests, panels) must use this to skip rather than crash when data is missing.
    """
    return TASKS.is_file()


def task_ids(name: str = "discriminating", panel: dict | None = None, exclude_empty_patch: bool = False) -> list[str]:
    panel = panel or load_panel()
    if name not in panel:
        raise KeyError(f"unknown panel {name!r}; available: {sorted(k for k in panel if isinstance(panel[k], list))}")
    ids = list(panel[name])
    if exclude_empty_patch:
        ids = [i for i in ids if i not in EMPTY_PATCH_TASKS]
    return ids


def select(name: str = "discriminating", n: int | None = None, seed: int = 0, repos: list[str] | None = None, exclude_empty_patch: bool = False) -> list[str]:
    ids = task_ids(name, exclude_empty_patch=exclude_empty_patch)
    if repos:
        tasks = load_tasks()
        keep = set(repos)
        ids = [t for t in ids if tasks[t].get("repo") in keep]
    ids = sorted(ids)
    if n is not None and n < len(ids):
        rng = random.Random(seed)
        ids = sorted(rng.sample(ids, n))
    return ids


DEFAULT_TASKS = ROOT / "data" / "raw" / "tasks.jsonl"


def load_tasks(path: Path | None = None) -> dict[str, dict]:
    path = path or TASKS
    if not path.is_file() and path == DEFAULT_TASKS and ROOT.parent.name == ".worktrees":
        fallback = ROOT.parent.parent / "data" / "raw" / "tasks.jsonl"
        if fallback.is_file():
            path = fallback
    if not path.is_file():
        raise FileNotFoundError(
            f"{path} not found: competition data is gitignored; run "
            "`uv run python -m harness.fetch_data --all` or symlink data/raw from the main checkout"
        )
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
