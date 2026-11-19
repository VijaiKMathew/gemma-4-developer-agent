# Pending Tasks & Operational Queue

**Competition:** `gemma-4-developer-agent` (Featured, $75,000, deadline 2026-12-02)  
**Last Updated:** 2026-11-19 01:26:00 UTC  
**Repository Branch:** `main` (commit `385d7ed`)

---

## 1. Live In-Flight Submissions (Active Queue)

- [ ] **Task 1: Monitor Active Submission S43**
  - **Ref:** `58532003` (`sha256: 703d1d018ecbdc6438b75b1df5c6247c581b77545d92107b30209efdf23216e8`)
  - **Dispatched:** `2026-11-19 00:24:34 UTC`
  - **Current Status:** `SubmissionStatus.PENDING` (healthy, evaluating across 120 sequential tasks)
  - **Expected Completion:** ~06:00–10:00 UTC (dependent on test suite runtimes)
  - **Command to Check:**
    ```bash
    uv run python -m harness.scorer_watch
    uv run python -m harness.leaderboard_watch
    ```

---

## 2. Immediate Post-Resolution Tasks (Triggered when S43 Completes)

- [ ] **Task 2.1: Sync Live Score into Ledger & Champion**
  - Fetch public score from Kaggle API.
  - Automatically append result into `runs.csv` and update `CHAMPION.json`.
  - **Command:**
    ```bash
    uv run python -m harness.sync
    ```

- [ ] **Task 2.2: Evaluate Promotion Gate**
  - If score $> 0.15$: confirm $S_{43}$ as new Public Champion.
  - Update `CHAMPION.json` public score and previous champion references.

- [ ] **Task 2.3: Dispatch Next Orthogonal Candidate (Dual-Track Portfolio)**
  - Select candidate based on dual-track diversification strategy:
    - **Option A (Track B Defensive Anchor):** Submit $S_{42}$ (`sha256: 154738129d6c`)
      ```bash
      uv run python -m harness.submit --tag S42 --hypothesis "Track B honest CV defensive anchor with orthogonal AST fallback"
      ```
    - **Option B (Decorrelated Stochastic Explorer):** Submit $S_{44}$ (`sha256: 6696059e3883`)
      ```bash
      uv run python -m harness.submit --tag S44 --hypothesis "Decorrelated stochastic explorer @ T=0.85, Top-p=0.95"
      ```
    - **Option C (Small-Model $10k Bonus):** Submit $E_{25}$ (`sha256: f84137fcee4c`)
      ```bash
      uv run python -m harness.submit --tag E25 --hypothesis "Gemma 4 E4B + PEFT/LoRA adapter bonus track"
      ```

---

## 3. Offline Verification & Diagnostics Tasks

- [ ] **Task 3.1: Download & Regrade Kernel Traces for S43**
  - Once S43 notebook finishes, download `per_task.jsonl` from Kaggle kernel artifacts.
  - Run local sandbox regrade with 8 parallel jobs:
    ```bash
    uv run python -m harness.local_sandbox --regrade-kernel build/kernel_S43 --jobs 8
    ```

- [ ] **Task 3.2: Run Post-Resolution TreeSHAP Attribution**
  - Feed empirical S43 task resolution vectors into `tools/phase2_forensic_error_attribution.py` to compare predicted vs actual failure modes.
  - Check for any lingering 240s Phase-2 timeout or multi-file coupling failures.

---

## 4. Compute & 4xL4 Kernel Evaluation Tasks (Weekly GPU Reset Queue)

- [ ] **Task 4.1: Unlock 8.0-Minute Budget Escalation Arm ($S_{41\text{-}8\text{m}}$)**
  - Run 4xL4 panel on solvable tasks (21 tasks) with 8-minute cap:
    ```bash
    uv run python -m harness.eval_candidate --tag S41-8m --panel solvable --n 21 --push
    ```
  - Upon measuring projected hours $\le 11.0$h, unlock $S_{41\text{-}8\text{m}}$ for immediate submission.

- [ ] **Task 4.2: Small-Model LoRA Trajectory SFT Run ($E_{20}$ / $E_{25}$)**
  - Fine-tune Gemma-4-E4B on 3,400 curated SWE-bench trajectories in `data/distill/distill_filtered_scored.jsonl`.
  - Re-package adapter into `candidates/E25/bundle/adapters/swe_lora/adapter_model.safetensors`.
