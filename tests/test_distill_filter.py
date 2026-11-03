import json

from harness.distill_filter import filter_trajectory, leak_index, loop_index

ok_msgs = [
    {"tool_calls": [{"function": {"name": "read_file", "arguments": json.dumps({"filepath": "/workspace/src/mod.py"})}}]},
    {"tool_calls": [{"function": {"name": "edit_file", "arguments": json.dumps({"filepath": "/workspace/src/mod.py", "old_string": "a", "new_string": "b"})}}]},
]
good = {"instance_id": "t_ok", "messages": ok_msgs, "patch": "+++ b/src/mod.py\n-a\n+b\n"}
leak = {"instance_id": "t_leak", "messages": [{"tool_calls": [{"function": {"name": "run_command", "arguments": json.dumps({"command": "find / -name x"})}}]}], "patch": "+++ b/src/a.py\n+b\n"}
identical = lambda i: {"tool_calls": [{"function": {"name": "run_command", "arguments": json.dumps({"command": "pytest"})}}]}
loopy = {"instance_id": "t_loop", "messages": ok_msgs + [identical(i) for i in range(3)], "patch": "+++ b/src/a.py\n+b\n"}
prot = {"instance_id": "t_prot", "messages": ok_msgs, "patch": "+++ b/tests/test_mod.py\n+b\n"}
nopatch = {"instance_id": "t_nopatch", "messages": ok_msgs, "patch": ""}


def test_ok_trajectory_kept():
    ok, why = filter_trajectory(good, set(), 2)
    assert ok and "ok" in why


def test_outside_workspace_read_rejected():
    assert leak_index(leak["messages"]) == 0
    ok, why = filter_trajectory(leak, set(), 2)
    assert not ok and "outside" in why


def test_identical_call_loop_rejected_from_third():
    assert loop_index(loopy["messages"], 2) == 2
    ok, why = filter_trajectory(loopy, set(), 2)
    assert not ok and "loop" in why


def test_protected_only_patch_rejected():
    ok, why = filter_trajectory(prot, set(), 2)
    assert not ok and "protected" in why


def test_empty_patch_rejected_and_empty_id_short_circuits():
    ok, why = filter_trajectory(nopatch, set(), 2)
    assert not ok and "patch" in why
    ok, why = filter_trajectory(good, {"t_ok"}, 2)
    assert not ok and "empty-patch-resolves" in why
