import json

from harness.mlx_eval import Workspace, initial_prompt, parse_text_calls


def test_parse_xml_tool_call():
    calls = parse_text_calls('<run_command>\n{"command": "ls"}\n</run_command>')
    assert calls[0]["function"]["name"] == "run_command"
    assert json.loads(calls[0]["function"]["arguments"]) == {"command": "ls"}


def test_parse_fenced_json_tool_call():
    calls = parse_text_calls('```json\n{"name": "submit_patch", "arguments": {}}\n```')
    assert calls[0]["function"]["name"] == "submit_patch"


def test_initial_prompt_has_issue_and_budget(tmp_path):
    prompt = initial_prompt({"repo": "org/repo", "problem_statement": "Fix the thing", "hints_text": ""}, {"max_time_minutes": 5, "max_tool_calls": 20, "max_turns": 60, "timeout_seconds": 60}, tmp_path)
    assert "Fix the thing" in prompt
    assert "5 minutes" in prompt
    assert "20 calls" in prompt


def test_edit_file_replaces_unique_string(tmp_path):
    f = tmp_path / "mod.py"
    f.write_text("x = 1\ny = 2\n")
    ws = Workspace(tmp_path, {"max_time_minutes": 5, "max_tool_calls": 20, "max_turns": 60, "timeout_seconds": 60})
    out = json.loads(ws._edit_file("mod.py", "y = 2", "y = 3"))
    assert out["status"] == "ok"
    assert f.read_text() == "x = 1\ny = 3\n"


def test_edit_file_rejects_non_unique(tmp_path):
    f = tmp_path / "mod.py"
    f.write_text("x = 1\nx = 1\n")
    ws = Workspace(tmp_path, {"max_time_minutes": 5, "max_tool_calls": 20, "max_turns": 60, "timeout_seconds": 60})
    out = json.loads(ws._edit_file("mod.py", "x = 1", "x = 2"))
    assert out["status"] == "error"
    assert "not unique" in out["error_message"]
