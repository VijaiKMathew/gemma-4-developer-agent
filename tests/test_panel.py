from harness import panel


def test_counts():
    s = panel.summary()
    assert s["public_sound"] == 114
    assert s["discriminating"] == 40
    assert s["always"] == 10
    assert s["never"] == 64


def test_selection_is_deterministic():
    a = panel.select("discriminating", n=7, seed=3)
    b = panel.select("discriminating", n=7, seed=3)
    assert a == b
    assert len(a) == 7
    assert set(a) <= set(panel.task_ids("discriminating"))


def test_selection_changes_with_seed():
    assert panel.select("discriminating", n=7, seed=1) != panel.select("discriminating", n=7, seed=2)


def test_repo_filter():
    ids = panel.select("public_sound", repos=["psf/requests"])
    tasks = panel.load_tasks()
    assert ids and all(tasks[i]["repo"] == "psf/requests" for i in ids)
