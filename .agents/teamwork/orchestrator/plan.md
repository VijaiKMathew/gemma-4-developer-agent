# Plan: Interim Roadmap & Execution Checklist

## 1. Survey Phase (Parallel Explorers)
Spawn 3 Explorers in parallel with complementary focus areas:
- **Explorer 1 (Paper Track & Phase 7 Forensics Focus)**:
  - Investigate `paper/PAPER.md`, `paper/`, and relevant report files in `reports/` (especially Phase 7 forensic findings, recent goal reports, ablation results).
  - Identify current paper structure, missing sections, target word counts/format, experimental tables/figures needed from Phase 7 findings, and concrete drafting priorities for the 2026-11-12 deadline ($35k prize pool).
- **Explorer 2 (Candidates & Offline Validation Focus)**:
  - Investigate candidate directories in `candidates/` (specifically S38, S36, S37, E23, E24), bundle configurations, diffs/patches, and model types.
  - Investigate offline verification tools: `harness/build_submission.py`, `harness/verify.py`, `harness/audit_config.py`, `harness/local_sandbox.py`, unit test suite (`pytest`).
  - Determine exact command lines, offline execution steps, parameter checks, bundle size checks, and local validation steps that require 0 Kaggle quota.
- **Explorer 3 (Submission Scheduling & Safety Protocol Focus)**:
  - Investigate `runs.csv`, `harness/submit.py`, `configs/competition.json`, rules in `AGENTS.md`.
  - Document the exact submission reset timing (00:00:00 UTC), candidate priority order, preflight checklists, bundle verification checks, and verification steps required before any future user-directed submission.
  - Review non-negotiable safety guardrails (never submit without explicit user directive, preserve 483/483 tests, 0 uncommitted regressions).

## 2. Synthesis & Worker Dispatch
- Synthesize the 3 Explorer handoffs into a consolidated brief.
- Dispatch `teamwork_worker` to author `reports/interim_action_plan.md` with:
  1. Executive Summary & Timeline context
  2. Paper Track Preparation Plan (`paper/PAPER.md`)
  3. Candidate Validation & Offline Benchmarking Guide (S38, S36, S37, E23, E24)
  4. Next Submission Protocol & Zero-Unforced-Error Preflight Checklist
  5. Chronological Action Checklist (Interim Window vs Reset Window)
  6. Non-Negotiable Safety & Guardrail Policy

## 3. Review, Challenge, and Audit
- Dispatch 2 `teamwork_reviewer` agents for independent review.
- Dispatch 2 `teamwork_challenger` agents for adversarial stress-testing.
- Dispatch `teamwork_auditor` for forensic integrity and safety verification (clean 483/483 tests, zero Kaggle submission calls).

## 4. Gate Evaluation & Delivery
- Collect verdicts in `GATE_STATUS.md`.
- Ensure all pass criteria are met.
- Notify parent sentinel via `send_message`.
