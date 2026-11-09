# Scope: Interim Roadmap & Execution Checklist

## Objective
Deliver an actionable, highly detailed interim guide in `reports/interim_action_plan.md` to guide actions while Kaggle quota is depleted before 00:00:00 UTC reset.

## Architecture & Layout
- Target deliverable: `reports/interim_action_plan.md`
- Referenced codebase artifacts:
  - `paper/PAPER.md` (Paper Track draft)
  - Candidates: S38, S36, S37, E23, E24 in `candidates/`
  - Reports: `reports/goals/`, Phase 7 forensic findings, runs log `runs.csv`
  - Harness/verification scripts: `harness/verify.py`, `harness/build_submission.py`, `harness/audit_config.py`, `harness/local_sandbox.py`
  - Test suites: unit & regression tests

## Feature Inventory & Requirements
| # | Requirement | Description | Deliverable Section |
|---|-------------|-------------|---------------------|
| 1 | Paper Track Preparation | Detailed outline, experimental sections, figures/tables from Phase 7 findings for `paper/PAPER.md` ($35k prize, due 2026-11-12 23:59 UTC) | Section 1 |
| 2 | Candidate Validation & Offline Benchmarking | Local/offline verification steps for frozen candidates S38, S36, S37, E23, E24 without Kaggle quota | Section 2 |
| 3 | Submission Scheduling & Protocol | Step-by-step sequence, conditions, preflights for post-reset (00:00:00 UTC) submissions | Section 3 |
| 4 | Chronological Action Checklist | Prioritized checklist partitioned into Before Reset (Interim) and After Reset (Submission Window) | Section 4 |
| 5 | Non-Negotiable Safety & Guardrails | Absolute ban on unauthorized Kaggle submissions; preserving 483/483 passing tests and clean git tree | Section 5 |

## Verification Plan
- Worker writes `reports/interim_action_plan.md`.
- Reviewers verify completeness against all requirements and R1/R2 acceptance criteria.
- Challengers empirically check offline validation command accuracy and consistency with codebase scripts.
- Forensic auditor verifies zero Kaggle calls, clean git tree, 483 passing tests, and no cheating/mocking.
