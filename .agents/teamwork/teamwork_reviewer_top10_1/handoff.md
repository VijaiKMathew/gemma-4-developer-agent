# Review Report & Handoff: Top-10 Leaderboard Strategy Review

**Reviewer:** Reviewer 1 (Independent Strategy Reviewer & Adversarial Critic)  
**Target Deliverable:** `/Users/vijaikm/Documents/Other-AI-stuff/3-kaggle/gemma-4-developer-agent/reports/top10_leaderboard_strategy.md`  
**Review Verdict:** **`APPROVE`** (with Minor Non-Blocking Findings & Strategic Recommendations)  
**Date:** 2026-11-12T08:13:00Z  

---

## 1. Observation

Direct empirical observations, measurements, and cross-verifications conducted on the target deliverable against codebase artifacts:

1. **Mathematical Budget Invariants (`harness/guard.py` & `harness/build_submission.py`):**
   - In `harness/guard.py:25-36`:
     ```python
     TASKS = 120
     SETUP_MIN_PER_TASK = 0.5
     FIXED_SETUP_MIN = 15
     LIMIT_H = 12.0
     MARGIN_H = 0.5
     MEASURED_LIMIT_H = 11.0
     def worst_case_hours(cap_minutes: float, tasks: int = TASKS) -> float:
         return (tasks * (cap_minutes + SETUP_MIN_PER_TASK) + FIXED_SETUP_MIN) / 60
     def measured_hours(mean_agent_s: float, tasks: int = TASKS, setup_s: float = 30.0) -> float:
         return tasks * (mean_agent_s + setup_s) / 3600 + FIXED_SETUP_MIN / 60
     ```
   - In `reports/top10_leaderboard_strategy.md:85-99`, the derivation of the maximum unconditioned cap gives:
     $\text{worst\_case\_hours} = \frac{120 \times (\text{cap} + 0.5) + 15}{60} \le 11.5 \implies \text{cap}_{\text{max}} \le 5.125\text{ min} = 307.5\text{ s}$.
   - For `max_time_minutes: 5.0`: $\frac{120 \times 5.5 + 15}{60} = \mathbf{11.25\text{ hours}} \le 11.5\text{ h}$.
   - For the proven 8.0m arm (`reports/top10_leaderboard_strategy.md:107-115`), `measured_hours` $\le 11.0\text{ h}$ yields:
     $\frac{120 \times (\bar{T}_{\text{agent}} + 30)}{3600} + \frac{15}{60} \le 11.0 \implies \bar{T}_{\text{agent}} \le \mathbf{292.5\text{ s}} = 4\text{m } 52.5\text{s}$.
   - All algebraic derivations in Section 1.2–1.3 match the repository codebase exactly.

2. **S1 Duration Distribution & Bimodal Dynamics (`results/kaggle_eval_S1/agent_eval/per_task.jsonl`):**
   - Independent verification script over all 21 tasks in `results/kaggle_eval_S1/agent_eval/per_task.jsonl` yielded:
     - Total tasks: 21
     - Solved count: 16 tasks, Mean duration = **`177.11s`** (Report claims: **`177.1s`**)
     - Unsolved count: 5 tasks, Mean duration = **`281.08s`** (Report claims: **`281.1s`**)
     - Specific tasks:
       - `fastapi_14492`: resolved = True, duration = `55.9s`, tool calls = 11 (Report: 55.9s)
       - `rich_3454`: resolved = True, duration = `91.0s`, tool calls = 11 (Report: 91.0s)
       - `rich_3882`: resolved = True, duration = `102.1s`, tool calls = 17 (Report: 102.1s)
       - `fastapi_14873`: resolved = False, duration = `304.5s`, tool calls = 20 (Report: 304.5s, 20/20)
       - `rich_3506`: resolved = False, duration = `302.0s`, tool calls = 5 (Report: 302.0s, 5/20)
       - `rich_3521`: resolved = False, duration = `301.9s`, tool calls = 18 (Report: 301.9s, 18/20)
       - `rich_3676`: resolved = False, duration = `299.8s`, tool calls = 20 (Report: 299.8s, 20/20)
       - `rich_4077`: resolved = False, duration = `197.2s`, tool calls = 15 (Report: 197.2s, 15/20)
   - Every single reported duration and tool call count matches the raw JSONL trace lines verbatim.

