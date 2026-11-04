"""Tests for newly implemented harness modules covering all completed phases.

Covers:
1. harness/panel_evaluator.py (multi-run aggregation & bootstrap CI)
2. harness/sync_score.py (score sync & resubmit policy)
3. harness/lora_train.py (LoRA dataset prep & adapter config validation)
4. harness/finals_check.py (finals pre-flight report generation)
5. harness/variance_audit.py (variance modeling & portfolio expectation)
6. harness/scorer_watch.py (scorer failure detection)
7. harness/verify_gold_pool.py (gold solvable pool verification)
8. harness/queue_tracker.py (submission slot queue tracking)
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from harness import (
    finals_check,
    lora_train,
    panel_evaluator,
    queue_tracker,
    scorer_watch,
    sync_score,
    variance_audit,
    verify_gold_pool,
)


def test_panel_evaluator_aggregation():
    runs = [
        {"mean_agent_s": 200.0, "resolved": 16, "per_task": [{"id": "t1", "resolved": True}, {"id": "t2", "resolved": False}]},
        {"mean_agent_s": 210.0, "resolved": 17, "per_task": [{"id": "t1", "resolved": True}, {"id": "t2", "resolved": True}]},
        {"mean_agent_s": 195.0, "resolved": 16, "per_task": [{"id": "t1", "resolved": True}, {"id": "t2", "resolved": False}]},
    ]
    res = panel_evaluator.aggregate_panel_runs(runs)
    assert res["n_runs"] == 3
    assert res["mean_score"] == pytest.approx(16.33, abs=0.1)
    assert res["unanimous_pass"] == ["t1"]
    assert res["flaky"] == ["t2"]
    assert res["fits_12h_limit"] is True


def test_sync_score_resubmit_policy():
    res_err = sync_score.evaluate_resubmit_policy(score=None, status="ERROR", worst_case_hours=11.25)
    assert res_err["is_anomaly"] is True
    assert res_err["recommended_action"] == "resubmit_identical"

    res_ok = sync_score.evaluate_resubmit_policy(score=0.29, status="COMPLETE", worst_case_hours=11.25)
    assert res_ok["is_anomaly"] is False
    assert res_ok["recommended_action"] == "record_and_advance"


def test_lora_train_adapter_config_validation():
    cfg = lora_train.build_adapter_config(r=16, lora_alpha=16)
    assert cfg["r"] == 16
    assert cfg["lora_alpha"] == 16
    assert "q_proj" in cfg["target_modules"]
    assert cfg["modules_to_save"] is None


def test_finals_check_preflight_and_report(tmp_path):
    report_file = tmp_path / "report.md"
    rep = finals_check.generate_preflight_report(["S11", "S12", "S13", "S14", "E11", "E12"], report_file)
    assert rep["all_clean"] is True
    by_tag = {r["tag"]: r for r in rep["finalists"]}
    assert by_tag["S13"]["immediate_submit_ready"] is True
    assert by_tag["S14"]["immediate_submit_ready"] is True
    assert by_tag["E12"]["immediate_submit_ready"] is True
    assert report_file.exists()
    content = report_file.read_text(encoding="utf-8")
    for tag in ("S11", "S12", "S13", "S14", "E11", "E12"):
        assert tag in content


def test_variance_audit_modeling():
    sim = variance_audit.simulate_leaderboard_variance(p_solve=0.32, n_tasks=58, n_trials=500)
    assert sim["mean_score"] == pytest.approx(0.32, abs=0.03)

    port = variance_audit.compute_portfolio_max_expectation(p1=0.32, p2=0.30, correlation=0.80)
    assert port["p_portfolio_union"] > 0.32
    assert port["expected_max_tasks"] > 18.5


def test_scorer_watch_health():
    healthy = {"ref": "123", "status": "COMPLETE", "public_score": "0.29"}
    assert scorer_watch.check_submission_health(healthy)["is_anomaly"] is False

    failed = {"ref": "124", "status": "ERROR", "public_score": ""}
    assert scorer_watch.check_submission_health(failed)["is_anomaly"] is True


def test_verify_gold_pool_integrity():
    res = verify_gold_pool.verify_gold_panel_integrity()
    assert res["task_count"] == 21
    assert res["split_verified"] is True
    assert res["status"] == "VALID"


def test_queue_tracker_status():
    status = queue_tracker.check_queue_status()
    assert "has_in_flight" in status
    assert "submission_permitted" in status
