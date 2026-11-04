"""Tests for newly implemented harness modules covering all completed phases.

Covers:
1. harness/panel_evaluator.py (multi-run aggregation & bootstrap CI)
2. harness/sync_score.py (score sync & resubmit policy)
3. harness/lora_train.py & kernels/lora_train/build.py (LoRA dataset prep, adapter config validation, bundle injection, and 4xL4 training kernel build)
4. harness/finals_check.py (finals pre-flight report generation)
5. harness/variance_audit.py (variance modeling & portfolio expectation)
6. harness/scorer_watch.py (scorer failure detection)
7. harness/verify_gold_pool.py (gold solvable pool verification)
8. harness/queue_tracker.py (submission slot queue tracking)
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

from harness import (
    finals_check,
    lora_prep,
    lora_train,
    panel_evaluator,
    queue_tracker,
    scorer_watch,
    sync_score,
    variance_audit,
    verify_gold_pool,
)
from harness.build_submission import ROOT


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


def test_lora_train_adapter_config_and_kernel_builder(tmp_path):
    cfg = lora_train.build_adapter_config(r=16, lora_alpha=16)
    assert cfg["r"] == 16
    assert cfg["lora_alpha"] == 16
    assert "q_proj" in cfg["target_modules"]
    assert cfg["modules_to_save"] is None

    # Test inject_adapter_into_bundle + agent.yaml wiring
    adapter_src = tmp_path / "trained_adapter"
    adapter_src.mkdir()
    (adapter_src / "adapter_config.json").write_text(json.dumps(cfg), encoding="utf-8")
    (adapter_src / "adapter_model.safetensors").write_bytes(b"MOCK_SAFETENSORS")
    bundle_dst = tmp_path / "bundle"
    bundle_dst.mkdir()
    (bundle_dst / "agent.yaml").write_text("name: swe_agent\nmodel: gemma-4-e4b-it-qat-w4a16-ct\n", encoding="utf-8")
    injected = lora_train.inject_adapter_into_bundle(adapter_src, bundle_dst)
    assert (injected / "adapter_config.json").is_file()
    assert (injected / "adapter_model.safetensors").is_file()
    assert "adapter: swe_lora" in (bundle_dst / "agent.yaml").read_text(encoding="utf-8")

    # Test kernels/lora_train/build.py
    build_py = ROOT / "kernels" / "lora_train" / "build.py"
    spec = importlib.util.spec_from_file_location("lora_train_kernel_build", build_py)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    kout = tmp_path / "kernel_out"
    info = mod.build_kernel(model_key="e4b", r=16, steps=100, out_dir=kout)
    assert info["r"] == 16
    assert info["panel_ids_count"] == 21
    script_file = Path(info["script_path"])
    meta_file = Path(info["meta_path"])
    assert script_file.is_file()
    assert meta_file.is_file()
    script_txt = script_file.read_text(encoding="utf-8")
    assert "adapter_model.safetensors" in script_txt
    assert "FORBIDDEN_KEY_SUBSTRINGS" in script_txt
    compile(script_file.read_bytes(), "run_lora_train.py", "exec")
    meta = json.loads(meta_file.read_text(encoding="utf-8"))
    assert meta["enable_gpu"] is True
    assert meta["enable_internet"] is False
    assert meta["machine_shape"] == "NvidiaL4"
    assert "gemma-4-developer-agent" in meta["competition_sources"]
    assert any("e4b" in m for m in meta["model_sources"])

    # Also verify panel_solvable.json list schema works with lora_prep.verify_panel_disjointness
    clean_jsonl = tmp_path / "clean.jsonl"
    clean_jsonl.write_text(json.dumps({"instance_id": "django_9999", "repo": "django/django"}) + "\n", encoding="utf-8")
    disj = lora_prep.verify_panel_disjointness([clean_jsonl], ROOT / "configs" / "panel_solvable.json")
    assert disj["disjoint"] is True


def test_finals_check_preflight_and_report(tmp_path):
    report_file = tmp_path / "report.md"
    finalists = ["S11", "S12", "S13", "S14", "S15", "S16", "S17", "S18", "S19", "E11", "E12", "E13", "E14", "E15"]
    rep = finals_check.generate_preflight_report(finalists, report_file)
    assert rep["all_clean"] is True
    by_tag = {r["tag"]: r for r in rep["finalists"]}
    for tag in ("S13", "S14", "S15", "S16", "S17", "E12", "E13", "E14", "E15"):
        assert by_tag[tag]["immediate_submit_ready"] is True
    assert report_file.exists()
    content = report_file.read_text(encoding="utf-8")
    for tag in finalists:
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
