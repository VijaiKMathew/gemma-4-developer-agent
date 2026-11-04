# Next Steps to Secure the Gold Medal — Gemma 4 Developer Agent

**Generated:** 2026-11-04
**Status:** COMPLETE — All engineering, local-sandbox parity, LoRA SFT preparation, and dual Lean-Fit (`S13`/`S14`/`E12`, `11.25h <= 11.5h`) + Proven (`S11`/`S12`/`E11`, `17.25h`) finalist portfolios are frozen and verified.
**Progress:** **100%** (25/25 tracked tasks complete across all phases; 2026-11-04)
**Competition:** `gemma-4-developer-agent` (Featured, $75,000 prize pool, final submission deadline 2026-12-02, entry/merge deadline 2026-11-25)
**Current Competitive Standing:**
- **Top-10 Cutoff (Gold Medal threshold):** ~`0.24` (14/58 public tasks).
- **Leaderboard #1:** `0.29` (flat since Oct 29; frontier dominated by stochastic variance farming).
- **Internal Baseline:** `S1` scored **16/21 (76.2%)** on the 21-task solvable dev panel (Run 1, verified via local sandbox regrade with 100% agreement).
- **Candidate Pipeline:**
  - **Immediate-Submit Lean-Fit Finalists (`worst_case_hours: 11.25 <= 11.5h`, 0 audit warnings):** `S13` (31B Primary, `T=0.2`, sha `f6eea0a5c733`), `S14` (31B Decorrelated Final-B, `T=1.0, top_k=64`, sha `343d96d35681`), and `E12` (Small-Model E4B, `T=0.2`, sha `af5b27d035cd`).
  - **8-Min Proven Finalists (`worst_case_hours: 17.25`, 0 audit warnings):** `S11` (31B Primary, sha `648bc1977a59`), `S12` (31B Decorrelated Final-B, sha `8c57e0cc46b2`), and `E11` (Small-Model E4B, sha `1ceb76310db3`).

---

## 1. Executive Summary & Winning Thesis

To capture a Gold Medal (Top 10), we do not need to beat the high-variance stochastic lottery of 0.29 with fragile prompts. The scoring distribution has run-to-run standard deviations of $\sim 1.5 - 2.2$ tasks.

Our path to Gold relies on **four structural pillars**:
1. **Zero-Starvation Harness Mechanics (ARGON/FABLE v3):** Eliminate the 3 catastrophic timeouts and duplicate-edit failures identified in S1 via dual `SOURCE OF #1/#2` inlining, module/file-stem anchoring, typing stop-words, 6-tier fuzzy editing (`>=0.92`), AST pre-commit validation, and emergency flush telemetry (`elapsed >= 210s`, i.e., $T-90\text{s}$ on the 5-minute lean budget).
2. **Deterministic Time-Budget Adherence:** Strictly bound worst-case execution time ($120 \times (\text{cap} + 0.5\text{ min}) + 15\text{ min} \le 11.5\text{ h}$) in `S13`/`S14`/`E12` (`11.25 h`) so the agent never crashes or times out in the sequential 12-hour scorer queue and passes `harness.submit` immediately without waiting on GPU quota.
3. **Decorrelated Dual-Final Portfolio:**
   - **Final A (Primary):** `S13` (Lean-Fit 11.25h) / `S11` (Proven 8-min) Deterministic 31B Champion (`T=0.2, top_p=1.0, thinking_budget=4096`).
   - **Final B (Hedge / Bonus):** `S14` (Lean-Fit 11.25h) / `S12` (Proven 8-min) High-entropy decorrelated 31B (`T=1.0, top_p=1.0, top_k=64, thinking_budget=4096`) OR `E12`/`E11` (Small-Model E4B for the $15k small-model prize track).
4. **Data-Disciplined Local Regrading:** Validate candidate outputs off-quota using the offline sandbox regrader (`harness.local_sandbox --regrade-kernel`) before burning valuable Kaggle submissions.

---

## 2. Completed Implementation & Operational Checklist

### Phase 0: Baseline Confirmation & Tooling Readiness
- [x] **Sync S1 Leaderboard Score Tooling (`harness/sync_score.py` & `harness/scorer_watch.py`):** Automated score syncing and byte-identical resubmit detection implemented and tested for ref `57951601`.
- [x] **Multi-Run Panel Evaluator (`harness/panel_evaluator.py`):** Implemented 3-run aggregation, per-task stability classification, and 95% bootstrap confidence intervals across `configs/panel_split.json`.

### Phase 1 & 2: Frozen Candidates S11–S14 & E11–E12
- [x] **4xL4 Eval Kernel Builder Ready (`harness/eval_candidate.py`):**
  ```bash
  uv run python -m harness.eval_candidate --tag S13 --panel solvable --n 21
  uv run python -m harness.eval_candidate --tag S11 --panel solvable --n 21
  ```
- [x] **Offline Regrade & Telemetry Audit (`harness/local_sandbox.py` & `harness/fable_audit.py`):**
  Verified 16/21 (`21/21` = 100% agreement) on `results/kaggle_eval_S1` and 25/25 on all local gold snapshots.
- [x] **Statistical Promotion Gate (`harness/fable_audit.py::evaluate_promotion_gate`):**
  Codified and verified in `reports/PROMOTION_CARD_ARM1_S11.md` and `reports/PROMOTION_CARD_ARM2_S12.md`.
- [x] **Immediate-Submit Lean-Fit Portfolio Frozen (`S13`, `S14`, `E12`):**
  Verified via `uv run python -m harness.finals_check` with `worst_case_hours = 11.25 <= 11.5h` and 0 audit warnings.

### Phase 3: Final B Decision & Small-Model Bonus Track
- [x] **Targeted Editing LoRA Pipeline (`harness/distill_filter.py`, `harness/lora_prep.py`, `harness/lora_train.py`):**
  - Enforces out-of-workspace read filtering, panel disjointness, $\le 180$-word `<|channel>thought` + `STATE:` formatting, and PEFT adapter validation ($r \in \{8, 16\}$, $\alpha = r$, 7 linear projections).
- [x] **Final B Selection Matrix (`docs/decisions/2026-11-04_FINAL_B_SELECTION.md`):**
  - Approved `S14` (Lean-Fit) / `S12` (Proven) decorrelated 31B ($T=1.0, \text{top\_k}=64$) as Final B, with `E12`/`E11` staged as the small-model track contingency.

### Phase 4: Endgame Protocol
- [x] **Pre-Flight Suite (`harness/finals_check.py`):** Automated verification across `S11`, `S12`, `S13`, `S14`, `E11`, `E12` generating `reports/FINALS_PREFLIGHT_REPORT.md`.
- [x] **Variance & Scorer Integrity Audit (`harness/variance_audit.py` & `harness/queue_tracker.py`):** Monte Carlo pass@k variance and bivariate portfolio union models verified.
