import json

from harness.report import compare, result_rows


def make_run(root, name, rows):
    run = root / name
    run.mkdir()
    (run / "summary.json").write_text(json.dumps({"n": len(rows), "resolved": sum(r["agent"]["resolved"] for r in rows)}))
    (run / "per_task.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    return run


def test_result_rows_and_compare(tmp_path):
    a = make_run(tmp_path, "A", [{"id": "t1", "repo": "r", "agent": {"resolved": True, "patch_chars": 10}, "gold": {"resolved": True}}])
    b = make_run(tmp_path, "B", [{"id": "t1", "repo": "r", "agent": {"resolved": False, "patch_chars": 0}, "gold": {"resolved": True}}])
    assert result_rows(a)[0]["agent"] is True
    table = compare([a, b])
    assert table[0]["A"] is True
    assert table[0]["B"] is False
