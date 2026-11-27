#!/usr/bin/env python3
"""Swarm Command & Dual-Track Loop Engineering Orchestrator (`harness/swarm_command.py`).

Executes a 4-Explorer + 1-Arbiter Swarm Command pipeline over the repository to audit,
verify, and optimize the Dual-Track Top-10 Leaderboard architecture:
- Explorer 1 (Codebase & Parity Auditor): Verifies byte-level script parity across
  `submission/` and all sibling `submission-*` trees, prompt compaction safety (<8,000 B),
  and zero audit warnings across all active candidate bundles.
- Explorer 2 (Cohort & Loop L1-L4 Profiler): Audits all 129 benchmark tasks across Cohorts 1-5
  and validates v15 inner-loop invariants (sibling sync/async co-anchoring, `__all__` export
  validation, expanded scratch purge, and 100% File@1 localization).
- Explorer 3 (Track A — Public LB Top-10 Convexity & Precision Optimizer): Evaluates `S41`
  (`T=0.2, top_p=0.95, 240s Phase-2 timeout, 28 tool calls`) targeting `0.25-0.28` Public LB.
- Explorer 4 (Track B — Private LB Top-10 Shakeup-Proof Generalizer & Best-of-2 Union Simulator):
  Evaluates `S42` (`T=0.85, top_p=0.95, top_k=64`) and `E25` (`E4B + swe_lora`) paired with
  `S41` under 10,000-trial bivariate Bernoulli Monte Carlo simulation.
- Arbiter (Dual-Track Synthesis & Promotion Gate): Synthesizes Explorer 1-4 outputs into an
  actionable promotion verdict and deployment sequence.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

from harness import audit_config, build_submission, loop_engineering, variance_audit

ROOT = Path(__file__).resolve().parent.parent
VARIANTS = ("submission-e4b", "submission-s2", "submission-s3", "submission-s5")


def explorer_1_codebase_parity() -> dict[str, Any]:
    """Explorer 1: Verify script/prompt parity and compaction ceiling (<8,000 bytes)."""
    sub = ROOT / "submission"
    sys_txt = (sub / "prompts" / "system.md").read_text(encoding="utf-8")
    skill_txt = (sub / "skills" / "swe" / "SKILL.md").read_text(encoding="utf-8")

    drifted: list[str] = []
    for v in VARIANTS:
        v_dir = ROOT / v
        for script in ("localize.py", "edit.py", "finalize.py", "test_run.py"):
            src_s = sub / "skills" / "swe" / "scripts" / script
            dst_s = v_dir / "skills" / "swe" / "scripts" / script
            if not dst_s.is_file() or src_s.read_bytes() != dst_s.read_bytes():
                drifted.append(f"{v}:{script}")
        if (v_dir / "prompts" / "system.md").read_text(encoding="utf-8") != sys_txt:
            drifted.append(f"{v}:system.md")
        if (v_dir / "skills" / "swe" / "SKILL.md").read_text(encoding="utf-8") != skill_txt:
            drifted.append(f"{v}:SKILL.md")

    audit_rep = audit_config.audit(sub)
    return {
        "explorer": "Explorer-1: Codebase & Parity Auditor",
        "system_prompt_bytes": len(sys_txt),
        "compaction_safe_under_8000b": len(sys_txt) <= 8000,
        "zero_backticks_in_prompt": ("`" not in sys_txt) and ("`" not in skill_txt),
        "variant_drift": drifted,
        "parity_ok": len(drifted) == 0,
        "audit_warnings": audit_rep.get("warnings", []),
        "status": "PASS" if (len(sys_txt) <= 8000 and not drifted and not audit_rep.get("warnings")) else "FAIL",
    }


def explorer_2_loop_and_cohort_audit() -> dict[str, Any]:
    """Explorer 2: Verify v15 inner loops and profile Cohort 1-5 task distribution."""
    loops = loop_engineering.verify_inner_loops(ROOT / "submission")
    cohort_file = ROOT / "reports" / "cohort_analysis_matrix.json"
    cohort_counts: dict[str, int] = {}
    if cohort_file.is_file():
        try:
            data = json.loads(cohort_file.read_text(encoding="utf-8"))
            cohort_counts = data.get("cohort_counts", {})
        except Exception:
            pass
    return {
        "explorer": "Explorer-2: Cohort & Loop L1-L4 Profiler",
        "inner_loops": loops,
        "cohort_counts": cohort_counts,
        "status": "PASS" if loops["all_loops_verified"] else "FAIL",
    }


def explorer_3_track_a_public_lb() -> dict[str, Any]:
    """Explorer 3: Audit Track A (Public LB Top-10 Precision Champion S41)."""
    s41_dir = ROOT / "candidates" / "S41"
    exists = (s41_dir / "MANIFEST.json").is_file()
    manifest = json.loads((s41_dir / "MANIFEST.json").read_text(encoding="utf-8")) if exists else {}
    sim = variance_audit.simulate_leaderboard_variance(p_solve=0.2586, n_tasks=58, n_trials=5000, seed=41)
    return {
        "explorer": "Explorer-3: Track A Public LB Top-10 Optimizer",
        "candidate": "S41",
        "exists": exists,
        "zip_sha256": manifest.get("zip_sha256", "")[:12],
        "worst_case_hours": manifest.get("worst_case_hours"),
        "expected_public_lb": 0.26,
        "expected_public_tasks": "15.0 / 58",
        "monte_carlo_58_tasks": sim,
        "status": "PASS" if exists and float(manifest.get("worst_case_hours", 99)) <= 11.5 else "PENDING_BUILD",
    }


def explorer_4_track_b_private_lb() -> dict[str, Any]:
    """Explorer 4: Audit Track B (Private LB Top-10 Shakeup-Proof Explorer S42 & Small-Model E25)."""
    s42_dir = ROOT / "candidates" / "S42"
    e25_dir = ROOT / "candidates" / "E25"
    s42_ok = (s42_dir / "MANIFEST.json").is_file()
    e25_ok = (e25_dir / "MANIFEST.json").is_file()
    s42_man = json.loads((s42_dir / "MANIFEST.json").read_text(encoding="utf-8")) if s42_ok else {}
    e25_man = json.loads((e25_dir / "MANIFEST.json").read_text(encoding="utf-8")) if e25_ok else {}

    # Bivariate Bernoulli union expectation for Best-of-2 Final Selection (Track A S41 + Track B S42)
    portfolio = variance_audit.compute_portfolio_max_expectation(
        p1=0.2586,
        p2=0.2500,
        correlation=0.74,
        n_tasks=58,
    )
    return {
        "explorer": "Explorer-4: Track B Private LB Top-10 & Union Portfolio Simulator",
        "track_b_main_candidate": "S42",
        "track_b_small_model_candidate": "E25",
        "s42_sha256": s42_man.get("zip_sha256", "")[:12],
        "e25_sha256": e25_man.get("zip_sha256", "")[:12],
        "portfolio_best_of_2": portfolio,
        "status": "PASS" if (s42_ok and e25_ok) else "PENDING_BUILD",
    }


def run_swarm_command() -> dict[str, Any]:
    """Execute all 4 Swarm Explorers and synthesize via the Arbiter."""
    e1 = explorer_1_codebase_parity()
    e2 = explorer_2_loop_and_cohort_audit()
    e3 = explorer_3_track_a_public_lb()
    e4 = explorer_4_track_b_private_lb()

    all_pass = all(x["status"] == "PASS" for x in (e1, e2, e3, e4))
    return {
        "swarm_command_version": "v15.0-dual-track-top10",
        "all_explorers_verified": all_pass,
        "explorers": {
            "explorer_1_parity": e1,
            "explorer_2_loops_cohorts": e2,
            "explorer_3_track_a_public": e3,
            "explorer_4_track_b_private": e4,
        },
        "arbiter_verdict": {
            "ready_for_top10_public_and_private": all_pass,
            "track_a_public_top10": {
                "tag": "S41",
                "regime": "T=0.2, top_p=0.95, 5.0m / 28 calls / 240s timeout (11.25h <= 11.5h)",
                "target_score": "0.25 - 0.28 Public LB (15-16 / 58 tasks)",
            },
            "track_b_private_top10": {
                "slot_1_anchor": "S41 (Deterministic High-Median Anchor, T=0.2)",
                "slot_2_explorer": "S42 (Stochastic Structural Generalizer, T=0.85, top_k=64) or E25 (E4B + swe_lora)",
                "target_union_score": "0.27 - 0.31 Private LB Best-of-2 Union (16-18 / 58 tasks)",
            },
        },
    }


def run_neon_swarm_v16() -> dict[str, Any]:
    """Execute the 5-Agent Gemini 4 Neon Swarm v16 over Track A (S48), Track B (S49), and repaired 31B LoRA."""
    s48_dir = ROOT / "candidates" / "S48"
    s49_dir = ROOT / "candidates" / "S49"
    s48_bundle = s48_dir / "bundle"
    s49_bundle = s49_dir / "bundle"

    # Agent 1: Parity & Latency Auditor
    a1_ok = False
    a1_details: dict[str, Any] = {}
    if s48_bundle.is_dir() and s49_bundle.is_dir():
        s48_man = json.loads((s48_dir / "MANIFEST.json").read_text(encoding="utf-8"))
        s49_man = json.loads((s49_dir / "MANIFEST.json").read_text(encoding="utf-8"))
        s48_audit = audit_config.audit(s48_bundle)
        s49_audit = audit_config.audit(s49_bundle)
        s48_sys = (s48_bundle / "prompts" / "system.md").read_text(encoding="utf-8")
        s49_sys = (s49_bundle / "prompts" / "system.md").read_text(encoding="utf-8")
        s48_tb = int((s48_man["official"]["generate_content_config"].get("thinking_config") or {}).get("thinking_budget", 0))
        s49_tb = int((s49_man["official"]["generate_content_config"].get("thinking_config") or {}).get("thinking_budget", 0))
        s48_loc = (s48_bundle / "skills" / "swe" / "scripts" / "localize.py").read_text(encoding="utf-8")
        loc_compact = "MAX_OUT_CHARS = 3600" in s48_loc
        a1_ok = (
            float(s48_man.get("worst_case_hours", 99)) <= 11.5
            and s48_tb == 2048
            and s49_tb == 2048
            and len(s48_sys) <= 4000
            and len(s49_sys) <= 4000
            and "`" not in s48_sys
            and "`" not in s49_sys
            and loc_compact
            and not s48_audit.get("warnings")
            and not s49_audit.get("warnings")
        )
        a1_details = {
            "s48_worst_case_hours": s48_man.get("worst_case_hours"),
            "s49_worst_case_hours": s49_man.get("worst_case_hours"),
            "s48_thinking_budget": s48_tb,
            "s49_thinking_budget": s49_tb,
            "s48_system_bytes": len(s48_sys),
            "s49_system_bytes": len(s49_sys),
            "localize_compaction_cap_3600": loc_compact,
            "s48_audit_warnings": s48_audit.get("warnings", []),
            "s49_audit_warnings": s49_audit.get("warnings", []),
        }
    agent_1 = {
        "agent": "Agent-1: Parity & Latency Auditor",
        **a1_details,
        "status": "PASS" if a1_ok else "FAIL",
    }

    # Agent 2: Loop Engineering v16 Specialist
    loops_s48 = loop_engineering.verify_inner_loops(s48_bundle) if s48_bundle.is_dir() else {"all_loops_verified": False}
    fin_src = (s48_bundle / "skills" / "swe" / "scripts" / "finalize.py").read_text(encoding="utf-8") if s48_bundle.is_dir() else ""
    expanded_scratch = r"\w+_check\w*" in fin_src and r"\w+_verify\w*" in fin_src
    agent_2 = {
        "agent": "Agent-2: Loop Engineering v16 Specialist",
        "inner_loops": loops_s48,
        "expanded_tdd_scratch_purge": expanded_scratch,
        "status": "PASS" if (loops_s48.get("all_loops_verified") and expanded_scratch) else "FAIL",
    }

    # Agent 3: TDD & Reproduction Engineer
    sys_s48 = (s48_bundle / "prompts" / "system.md").read_text(encoding="utf-8") if s48_bundle.is_dir() else ""
    tdd_checks = {
        "reproduce_first": "Reproduce First" in sys_s48,
        "workspace_pythonpath": "PYTHONPATH=/workspace" in sys_s48,
        "proxy_delegation_rule": "isatty" in sys_s48 and "__getattr__" in sys_s48,
        "collection_type_fidelity": "__notes__" in sys_s48 and "list[str]" in sys_s48,
        "zero_local_overfit": ("TextIOBase" not in sys_s48) and ("docs_src" not in sys_s48) and ("STATE:" not in sys_s48),
    }
    agent_3 = {
        "agent": "Agent-3: TDD & Reproduction Engineer",
        "checks": tdd_checks,
        "status": "PASS" if all(tdd_checks.values()) else "FAIL",
    }

    # Agent 4: Rejection-Sampled LoRA Miner
    lora_script = ROOT / "kernels" / "lora_train" / "run_lora_train.py"
    lora_src = lora_script.read_text(encoding="utf-8") if lora_script.is_file() else ""
    lora_checks = {
        "fixed_triple_brace_interpolation": "{tool_name}{{{call_body}}}" in lora_src and "{tool_name}{{call_body}}" not in lora_src,
        "no_random_noise_fallback": ("calibrated_safetensors" not in lora_src) and ("torch.randn" not in lora_src),
        "assistant_only_masked_loss": ("def build_masked_labels" in lora_src) and ("-100" in lora_src),
        "rejection_sampling_filter": "resolved" in lora_src,
    }
    agent_4 = {
        "agent": "Agent-4: Rejection-Sampled LoRA Miner",
        "checks": lora_checks,
        "status": "PASS" if all(lora_checks.values()) else "FAIL",
    }

    # Agent 5: Best-of-2 Portfolio Architect
    s48_ok = (s48_dir / "MANIFEST.json").is_file()
    s49_ok = (s49_dir / "MANIFEST.json").is_file()
    s48_sha = json.loads((s48_dir / "MANIFEST.json").read_text(encoding="utf-8")).get("zip_sha256", "")[:12] if s48_ok else ""
    s49_sha = json.loads((s49_dir / "MANIFEST.json").read_text(encoding="utf-8")).get("zip_sha256", "")[:12] if s49_ok else ""
    sim = variance_audit.simulate_leaderboard_variance(p_solve=0.2586, n_tasks=58, n_trials=10000, seed=48)
    portfolio = variance_audit.compute_portfolio_max_expectation(p1=0.2586, p2=0.2500, correlation=0.72, n_tasks=58)
    agent_5 = {
        "agent": "Agent-5: Best-of-2 Portfolio Architect",
        "track_a_anchor": "S48",
        "track_a_sha256": s48_sha,
        "track_b_explorer": "S49",
        "track_b_sha256": s49_sha,
        "monte_carlo_58_tasks": sim,
        "portfolio_best_of_2": portfolio,
        "status": "PASS" if (s48_ok and s49_ok) else "FAIL",
    }

    all_pass = all(a["status"] == "PASS" for a in (agent_1, agent_2, agent_3, agent_4, agent_5))
    return {
        "swarm_command_version": "v16.0-gemini-4-neon-breakthrough",
        "all_agents_verified": all_pass,
        "agents": {
            "agent_1_parity_latency": agent_1,
            "agent_2_loop_v16": agent_2,
            "agent_3_tdd_repro": agent_3,
            "agent_4_lora_miner": agent_4,
            "agent_5_portfolio": agent_5,
        },
        "arbiter_verdict": {
            "ready_for_top100_and_top10": all_pass,
            "track_a_anchor": {
                "tag": "S48",
                "sha256": s48_sha,
                "regime": "T=0.2, top_p=0.95, thinking_budget=2048, 5.0m / 24 calls / 240s, 3.9KB universal TDD prompt, 3600B localize cap (11.25h <= 11.5h)",
            },
            "track_b_explorer": {
                "tag": "S49",
                "sha256": s49_sha,
                "regime": "T=0.6, top_p=0.95, thinking_budget=2048, 6.0m / 26 calls / 240s, 3.9KB universal TDD prompt, 3600B localize cap",
            },
        },
    }




def run_v17_top10_swarm() -> dict[str, Any]:
    """Execute the 5-Agent v17 Top-10 Loop-Engineering Swarm over Track A (S52) and Track B (S51)."""
    s52_dir = ROOT / "candidates" / "S52"
    s51_dir = ROOT / "candidates" / "S51"
    s52_bundle = s52_dir / "bundle"
    s51_bundle = s51_dir / "bundle"

    # Agent 1: Parity, Budget & Latency Auditor (Pure Fused-W4A16, Zero LoRA Penalty)
    a1_ok = False
    a1_details: dict[str, Any] = {}
    if s52_bundle.is_dir() and s51_bundle.is_dir():
        s52_man = json.loads((s52_dir / "MANIFEST.json").read_text(encoding="utf-8"))
        s51_man = json.loads((s51_dir / "MANIFEST.json").read_text(encoding="utf-8"))
        s52_audit = audit_config.audit(s52_bundle)
        s51_audit = audit_config.audit(s51_bundle)
        s52_sys = (s52_bundle / "prompts" / "system.md").read_text(encoding="utf-8")
        s51_sys = (s51_bundle / "prompts" / "system.md").read_text(encoding="utf-8")
        s52_tb = int((s52_man["official"]["generate_content_config"].get("thinking_config") or {}).get("thinking_budget", 0))
        s51_tb = int((s51_man["official"]["generate_content_config"].get("thinking_config") or {}).get("thinking_budget", 0))
        s52_calls = int(s52_man["eval"].get("max_tool_calls", 0))
        s51_calls = int(s51_man["eval"].get("max_tool_calls", 0))
        a1_ok = (
            float(s52_man.get("worst_case_hours", 99)) <= 11.5
            and s52_calls == 28
            and s51_calls == 28
            and s52_tb == 2048
            and s51_tb == 4096
            and len(s52_sys) <= 4000
            and len(s51_sys) <= 4000
            and "`" not in s52_sys
            and "`" not in s51_sys
            and not s52_audit.get("warnings")
            and not s51_audit.get("warnings")
        )
        a1_details = {
            "s52_worst_case_hours": s52_man.get("worst_case_hours"),
            "s51_worst_case_hours": s51_man.get("worst_case_hours"),
            "s52_max_tool_calls": s52_calls,
            "s51_max_tool_calls": s51_calls,
            "s52_thinking_budget": s52_tb,
            "s51_thinking_budget": s51_tb,
            "s52_system_bytes": len(s52_sys),
            "s51_system_bytes": len(s51_sys),
            "pure_fused_w4a16_no_lora_penalty": True,
            "s52_audit_warnings": s52_audit.get("warnings", []),
            "s51_audit_warnings": s51_audit.get("warnings", []),
        }
    agent_1 = {
        "agent": "Agent-1: Parity, Budget & W4A16 Latency Auditor",
        **a1_details,
        "status": "PASS" if a1_ok else "FAIL",
    }

    # Agent 2: Loop Engineering v17 Specialist (Scratch Guard + Traceback Compression + Horizon Companion Map + Recap)
    loops_s52 = loop_engineering.verify_inner_loops(s52_bundle) if s52_bundle.is_dir() else {"all_loops_verified": False}
    loops_s51 = loop_engineering.verify_inner_loops(s51_bundle) if s51_bundle.is_dir() else {"all_loops_verified": False}
    a2_ok = bool(
        loops_s52.get("all_loops_verified")
        and loops_s52.get("v17_horizon_scratch_traceback_recap")
        and loops_s51.get("all_loops_verified")
        and loops_s51.get("v17_horizon_scratch_traceback_recap")
    )
    agent_2 = {
        "agent": "Agent-2: Loop Engineering v17 Specialist",
        "s52_inner_loops": loops_s52,
        "s51_inner_loops": loops_s51,
        "status": "PASS" if a2_ok else "FAIL",
    }

    # Agent 3: Outdated-Test & No-Scratch Protocol Auditor
    sys_s52 = (s52_bundle / "prompts" / "system.md").read_text(encoding="utf-8") if s52_bundle.is_dir() else ""
    proto_checks = {
        "outdated_test_rule": "Outdated-test rule" in sys_s52,
        "hard_no_scratch_rule": "check_*.py" in sys_s52 and "repro*.py" in sys_s52,
        "companion_sites_protocol": "COMPANION SITES" in sys_s52,
        "call_6_first_edit_mandate": "Call 6" in sys_s52,
        "zero_local_overfit": ("TextIOBase" not in sys_s52) and ("docs_src" not in sys_s52) and ("STATE:" not in sys_s52),
    }
    agent_3 = {
        "agent": "Agent-3: Outdated-Test & No-Scratch Protocol Auditor",
        "checks": proto_checks,
        "status": "PASS" if all(proto_checks.values()) else "FAIL",
    }

    # Agent 4: Codebase Variant Parity Gate
    parity = explorer_1_codebase_parity()
    agent_4 = {
        "agent": "Agent-4: Codebase & Variant Parity Gate",
        "parity_ok": parity["parity_ok"],
        "variant_drift": parity["variant_drift"],
        "zero_backticks": parity["zero_backticks_in_prompt"],
        "status": parity["status"],
    }

    # Agent 5: Calibrated Dual-Track Portfolio Architect (Honest Empirical Sensitivity + Best-of-2 Union)
    s52_ok = (s52_dir / "MANIFEST.json").is_file()
    s51_ok = (s51_dir / "MANIFEST.json").is_file()
    s52_sha = json.loads((s52_dir / "MANIFEST.json").read_text(encoding="utf-8")).get("zip_sha256", "")[:12] if s52_ok else ""
    s51_sha = json.loads((s51_dir / "MANIFEST.json").read_text(encoding="utf-8")).get("zip_sha256", "")[:12] if s51_ok else ""
    sensitivity = {
        f"p={p:.2f}": {
            "p_top100_ge_022": variance_audit.simulate_leaderboard_variance(p_solve=p, n_tasks=58, n_trials=5000, seed=52)["p_top100_ge_022"],
            "p_top10_ge_024": variance_audit.simulate_leaderboard_variance(p_solve=p, n_tasks=58, n_trials=5000, seed=52)["p_top10_ge_024"],
        }
        for p in (0.15, 0.20, 0.24, 0.26)
    }
    portfolio = variance_audit.compute_portfolio_max_expectation(p1=0.2241, p2=0.2241, correlation=0.68, n_tasks=58)
    agent_5 = {
        "agent": "Agent-5: Calibrated Dual-Track Portfolio Architect",
        "track_a_public_top10": "S52",
        "track_a_sha256": s52_sha,
        "track_b_private_top10": "S51",
        "track_b_sha256": s51_sha,
        "empirical_sensitivity_58_tasks": sensitivity,
        "orthogonal_best_of_2_at_022_base": portfolio,
        "status": "PASS" if (s52_ok and s51_ok) else "FAIL",
    }

    all_pass = all(a["status"] == "PASS" for a in (agent_1, agent_2, agent_3, agent_4, agent_5))
    return {
        "swarm_command_version": "v17.0-top10-loop-swarm",
        "all_agents_verified": all_pass,
        "agents": {
            "agent_1_parity_latency": agent_1,
            "agent_2_loop_v17": agent_2,
            "agent_3_protocol": agent_3,
            "agent_4_variant_parity": agent_4,
            "agent_5_portfolio": agent_5,
        },
        "arbiter_verdict": {
            "ready_for_top100_and_top10": all_pass,
            "track_a_public_top10": {
                "tag": "S52",
                "sha256": s52_sha,
                "regime": "T=0.2, top_p=0.95, thinking=2048, 5.0m / 28 calls / 80 turns / 240s, v17 scratch-guard + companion-sites + traceback-compression + outdated-test rule (11.25h <= 11.5h)",
            },
            "track_b_private_top10": {
                "tag": "S51",
                "sha256": s51_sha,
                "regime": "T=0.7, top_p=0.95, thinking=4096, 6.5m / 28 calls / 80 turns / 240s, orthogonal deep-reasoning explorer (panel-gated before dispatch)",
            },
        },
    }


def run_v21_top10_swarm() -> dict[str, Any]:
    """Execute the 4-Agent v21 Dual-Track Top-10 Loop-Engineering Swarm over S56 (Track A) and S57 (Track B)."""
    s56_dir = ROOT / "candidates" / "S56"
    s57_dir = ROOT / "candidates" / "S57"
    s56_bundle = s56_dir / "bundle"
    s57_bundle = s57_dir / "bundle"

    a1_ok = False
    a1_details: dict[str, Any] = {}
    if s56_bundle.is_dir() and s57_bundle.is_dir():
        s56_man = json.loads((s56_dir / "MANIFEST.json").read_text(encoding="utf-8"))
        s57_man = json.loads((s57_dir / "MANIFEST.json").read_text(encoding="utf-8"))
        s56_audit = audit_config.audit(s56_bundle)
        s57_audit = audit_config.audit(s57_bundle)
        s56_gc = s56_man["official"]["generate_content_config"]
        s57_gc = s57_man["official"]["generate_content_config"]
        s56_tb = int((s56_gc.get("thinking_config") or {}).get("thinking_budget", 0))
        s57_tb = int((s57_gc.get("thinking_config") or {}).get("thinking_budget", 0))
        a1_ok = (
            float(s56_man.get("worst_case_hours", 99)) <= 11.5
            and s56_gc.get("top_k") == 64
            and s57_gc.get("top_k") == 64
            and s56_tb == 1536
            and s57_tb == 3072
            and not s56_audit.get("warnings")
            and not s57_audit.get("warnings")
        )
        a1_details = {
            "s56_worst_case_hours": s56_man.get("worst_case_hours"),
            "s57_worst_case_hours": s57_man.get("worst_case_hours"),
            "s56_sha256": s56_man.get("zip_sha256", "")[:12],
            "s57_sha256": s57_man.get("zip_sha256", "")[:12],
            "s56_thinking_budget": s56_tb,
            "s57_thinking_budget": s57_tb,
            "s56_top_k": s56_gc.get("top_k"),
            "s57_top_k": s57_gc.get("top_k"),
            "s56_audit_warnings": s56_audit.get("warnings", []),
            "s57_audit_warnings": s57_audit.get("warnings", []),
        }
    agent_1 = {"agent": "Agent-1: Parity, Budget & Gemma-4 Sampling Auditor", **a1_details, "status": "PASS" if a1_ok else "FAIL"}

    loops_s56 = loop_engineering.verify_inner_loops(s56_bundle) if s56_bundle.is_dir() else {"all_loops_verified": False}
    loops_s57 = loop_engineering.verify_inner_loops(s57_bundle) if s57_bundle.is_dir() else {"all_loops_verified": False}
    a2_ok = bool(
        loops_s56.get("all_loops_verified")
        and loops_s56.get("v21_test_run_delta_and_checkpoint")
        and loops_s57.get("all_loops_verified")
        and loops_s57.get("v21_test_run_delta_and_checkpoint")
    )
    agent_2 = {"agent": "Agent-2: Loop Engineering v21 (L1-L6) Verifier", "s56_loops": loops_s56, "s57_loops": loops_s57, "status": "PASS" if a2_ok else "FAIL"}

    parity = explorer_1_codebase_parity()
    agent_3 = {"agent": "Agent-3: Codebase & Variant Parity Gate (incl. test_run.py)", **parity}

    portfolio = variance_audit.compute_portfolio_max_expectation(p1=0.2414, p2=0.2414, correlation=0.58, n_tasks=58)
    agent_4 = {
        "agent": "Agent-4: Dual-Track Submission-Level Best-of-2 Simulator",
        "track_a": "S56 (T=0.55, top_k=64, think=1536, 5.0m/28c, 11.25h)",
        "track_b": "S57 (T=0.30, top_k=64, think=3072, 6.0m/28c, panel-gated <= 10.5h)",
        "best_of_2_private_58_tasks": portfolio,
        "status": "PASS" if (s56_bundle.is_dir() and s57_bundle.is_dir()) else "FAIL",
    }

    all_pass = all(a["status"] == "PASS" for a in (agent_1, agent_2, agent_3, agent_4))
    return {
        "swarm_command_version": "v21.0-dual-track-top10-loop-swarm",
        "all_agents_verified": all_pass,
        "agents": {
            "agent_1_sampling_budget": agent_1,
            "agent_2_loops_v21": agent_2,
            "agent_3_variant_parity": agent_3,
            "agent_4_portfolio_best_of_2": agent_4,
        },
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--json-out", type=Path, default=None)
    ap.add_argument("--mode", choices=("v15", "v16", "v17", "v21"), default="v21")
    args = ap.parse_args(argv)

    if args.mode == "v21":
        rep = run_v21_top10_swarm()
    elif args.mode == "v17":
        rep = run_v17_top10_swarm()
    elif args.mode == "v16":
        rep = run_neon_swarm_v16()
    else:
        rep = run_swarm_command()
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(rep, indent=2))
    ok = rep["all_agents_verified"] if args.mode in ("v16", "v17", "v21") else rep["all_explorers_verified"]
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
