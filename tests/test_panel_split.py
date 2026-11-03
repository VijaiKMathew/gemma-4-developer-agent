import json

from harness.panel_split import split

import pytest


SOLVABLE = json.loads(
    (__import__("pathlib").Path(__file__).resolve().parent.parent / "configs" / "panel_solvable.json").read_text()
)


def test_split_is_deterministic_and_pure():
    d1, h1 = split(SOLVABLE)
    d2, h2 = split(SOLVABLE)
    assert d1 == d2 and h1 == h2
    assert sorted(d1 + h1) == sorted(SOLVABLE)
    assert not set(d1) & set(h1)


def test_split_is_repo_stratified():
    _, h = split(SOLVABLE)
    repos = [t.split("_", 1)[0] for t in h]
    assert repos.count("fastapi") == 2
    assert repos.count("rich") == 3


def test_all_holdout_tasks_are_holdout_sized():
    d, h = split(SOLVABLE)
    assert len(h) == 5
    assert len(d) == len(SOLVABLE) - 5