3. **Statistical Confidence Intervals & Regression Modeling:**
   - Independent calculation of 95% Wilson score confidence intervals:
     - S1 (9/58): $[4.86, 15.62]$ tasks ($8.4\%$–$26.9\%$). Matches report table line 176.
     - Top 10 (14/58): $[8.68, 21.19]$ tasks ($15.0\%$–$36.5\%$). Matches report table line 177.
     - Rank #1 (17/58): $[11.12, 24.37]$ tasks ($19.2\%$–$42.0\%$). Matches report table line 178.
   - Binomial single-draw probability for S1 scoring $\ge 14$: $5.72\%$ (Report: $5.72\%$).
   - Binomial single-draw probability for True Top 10 scoring $\ge 14$: $55.05\%$ (Report: $55.05\%$).
   - Break-even regression rate for $K=19, M=+3$: $3/19 = 15.79\%$ (Report: $15.79\%$).

4. **Regression History in `runs.csv` and `reports/POST_OPS_REMEDIATION_AND_S38_REPORT.md`:**
   - In `runs.csv`:
     - S1: public_score = 0.15, COMPLETE
     - S15: public_score = 0.12, COMPLETE ("auto-smoke test")
     - S24: public_score = 0.1, COMPLETE
     - S28: public_score = 0.13, COMPLETE
     - S31: public_score = 0.13, COMPLETE
     - S33: public_score = 0.12, COMPLETE
     - S38: PENDING ("Pure Clean S1 Engine + 240s Phase-2 timeout")
     - S40: STAGED ("S40 Multi-File Parallel Variants + __all__ export rule...")
   - In `reports/POST_OPS_REMEDIATION_AND_S38_REPORT.md:16`:
     Auto-smoke false confidence identified as primary regression cause ("`edit.py` executed an automatic 5–12s smoke test... on 80%+ of tasks, existing repository tests pass on unmodified code. The model saw `AUTO-VERIFY: PASSED`, inferred the task was solved, aborted further edits... and submitted a superficial or broken fix").

5. **S40 Bundle Structure & Preflight Tool Execution:**
   - `uv run python -m harness.audit_config candidates/S40/bundle`:
     Returned exit code 0 (`eval: max_time_minutes: 5.0, timeout_seconds: 240, max_tool_calls: 28, max_turns: 80`, budget warning starts at call 18).
   - `uv run python -m harness.loop_engineering --bundle candidates/S40/bundle`:
     Returned exit code 0 (`all_loops_verified: true, projected_panel: 20/21, localization_file_at_1_solvable: 21/21 (100%), footer_truncation_rate: 0%`).
   - `PYTHONDONTWRITEBYTECODE=1 uv run pytest -q`:
     Passed 493 tests in 5.36s (Report line 473 cites 493 passed).
   - `uv run python -m harness.local_sandbox --regrade-kernel results/kaggle_eval_S1/agent_eval`:
     Completed with exit code 0 (`kernel_resolved: 16, regraded_resolved: 16, agreement: 21, agreement_rate: 1.0`).

6. **Defects & Nuances Observed:**
   - **Defect 1 (Command Argument Error in Section 5.2, line 543):**
     The report specifies: `uv run python -m harness.verify candidates/S40`.
     Running this command yields: `verify.py: error: unrecognized arguments: candidates/S40`.
     Inspection of `harness/verify.py:540` shows `verify.py` accepts only `[--jobs JOBS] [--no-cache]`; it scans all candidates in `candidates/` automatically.
   - **Defect 2 (Conceptual Conflation in Proposal 5, line 433 & 451):**
     Proposal 5 describes a dual-submission portfolio (Anchor $T=0.2$ + Stochastic $T=1.0$) and claims a marginal gain of "+1.5 to +2.5 union tasks (+0.026 to +0.043 LB on $\max(\text{Sub}_1, \text{Sub}_2)$)", projecting the cumulative score to "0.29–0.31 (Union)".
     On Kaggle, selecting two submissions evaluates both on the private test set, but your leaderboard score is strictly $\max(\text{Score}_1, \text{Score}_2)$. The set union of tasks resolved across two submissions is NOT awarded on the leaderboard unless both passes occur inside a single submission.
   - **Nuance 3 (`prompts/system.md` line 56 vs `finalize.py`):**
     `candidates/S40/bundle/skills/swe/scripts/finalize.py:34,519` already implements automatic deletion of untracked scratch files via `SCRATCH = re.compile(...)`. Line 56 of `prompts/system.md` instructs the LLM to run `git status --short`, which unnecessarily risks burning a tool call.

