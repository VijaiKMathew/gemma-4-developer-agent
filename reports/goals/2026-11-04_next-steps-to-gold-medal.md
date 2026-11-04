# Next Steps to Secure the Gold Medal — Gemma 4 Developer Agent

**Generated:** 2026-11-04  
**Competition:** `gemma-4-developer-agent` (Featured, $75,000 prize pool, final submission deadline 2026-12-02, entry/merge deadline 2026-11-25)  
**Current Competitive Standing:**
- **Top-10 Cutoff (Gold Medal threshold):** ~`0.24` (14/58 public tasks).
- **Leaderboard #1:** `0.29` (flat since Oct 29; frontier dominated by stochastic variance farming).
- **Internal Baseline:** `S1` scored **16/21 (76.2%)** on the 21-task solvable dev panel (Run 1, verified via local sandbox regrade with 100% agreement).
- **Candidate Pipeline:** `S11` (Champion Main 31B), `S12` (Decorrelated 31B, $T=1.0$), and `E11` (Small-Model E4B) are built, verified, and frozen.

---

## 1. Executive Summary & Winning Thesis

To capture a Gold Medal (Top 10), we do not need to beat the high-variance stochastic lottery of 0.29 with fragile prompts. The scoring distribution has run-to-run standard deviations of $\sim 1.5 - 2.2$ tasks. 

Our path to Gold relies on **four structural pillars**:
1. **Zero-Starvation Harness Mechanics (ARGON/FABLE):** Eliminate the 3 catastrophic timeouts and duplicate-edit failures identified in S1 via our dual-anchor AST body localization, 6-tier fuzzy editing, AST pre-commit validation, and emergency flush telemetry ($T-90\text{s}$).
2. **Deterministic Time-Budget Adherence:** Strictly bound worst-case execution time ($120 \times (\text{cap} + 0.5\text{ min}) + 15\text{ min} \le 11.5\text{ h}$) so the agent never crashes or times out in the sequential 12-hour scorer queue.
3. **Decorrelated Dual-Final Portfolio:**
   - **Final A (Primary):** `S11` (Deterministic 31B Champion, low temperature, ARGON/FABLE telemetry).
   - **Final B (Hedge / Bonus):** Either `S12` (High-entropy decorrelated 31B, $T=1.0, \text{top\_k}=64$) OR `E11` (Small-Model E4B with targeted editing LoRA for the small-model prize track).
4. **Data-Disciplined Local Regrading:** Validate candidate outputs off-quota using the offline sandbox regrader (`harness.local_sandbox --regrade-kernel`) before burning valuable Kaggle submissions.

---

## 2. Immediate & Tactical Next Steps

```mermaid
flowchart TD
    A["GPU Quota Reset (Weekly)"] --> B["Run 4xL4 Eval on S11 & S12 (P1-4 / P2-4)"]
    B --> C["Regrade via harness.local_sandbox"]
    C --> D{"Passes Promotion Gate? (Dev Delta >= +1 task, 95% CI > 0)"}
    D -- Yes --> E["Submit S11 to Leaderboard (One Pending Slot)"]
    D -- No --> F["Investigate Failures via harness/fable_audit.py"]
    E --> G["Decide Final B by Nov 12: S12 (Decorrelated 31B) vs E11 (E4B LoRA)"]
    G --> H["Freeze Submissions by Nov 20 & Reserve Slot for Scorer Glitches"]
    H --> I["Gold Medal Selection at Nov 25 Merge Deadline"]
```

### Phase 0: Baseline Confirmation & Quota Unblock (Days 0–3)
- [ ] **Sync S1 Leaderboard Score:** Ref `57951601` is pending in the queue (14–61 h queue latency). As soon as the run resolves, log the score in `runs.csv`. If it encounters a Kaggle scorer silent failure (0/blank score), issue an immediate byte-identical resubmit.
- [ ] **Execute Runs 2 & 3 for S1 Baseline:** Once the weekly 4xL4 GPU quota resets on Kaggle, finish the 3-run evaluation panel on S1 across the 16-task dev set to establish the statistical confidence interval baseline.

### Phase 1 & 2: Evaluate Frozen Candidates S11 & S12 (Days 3–10)
- [ ] **Launch 4xL4 Eval Kernel for Candidate S11:**
  ```bash
  uv run python -m harness.eval_candidate --tag S11 --panel solvable --n 21 --push
  ```
- [ ] **Offline Regrade & Telemetry Audit:**
  Download `results/kaggle_eval_S11` and run:
  ```bash
  uv run python -m harness.local_sandbox --regrade-kernel results/kaggle_eval_S11
  uv run python -m harness.fable_audit --results results/kaggle_eval_S11
  ```
- [ ] **Evaluate Promotion Gate (`evaluate_promotion_gate`):**
  Confirm that $S11$ fixes the 3 S1 timeouts via emergency patch submission and reduces duplicate-edit rejections to 0. Require $\Delta \ge +1.0$ task on dev set with $p < 0.05$.
- [ ] **Submit Champion S11 to Kaggle:**
  Upon passing the promotion gate, submit `candidates/S11/bundle.tar.gz` to Kaggle, consuming our daily active submission slot.

### Phase 3: Final B Decision & Small-Model Bonus Track (Days 10–17 / by Nov 12)
- [ ] **Train Targeted Editing LoRA for E4B (`P3-1`):**
  - E4B currently fails on wrong-file localization (13/31 wrong file).
  - Train minimal rank-8/16 LoRA on `data/distill/*_clean.jsonl` filtered through `harness/distill_filter.py` (cutting at first out-of-workspace read and omitting empty-patch tasks).
  - Validate adapter configuration using `harness.lora_prep::validate_adapter_config`.
- [ ] **Final B Selection Matrix (by Nov 12):**
  - **Option 1 (Small Model Track):** If E4B achieves $\ge 5/21$ on the solvable panel, lock `E11` as Final B to target the small-model prize category (leader currently at only $0.06$).
  - **Option 2 (Gold Medal Hedge):** If E4B remains unreliable, select `S12` ($T=1.0, \text{top\_k}=64$) as Final B to maximize decorrelation against `S11` in the private test set evaluation.

### Phase 4: Endgame Protocol (Nov 20 – Dec 02)
- [ ] **Nov 20 Feature Freeze:** Stop all new code modifications. No new harnesses, prompts, or tool changes.
- [ ] **Variance & Scorer Integrity Check:** Use remaining daily submission slots solely to confirm variance on the two chosen finalists.
- [ ] **Kaggle Entry Close (Nov 25):** Mark the two final submissions in the Kaggle UI. Keep one submission slot free for emergency resubmission in case of platform no-score errors.

---

## 3. Core Operational Directives (Non-Negotiables)

1. **One Pending Submission at a Time:** Never burn submission slots while an existing submission is running in the Kaggle queue.
2. **Never Bypass the Budget Gate:** All submitted bundles must satisfy `worst_case_hours <= 11.5 h` ($28\text{ calls} \times 240\text{ s} \approx 7.7\text{ h}$ average).
3. **Preserve Evaluation Integrity:** Always evaluate candidates on the 16-task dev split; keep the 5-task holdout strictly for final pre-submission checks to prevent split leakage.
4. **Disproven Directions to Avoid:** Multi-agent consensus voting, generic full-trajectory SFT, disabling chain-of-thought thinking, and full-repo pytest runs are banned based on negative ablation history.
