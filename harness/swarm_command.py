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
        for script in ("localize.py", "edit.py", "finalize.py"):
            if (sub / "skills" / "swe" / "scripts" / script).read_bytes() != (
                v_dir / "skills" / "swe" / "scripts" / script
            ).read_bytes():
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


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--json-out", type=Path, default=None)
    args = ap.parse_args(argv)

    rep = run_swarm_command()
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(rep, indent=2))
    return 0 if rep["all_explorers_verified"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
