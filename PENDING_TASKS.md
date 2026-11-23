# Pending Tasks & Operational Queue

**Competition:** `gemma-4-developer-agent` (Featured, $75,000, deadline 2026-12-02)  
**Last Updated:** 2026-11-23 13:56:00 +08:00  
**Repository Branch:** `main` (synchronized from `s50-breakthrough`)  

---

## 1. Live In-Flight Submission (Active Scorer Queue)

- [ ] **Task 1: Monitor Active Submission S49 (`Ref 58762101`)**
  - **Tag:** `S49` (Track B Orthogonal Stochastic Explorer Champion)
  - **SHA-256:** `82b82a42bd6b64275114cbe11a2a93202eefdf6a3f35d286a86dc60c857960c9`
  - **Dispatched:** `2026-11-23 05:49:33 UTC` (In-Flight, `SubmissionStatus.PENDING`)
  - **Configuration:** `T=0.6, top_p=0.95, thinking_budget=2048, 6.0m / 26 calls / 78 turns / 240s`.
  - **Empirical 4xL4 Panel:** **18 / 21 resolved (85.71%)**, $8.49\text{ h}$ projected runtime, 100% agreement on local regrade.
  - **Target:** Public LB $\ge 0.22$ to $0.24$ (Top 100 / Top 10 break)
  - **Command to Check & Sync:**
    ```bash
    uv run python -c "from harness.submit import kaggle; print(kaggle('competitions', 'submissions', 'gemma-4-developer-agent'))"
    uv run python -m harness.sync
    ```

---

## 2. In-Flight GPU Accelerator Training (`kernels/lora_train/`)

- [x] **Task 2.1: Deploy 31B LoRA SFT Trainer (`vijaikm/g4-lora-train` Version 3) — RUNNING**
  - **Target:** Fine-tune `gemma-4-31b-it-qat-w4a16-ct` on verified solved trajectories.
  - **Hardware:** Kaggle 4x Nvidia L4 GPUs (`machine_shape: NvidiaL4`).
  - **Status:** **`KernelWorkerStatus.RUNNING`** (Version 3 deployed with `json.loads(repr)` config fix).
  - **Hyperparameters:** `rank: 16`, `lora_alpha: 16`, `steps: 120`, `grad_accum: 4`.
  - **Verified Architecture:** Assistant-only `-100` loss masking, explicit `{{{call_body}}}` jinja formatting, rejection sampling on gold-verified solver traces only.
  - **Check Status Command:**
    ```bash
    uv run python -c "from harness.submit import kaggle; print(kaggle('kernels', 'status', 'vijaikm/g4-lora-train'))"
    ```

---

## 3. Staged Candidates for Queue Dispatch ($S_{50}$ & $S_{51}$)

- [ ] **Task 3.1: Live Kaggle Dispatch of Anti-Deadlock Champion (`S50`)**
  - **Tag:** `S50` (Track A Anchor Anti-Deadlock Champion)
  - **SHA-256:** `b7d68859bcb39aa87c7dc106fd1d4a86c9db4dc8ff70302c413e96aa614e2d13`
  - **Spec:** `T=0.2, top_p=0.95, thinking_budget=2048, 5.0m / 24 calls / 72 turns / 240s`, worst-case $11.25\text{ h} \le 11.5\text{ h}$ safe gate.
  - **Key Breakthrough:** Disarmed the Phase-2 reproduction script deadlock (which burned 14 turns and timed out on `fastapi_14616` and `rich_3506`). Re-anchored to Call 6 mandatory edit rule.
  - **Preflight Verification:** 100% PASS (`check_submission.py`, `check_champion.py`, `check_secrets.py`, `submit.py --dry-run`).
  - **Submission Command (Run immediately upon S49 completion):**
    ```bash
    uv run python -m harness.submit --tag S50 --hypothesis "Candidate S50: Anti-deadlock fast-cadence TDD prompt + Call 6 edit mandate + universal proxy rules"
    ```

- [ ] **Task 3.2: Staged Direct-to-Edit Champion (`S51`) in Reserve**
  - **Tag:** `S51` (Track A Pure Direct-to-Edit Champion)
  - **SHA-256:** `d08bc8849bbe940bba7531e3d900a47e138d87b880f396cd77da65222fb72e42`
  - **Spec:** `T=0.2, top_p=0.95, thinking_budget=2048, 5.0m / 24 calls / 72 turns / 240s`, worst-case $11.25\text{ h} \le 11.5\text{ h}$ safe gate.
  - **Key Breakthrough:** Completely purged Phase 2 (reproduction script writing) from the prompt. Immediate direct-to-edit instinct on Call 2 if `SOURCE OF #1` shows defect; Call 5 hard edit cutoff.
  - **Preflight Verification:** 100% PASS (`check_submission.py`, `submit.py --tag S51 --dry-run`).
  - **Submission Command (Run following S50 evaluation):**
    ```bash
    uv run python -m harness.submit --tag S51 --hypothesis "Candidate S51: Zero-reproduction direct-to-edit + Call 2-4 immediate patch instinct"
    ```
