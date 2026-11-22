# Pending Tasks & Operational Queue

**Competition:** `gemma-4-developer-agent` (Featured, $75,000, deadline 2026-12-02)  
**Last Updated:** 2026-11-22 13:35:00 +08:00  
**Repository Branch:** `main`  

---

## 1. Live In-Flight Submission (Active Queue)

- [ ] **Task 1: Monitor Active Submission S48 (`Ref 58674349`)**
  - **Tag:** `S48` (Track A Anchor Champion)
  - **SHA-256:** `f15e996620de9e28e7bbbf16641774423618c8e92b0ec8a53d27fb63a4d750a3`
  - **Dispatched:** `2026-11-21 14:55:50 UTC` (~14.5 hours in-flight, near scoring completion)
  - **Configuration:** `T=0.2, top_p=0.95, thinking_budget=2048, 5.0m / 24 calls / 72 turns / 240s`, 3,924 B universal-protocol TDD prompt, 3,600-char compaction-safe `localize.py`, expanded TDD scratch purge in `finalize.py`.
  - **Target:** Public LB $\ge 0.22$ (Top 100 break)
  - **Command to Check & Sync:**
    ```bash
    uv run python -c "from harness.submit import kaggle; print(kaggle('competitions', 'submissions', 'gemma-4-developer-agent'))"
    uv run python -m harness.sync
    ```

---

## 2. Immediate Next Dispatch (Once S48 Completes — Queue Lock Cleared)

- [x] **Task 2.1: 4xL4 Empirical Panel Evaluation for Track B Explorer (`S49`) — COMPLETED**
  - **Kernel:** `vijaikm/g4-agent-eval` (v5 on 4x Nvidia L4 GPUs)
  - **Empirical Score:** **18 / 21 resolved (85.71%)** on the official solvable panel (+2 tasks over S1 reference).
  - **Local Sandbox Regrade:** **18 / 21 resolved (100.0% agreement)** via `harness.local_sandbox --regrade-kernel`.
  - **Runtime Projection:** Mean agent time $217.2\text{ s}$, total projected wall-clock **$8.49\text{ h} \le 11.0\text{ h}$ limit**.
  - **Gate Status:** ✨ **Budget Gate Officially Cleared & Dry Run Verified**.

- [ ] **Task 2.2: Live Kaggle Dispatch of Track B Explorer (`S49`)**
  - **Tag:** `S49` (Track B Orthogonal Stochastic Explorer)
  - **SHA-256:** `82b82a42bd6b64275114cbe11a2a93202eefdf6a3f35d286a86dc60c857960c9`
  - **Spec:** `T=0.6, top_p=0.95, thinking_budget=2048, 6.0m / 26 calls / 78 turns / 240s`.
  - **Portfolio Union Math:** $\max(S_{48}, S_{49})$ at correlation $r=0.74$ yields projected **$17.83\text{ tasks} / 0.3074\text{ LB}$** (exceeds current Rank #1 LB 0.28).
  - **Submission Command (Run immediately upon S48 completion):**
    ```bash
    uv run python -m harness.submit --tag S49 --hypothesis "Track B Explorer: T=0.6 stochastic generalizer + 6.0m budget; 4xL4 panel 18/21 (85.7%), 8.49h projected"
    ```

---

## 3. Stage 3 Global Optima: 31B LoRA Post-Training (`S50`)

- [ ] **Task 3.1: Launch 31B LoRA SFT Trainer (`kernels/lora_train/`)**
  - **Target:** Gemma-4-31B QAT W4A16 adapter fine-tuning on high-quality solved trajectories.
  - **Training Pipeline Fixes Verified:**
    - Explicit `{{{call_body}}}` jinja interpolation
    - Loss masking on assistant turns only (`-100` label masking on environment/observation turns)
    - Rejection sampling on gold-verified solver traces only (`resolved is not False`)
  - **GPU Quota:** **29.84 hours available** on Kaggle 4x Nvidia L4 GPUs.
  - **Build Command:**
    ```bash
    uv run python kernels/lora_train/build.py --push
    ```
