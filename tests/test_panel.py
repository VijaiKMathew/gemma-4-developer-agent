import pytest

from harness import panel

REQUIRES_TASKS = pytest.mark.skipif(
    not panel.tasks_available(),
    reason="data/raw/tasks.jsonl is gitignored; run `uv run python -m harness.fetch_data --all`",
)


def test_counts():
    s = panel.summary()
    assert s["public_sound"] == 114
    assert s["discriminating"] == 40
    assert s["always"] == 10
    assert s["never"] == 64


def test_promotion_panel_pins_52_task_discrimination_study():
    p = panel.load_panel()
    public = set(p["promotion_public"])
    unavailable = set(p["promotion_unavailable"])
    assert len(public) == 40
    assert len(unavailable) == 12
    assert len(p["promotion"]) == 52
    assert public <= set(p["discriminating"])
    assert not public & unavailable
    assert set(p["promotion"]) == public | unavailable


def test_selection_is_deterministic():
    a = panel.select("discriminating", n=7, seed=3)
    b = panel.select("discriminating", n=7, seed=3)
    assert a == b
    assert len(a) == 7
    assert set(a) <= set(panel.task_ids("discriminating"))


def test_selection_changes_with_seed():
    assert panel.select("discriminating", n=7, seed=1) != panel.select("discriminating", n=7, seed=2)


def test_unknown_panel_raises_keyerror_with_available_names():
    with pytest.raises(KeyError, match="discriminating"):
        panel.task_ids("nonexistent_panel")


def test_select_without_repos_needs_no_raw_data(tmp_path, monkeypatch):
    """configs/panel.json is tracked, so selection must work in a clean worktree."""
    monkeypatch.setattr(panel, "TASKS", tmp_path / "missing" / "tasks.jsonl")
    assert not panel.tasks_available()
    ids = panel.select("discriminating", n=5)
    assert len(ids) == 5


def test_load_tasks_raises_actionable_error_when_data_missing(tmp_path, monkeypatch):
    monkeypatch.setattr(panel, "TASKS", tmp_path / "missing" / "tasks.jsonl")
    with pytest.raises(FileNotFoundError, match="fetch_data"):
        panel.load_tasks()


def test_select_with_repos_raises_actionable_error_when_data_missing(tmp_path, monkeypatch):
    monkeypatch.setattr(panel, "TASKS", tmp_path / "missing" / "tasks.jsonl")
    with pytest.raises(FileNotFoundError, match="fetch_data"):
        panel.select("public_sound", repos=["psf/requests"])


def test_tasks_available_tracks_file(tmp_path, monkeypatch):
    monkeypatch.setattr(panel, "TASKS", tmp_path / "tasks.jsonl")
    assert not panel.tasks_available()
    panel.TASKS.write_text('{"instance_id": "x", "repo": "r"}\n', encoding="utf-8")
    assert panel.tasks_available()
    assert panel.load_tasks() == {"x": {"instance_id": "x", "repo": "r"}}


@REQUIRES_TASKS
def test_repo_filter():
    ids = panel.select("public_sound", repos=["psf/requests"])
    tasks = panel.load_tasks()
    assert ids and all(tasks[i]["repo"] == "psf/requests" for i in ids)
