"""Regression and invariant tests for the Gemini 4 Neon Swarm v16 Breakthrough (S48, S49, 5-Agent Swarm)."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True

from harness import audit_config, loop_engineering, swarm_command, variance_audit
from harness.build_submission import ROOT


def _load_bundle_script(bundle_dir: Path, name: str):
    path = bundle_dir / "skills" / "swe" / "scripts" / name
    spec = importlib.util.spec_from_file_location(f"neon_{bundle_dir.name}_{name[:-3]}", path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_s48_and_s49_bundles_pass_neon_v16_invariants():
    for tag, expected_temp, expected_time in (("S48", 0.2, 5.0), ("S49", 0.6, 6.0)):
        bundle = ROOT / "candidates" / tag / "bundle"
        assert bundle.is_dir(), f"Missing frozen bundle for {tag}"
        rep = audit_config.audit(bundle)
        assert rep["warnings"] == [], f"{tag} has unexpected audit warnings: {rep['warnings']}"
        assert rep["eval"]["max_time_minutes"] == expected_time
        assert rep["eval"]["timeout_seconds"] == 240

        sys_md = (bundle / "prompts" / "system.md").read_text(encoding="utf-8")
        assert len(sys_md) <= 4000, f"{tag} system.md must stay <= 4000 bytes, got {len(sys_md)}"
        assert "`" not in sys_md, f"{tag} system.md must have zero backticks"
        assert "STATE:" not in sys_md
        assert "TextIOBase" not in sys_md
        assert "docs_src" not in sys_md
        assert "Reproduce First" in sys_md
        assert "PYTHONPATH=/workspace" in sys_md
        assert "isatty" in sys_md and "__getattr__" in sys_md
        assert "__notes__" in sys_md and "list[str]" in sys_md

        loc = _load_bundle_script(bundle, "localize.py")
        assert loc.MAX_OUT_CHARS == 3600
        assert loc.SOURCE_MAX_CHARS == 3000

        fin = _load_bundle_script(bundle, "finalize.py")
        assert fin.SCRATCH.search("edge_check.py")
        assert fin.SCRATCH.search("tdd_verify.py")
        assert fin.SCRATCH.search("issue_poc.py")
        assert fin.SCRATCH.search("stream_bug.py")
        assert not fin.SCRATCH.search("rich/traceback.py")

        loops = loop_engineering.verify_inner_loops(bundle)
        assert loops["all_loops_verified"] is True

        manifest = json.loads((ROOT / "candidates" / tag / "MANIFEST.json").read_text(encoding="utf-8"))
        gc = manifest["official"]["generate_content_config"]
        assert gc["temperature"] == expected_temp
        assert gc["top_p"] == 0.95
        assert gc["thinking_config"]["thinking_budget"] == 2048
        assert gc["thinking_config"]["include_thoughts"] is True


def test_neon_swarm_v16_5_agents_all_pass():
    rep = swarm_command.run_neon_swarm_v16()
    assert rep["swarm_command_version"] == "v16.0-gemini-4-neon-breakthrough"
    assert rep["all_agents_verified"] is True
    assert rep["arbiter_verdict"]["ready_for_top100_and_top10"] is True
    assert rep["arbiter_verdict"]["track_a_anchor"]["tag"] == "S48"
    assert rep["arbiter_verdict"]["track_b_explorer"]["tag"] == "S49"
    sim = rep["agents"]["agent_5_portfolio"]["monte_carlo_58_tasks"]
    assert "p_top100_ge_022" in sim
    assert "p_top10_ge_024" in sim
    assert sim["p_top100_ge_022"] >= 0.70


def test_variance_audit_reports_top100_and_top10_probabilities():
    sim = variance_audit.simulate_leaderboard_variance(p_solve=0.2586, n_tasks=58, n_trials=5000, seed=48)
    assert 0.70 <= sim["p_top100_ge_022"] <= 0.95
    assert 0.50 <= sim["p_top10_ge_024"] <= 0.85