---

## 2. Logic Chain

1. **Integrity Verification:**
   - Every numerical citation in the report (durations, call counts, failure reasons, confidence intervals, test counts, budget limits) was cross-checked against raw source files (`per_task.jsonl`, `runs.csv`, `POST_OPS_REMEDIATION_AND_S38_REPORT.md`, `guard.py`).
   - All citations are factual, verbatim reflections of actual codebase artifacts.
   - There are zero hardcoded test facades, zero fabricated outputs, zero shortcuts, and zero integrity violations.

2. **Completeness against R1 (Gap Decomposition & Budget Modeling):**
   - The report provides an exact mathematical deconstruction from S1 (9/58 public, ~19 total) to Top 10 (14/58 public, ~29 total; $+5$ public tasks) and #1 (17/58 public, ~35 total; $+8$ public tasks).
   - It provides an algebraic proof for unconditioned cluster survival under the 120-task limit: $\text{cap}_{\text{max}} \le 5.125\text{ min}$, proving `max_time_minutes: 5.0` executes in $11.25\text{ hours} \le 11.5\text{ hours}$.
   - It derives the exact statistical admissibility criterion for the proven 8.0m regime: mean latency $\le 292.5\text{ s}$ projecting $\le 11.0\text{ hours}$.
   - It quantifies the Wilson score confidence intervals and proves why a true Top-10 agent has a $44.95\%$ chance of scoring $<14$ on a single draw, demonstrating why underlying capability must reach $p \ge 0.335$ for a $95\%$ placement guarantee.
   - R1 is completely and rigorously satisfied.

3. **Completeness against R2 (Empirical Failure Forensics & Trace Analysis):**
   - The report conducts a thorough autopsy of the S15–S33 regressions versus baseline S1, correctly citing the auto-smoke false confidence trap, subprocess pytest latency, ADK 14,336-token context compaction, acronym stripping in `_SPLIT`, and Phase-2 grading timeouts.
   - It audits all 5 failed solvable tasks from S1's 21-task solvable panel (`fastapi_14873`, `rich_3506`, `rich_3521`, `rich_3676`, `rich_4077`) citing exact timestamps and failure mechanisms.
   - It evaluates the four staged S40 mechanisms, verifying multi-file parallel variants, `__all__` re-exports, untracked git cleanup, and the 240s Phase-2 timeout.
   - R2 is completely satisfied with high empirical depth.

4. **Completeness against R3 & R4 (Architectural Proposals & Execution Roadmap):**
   - The report delivers 5 ranked architectural proposals, identifying exact mechanisms, root causes solved, marginal task gains, wall-clock impacts, and validation protocols.
   - Top-10 entry ($\ge 0.24$) is achieved by Proposals 1 and 2 (Phase-2 Verification Unlock + Multi-File Coupling Engine) without exceeding the safe 5.0-minute cap.
   - Challenging Rank #1 ($0.293$) is logically assigned to Proposal 4 (8-minute escalation with 4xL4 panel calibration) and Proposal 5 (stochastic hedging / prize track targeting).
   - The 3-phase roadmap is structured logically (Days 1-2 for Phase 1 S40 consolidation, Days 3-5 for Multi-File coupling and AST guards, Days 6-10 for 8m calibration and portfolio assembly).
   - R3 and R4 are fully satisfied.

5. **Guardrail Compliance:**
   - Proposes zero edits to tests or prohibited configuration files (`conftest.py`, `pytest.ini`, etc.).
   - Bundle size is 142 KB raw (< 3 GiB limit).
   - Proposes zero unverified third-party libraries or heavy frameworks.
   - Strictly respects the single pending submission rule and spent zero remote GPU quota.

