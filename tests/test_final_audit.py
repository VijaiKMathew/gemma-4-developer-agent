import os
import zipfile

import pytest

from harness import submit
from harness.fetch_data import _safe_extract_zip


def test_submit_lock_is_atomic_and_owner_checked(monkeypatch, tmp_path):
    lock = tmp_path / "submit.lock"
    monkeypatch.setattr(submit, "LOCK", lock)
    submit.acquire_lock()
    assert lock.read_text().strip() == str(os.getpid())
    with pytest.raises(SystemExit):
        submit.acquire_lock()
    submit.release_lock(expected_pid=os.getpid() + 9999)
    assert lock.exists()
    submit.release_lock(expected_pid=os.getpid())
    assert not lock.exists()


def test_safe_extract_zip_allows_dot_directory_entries(tmp_path):
    archive = tmp_path / "safe.zip"
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr("./", "")
        z.writestr("data/file.txt", "ok")
    out = tmp_path / "out"
    _safe_extract_zip(archive, out)
    assert (out / "data" / "file.txt").read_text() == "ok"


def test_clean_worktree_data_fallback_is_scoped_to_worktrees(monkeypatch, tmp_path):
    from harness import panel
    main = tmp_path / "repo"
    worktree = main / ".worktrees" / "review"
    (worktree / "data" / "raw").mkdir(parents=True)
    (main / "data" / "raw").mkdir(parents=True)
    tasks = main / "data" / "raw" / "tasks.jsonl"
    tasks.write_text('{"instance_id": "x", "repo": "r"}\n', encoding="utf-8")
    monkeypatch.setattr(panel, "ROOT", worktree, raising=False)
    monkeypatch.setattr(panel, "DEFAULT_TASKS", worktree / "data" / "raw" / "tasks.jsonl", raising=False)
    monkeypatch.setattr(panel, "TASKS", panel.DEFAULT_TASKS, raising=False)
    assert panel.load_tasks() == {"x": {"instance_id": "x", "repo": "r"}}

    monkeypatch.setattr(panel, "ROOT", main / "nested", raising=False)
    monkeypatch.setattr(panel, "DEFAULT_TASKS", main / "nested" / "data" / "raw" / "tasks.jsonl", raising=False)
    monkeypatch.setattr(panel, "TASKS", panel.DEFAULT_TASKS, raising=False)
    with pytest.raises(FileNotFoundError, match="fetch_data"):
        panel.load_tasks()
