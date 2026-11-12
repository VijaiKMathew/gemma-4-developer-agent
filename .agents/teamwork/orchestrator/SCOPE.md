# Scope: Kaggle Gemma 4 Developer Agent Top 10 & #1 Strategy

## Objective
Research and formulate an actionable strategy and technical roadmap to reach the Top 10 (score >= 0.24, ~14/58 tasks) and challenge #1 (score 0.29, ~17/58 tasks) on the Kaggle Gemma 4 Developer Agent leaderboard, saved to `reports/top10_leaderboard_strategy.md`.

## Architecture & Layout
- Target deliverable: `reports/top10_leaderboard_strategy.md`
- Referenced codebase artifacts:
  - `results/` (eval runs, per_task.jsonl, trace artifacts)
  - `reports/POST_OPS_REMEDIATION_AND_S38_REPORT.md` (failure logs, remediation history)
  - `runs.csv` (complete historical submission records)
  - `candidates/` (S1 baseline champion, S15–S33, S38, S40 staged mechanisms)
  - `AGENTS.md` (competition constraints, cluster limits, disproven arms)
  - `configs/competition.json`, `configs/panel.json`
  - `harness/` (build_submission, verify, audit_config, grade, local_sandbox)
  - Offline SOTA SWE-agent literature & Kaggle benchmarks

## Feature Inventory & Requirements
| # | Requirement | Description | Deliverable Section |
|---|-------------|-------------|---------------------|
| 1 | R1: Leaderboard Gap Decomposition & Mathematical Budget Constraints | Mathematical breakdown of S1 (0.15, ~9/58) to Top 10 (0.24, ~14/58) and #1 (0.29, ~17/58) across 120-task cluster budget (worst_case_hours <= 11.5h). Per-task time/turn allocations, pass@k / single-draw distributions, regression risk. | Section 1 & 2 |
| 2 | R2: Empirical Failure Forensics & Mechanism Trace Analysis | Root-cause analysis of S15–S33 regressions vs S1 citing repository trace artifacts (`results/`, `reports/`, `runs.csv`). Assessment of staged S40 candidate mechanisms (multi-file parallel variants, __all__ re-exports, untracked git cleanup, 240s Phase-2 timeout). | Section 3 |
| 3 | R3: SOTA SWE-Agent Synthesis & Architectural Proposals | External SOTA SWE-agent techniques compatible with offline Kaggle environment & AGENTS.md rules. Concrete architectural proposals, marginal task gains, projected wall-clock runtimes. | Section 4 |
| 4 | R4: Prioritized Technical Roadmap & Execution Plan | Ranked action plan, validation protocols, decision matrix, and risk mitigation strategies leading to Top 10 / #1 without violating constraints. | Section 5 & 6 |
| 5 | Guardrail & Constraint Adherence | Zero edits to test files/configs; bundle < 3 GiB; zero live Kaggle submissions or remote GPU expenditures; 100% adherence to AGENTS.md. | Throughout |

## Verification Plan
- Worker writes `reports/top10_leaderboard_strategy.md`.
- Reviewers verify strategic completeness, mathematical correctness, and R1-R4 acceptance criteria.
- Challengers verify mathematical calculations (120-task budget <= 11.5h), empirical trace citation existence, and constraint compliance.
- Forensic Auditor verifies zero illegal modifications, genuine implementation, and zero cheating.