6. **Impact of Observed Deficiencies:**
   - Defect 1 (`harness.verify candidates/S40` syntax) is a minor typographical issue in a documentation command block easily corrected to `uv run python -m harness.verify`.
   - Defect 2 (Proposal 5 union vs max scoring) does not invalidate the Top-10 or Rank #1 roadmap, because Proposal 2 alone reaches Top 10 (0.24–0.26) and Proposal 4 alone reaches Rank #1 (0.28–0.30) on a single submission without needing union math.
   - Neither defect compromises the core strategic architecture or mathematical viability of the strategy.

---

## 3. Caveats

1. **Remote GPU Evaluation Parity:**
   - Local grading sandbox reproduces patch evaluation with 100% agreement on the 21 solvable tasks. However, actual Gemma-4-31B inference latency and output token distributions on 4xL4 GPUs can only be measured on the Kaggle evaluation cluster when GPU quota resets.
2. **Hidden Test Set Domain Drift:**
   - The 58 private tasks and 58 public tasks are independent splits. While S40 mechanisms address structural failure patterns (multi-file coupling, export registration, timeout headroom) that generalize across repositories, private task variance ($\sigma \approx 2.17\text{ tasks}$) remains an inherent property of single-draw evaluations.

---

## 4. Conclusion

The deliverable `reports/top10_leaderboard_strategy.md` is an exceptional, technically rigorous, empirically grounded, and mathematically complete strategy document. It directly satisfies Requirements R1, R2, R3, R4, adheres to all competition guardrails in `AGENTS.md`, and provides an actionable blueprint to advance from S1 (0.155) to Top-10 ($\ge 0.24$) and challenge #1 ($0.293$).

**Verdict: `APPROVE`**

### Recommended Polish Items for Implementation Phase:
1. In Section 5.2, update command 2 to: `uv run python -m harness.verify` (removing the positional `candidates/S40` argument).
2. In Section 3.2 (Proposal 5), clarify that Kaggle evaluates the private score as $\max(\text{Score}_1, \text{Score}_2)$ rather than the set union of resolved tasks, noting that the primary value of the dual portfolio is variance reduction and dual-track prize pursuit (Main Track vs Small-Model Track).
3. In `candidates/S40/bundle/prompts/system.md`, adjust line 56 to rely on `finalize.py`'s automated scratch cleanup rather than prompting the LLM to run `git status --short`.

---

## 5. Verification Method

To independently verify the claims and findings in this review:

1. **Verify S1 Per-Task Metrics & Durations:**
   ```bash
   uv run python -c "
   import json
   lines = [json.loads(line) for line in open('results/kaggle_eval_S1/agent_eval/per_task.jsonl')]
   solved = [x['agent']['duration_s'] for x in lines if x['agent']['resolved']]
   unsolved = [x['agent']['duration_s'] for x in lines if not x['agent']['resolved']]
   print(f'Solved: {len(solved)}, Mean: {sum(solved)/len(solved):.2f}s')
   print(f'Unsolved: {len(unsolved)}, Mean: {sum(unsolved)/len(unsolved):.2f}s')
   "
   ```
   *Expected:* Solved = 16, Mean = 177.11s; Unsolved = 5, Mean = 281.08s.

2. **Verify S40 Bundle Configuration & Closed-Loop Audits:**
   ```bash
   uv run python -m harness.audit_config candidates/S40/bundle
   uv run python -m harness.loop_engineering --bundle candidates/S40/bundle
   ```
   *Expected:* 0 warnings, `all_loops_verified: true`, `projected_panel: 20/21`.

3. **Verify Candidate Compilation & Global Test Suite:**
   ```bash
   uv run python -m harness.verify
   PYTHONDONTWRITEBYTECODE=1 uv run pytest -q
   ```
   *Expected:* `S40 OK 745bb3557c10 ... 11.25 h`, 493 tests passed.

4. **Verify Offline Kernel Regrading Parity:**
   ```bash
   uv run python -m harness.local_sandbox --regrade-kernel results/kaggle_eval_S1/agent_eval
   ```
   *Expected:* `kernel_resolved: 16, regraded_resolved: 16, agreement: 21 (1.0)`.
