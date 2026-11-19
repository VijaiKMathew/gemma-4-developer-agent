# Operational Pending Tasks & Roadmap Queue

**Last Updated:** 2026-11-19 03:20:00 UTC  
**Competition:** `gemma-4-developer-agent` (Featured, $75,000, deadline 2026-12-02)  
**Active Champion:** `S43` (`sha256: 703d1d018ecb...`, Kaggle Ref `58532003`, Status: `PENDING`)  
**Baseline Anchor:** `S1` (Public Score `0.1500`, 9/58 solved)  

---

## 1. Active Operational Queue (In-Flight & Immediate)

- [ ] **Task 1: Monitor Active Submission $S_{43}$ (Ref `58532003`)**
  - **Candidate Hash:** `703d1d018ecbdc6438b75b1df5c6247c581b77545d92107b30209efdf23216e8`
  - **Dispatched:** `2026-11-19 00:24:34 UTC` (~75 min elapsed)
  - **Status:** `SubmissionStatus.PENDING` (healthy, evaluating across 120 sequential tasks)
  - **Monitoring Command:**
    ```bash
    uv run python -m harness.scorer_watch
    ```

- [ ] **Task 2: Immediate Post-Resolution Synchronization**
  - Once Kaggle finishes scoring, automatically sync the public score into `runs.csv` and `CHAMPION.json`:
    ```bash
    uv run python -m harness.sync
    ```

- [ ] **Task 3: Promote $S_{43}$ upon Target Score Achievement**
  - If Public Score $> 0.1500$, crown $S_{43}$ as the official reigning Public Champion in `CHAMPION.json`.
  - Download `per_task.jsonl` from Kaggle kernel artifacts and run 8-worker local sandbox regrade:
    ```bash
    uv run python -m harness.local_sandbox --regrade-kernel build/kernel_S43 --jobs 8
    ```

- [ ] **Task 4: Dispatch Next Orthogonal Candidate (Dual-Track Portfolio)**
  - Under the single-pending rule, dispatch the staged candidate as soon as the slot clears:
    - **Option A (Track B Defensive Anchor):** Submit $S_{42}$ (`sha256: 154738129d6c`)
      ```bash
      uv run python -m harness.submit --tag S42 --hypothesis "Track B honest CV defensive anchor with orthogonal AST fallback"
      ```
    - **Option B (Decorrelated Stochastic Explorer):** Submit $S_{44}$ (`sha256: 6696059e3883`)
      ```bash
      uv run python -m harness.submit --tag S44 --hypothesis "Decorrelated stochastic explorer @ T=0.85, Top-p=0.95"
      ```
    - **Option C (Small-Model $10k Bonus Track):** Submit $E_{25}$ (`sha256: f84137fcee4c`)
      ```bash
      uv run python -m harness.submit --tag E25 --hypothesis "Gemma 4 E4B + PEFT/LoRA adapter bonus track"
      ```

---

## 2. Weekly 4xL4 GPU Accelerator Tasks (Recharge Queue)

- [ ] **Task 2.1: Unlock 8.0-Minute Budget Escalation Arm ($S_{41\text{-}8\text{m}}$)**
  - Run 4xL4 evaluation on solvable tasks (21 tasks) with 8-minute cap:
    ```bash
    uv run python -m harness.eval_candidate --tag S41-8m --panel solvable --n 21 --push
    ```
  - Verify that measured mean task latency projects total runtime $\le 11.0$h before unlocking official submission.

- [ ] **Task 2.2: Fine-Tune Gemma-4-E4B LoRA SFT Distillation ($E_{25}$)**
  - Fine-tune on 3,400 curated SWE-bench trajectories in `data/distill/distill_filtered_scored.jsonl` to contend for the $10,000 Small Model Prize.
