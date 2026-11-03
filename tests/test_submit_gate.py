import json

from harness.submit import budget_gate


def test_lean_budget_fits():
    ok, why = budget_gate({"worst_case_hours": 11.25})
    assert ok and "fits" in why


def test_proven_budget_requires_measurement():
    ok, why = budget_gate({"worst_case_hours": 17.25})
    assert not ok and "no measured" in why


def test_proven_budget_with_fitting_measurement(tmp_path):
    s = tmp_path / "summary.json"
    s.write_text(json.dumps({"agent_phase_s_mean": 277.0}))
    ok, why = budget_gate({"worst_case_hours": 17.25}, s)
    assert ok and "projected" in why


def test_proven_budget_with_slow_measurement(tmp_path):
    s = tmp_path / "summary.json"
    s.write_text(json.dumps({"agent_phase_s_mean": 400.0}))
    ok, _ = budget_gate({"worst_case_hours": 17.25}, s)
    assert not ok
