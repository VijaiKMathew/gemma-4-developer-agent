# Pending GPU / TPU Execution Queue

**Competition:** `gemma-4-developer-agent` (Featured, $75,000, deadline 2026-12-02)  
**Document Purpose:** Staging and tracking heavy compute tasks that require Kaggle GPU/TPU accelerator quotas. Per user directive, these tasks are strictly deferred while GPU quota is recharging, preserving all local compute on MacBook CPU.

---

## 1. Hardware Budget & Policy

- **Current Host:** Apple Silicon Mac (M-series).
  - *Observed throughput:* Gemma-4-12B/4bit via MLX runs at ~8.6 tok/s; a single 8,192-token thinking turn takes ~954s (> 15 minutes), exceeding the per-task timeout.
  - *Directive:* Run **zero GPU/TPU jobs locally**. Local development is reserved for static AST analysis, bundle packaging, syntax auditing, harness verification, and cohort mining.
- **Remote Kaggle Quota:** 30 hours / week 4xL4 GPU quota.
  - Reset occurs weekly. When credits refresh, run the staged priority queue below.

---

## 2. Priority 1: High-Discrimination 4xL4 Eval Kernels

### Task 1.1: S32 Full 40-Task `promotion_public` Benchmark
- **Candidate:** `candidates/S32/bundle` (SHA-256: `d420bcd082ee...`)
- **Key Levers:** `timeout_seconds: 240`, `max_tool_calls: 28`, `max_turns: 80`, adaptive BM25 lexical fusion, 100% dual-source inlining (`SOURCE OF #1` + `SOURCE OF #2`).
- **Command to Execute:**
  ```bash
  uv run python -m harness.eval_candidate --tag S32 --panel promotion_public --push
  ```
- **Estimated Runtime:** ~6.5 hours on 4xL4.
- **Success Criteria:** Pass $\ge 22 / 40$ tasks ($\ge 55.0\%$), establishing a 150% score improvement over the S1 baseline (16/40).

### Task 1.2: S28 vs S31 Ablation Benchmark on `discriminating` Panel (40 tasks)
- **Objective:** Measure the exact lift of adaptive lexical coupling and Turn-1 dual-source inlining against the S28 baseline.
- **Command to Execute:**
  ```bash
  uv run python -m harness.eval_candidate --tag S31 --panel discriminating --push
  ```
- **Estimated Runtime:** ~5.5 hours on 4xL4.
- **Success Criteria:** Direct task resolution delta $\ge +3$ tasks over S28.

---

## 3. Priority 2: Small-Model Bonus Track (E4B LoRA Fine-Tuning)

### Task 2.1: Gemma-4 E4B SWE LoRA Training Run
- **Target:** $10,000 Small-Model Bonus Track (models $\le 4\text{B}$ parameters).
- **Current Leaderboard Score:** `0.06` (3/58 tasks).
- **Candidate Architecture:** `candidates/E20` with PEFT LoRA adapter (`swe_lora`).
- **Dataset:** `data/distill/distill_filtered_scored.jsonl` (3,400 curated SWE-bench trajectories).
- **Hyperparameters:**
  - Rank: $r=16, \alpha=32$
  - Target modules: `q_proj`, `v_proj`, `k_proj`, `o_proj`, `gate_proj`, `up_proj`, `down_proj`
  - Learning rate: $2\times 10^{-4}$ with cosine decay
  - Epochs: 2
  - Batch size: 4 per device $\times$ 4 gradient accumulation steps
- **Command to Execute:**
  ```bash
  uv run python -m harness.lora_train --config configs/lora_e4b.yaml --push-kernel
  ```
- **Estimated Runtime:** ~4.0 hours on Kaggle 4xL4.

---

## 4. Priority 3: Kaggle Live Submission Queue

### Task 3.1: Live Submission of Candidate S32
- **Trigger:** Immediate upon completion of pending submission `ref: 58077853` (`S31`) and daily submission slot reset.
- **Bundle File:** `candidates/S32/submission.zip`
- **Submission Command:**
  ```bash
  uv run python -m harness.submit --tag S32 --hypothesis "S32 150% Super-Arm: timeout_seconds=240, max_tool_calls=28, adaptive bm_qual fusion, dual-source inlining"
  ```
- **Verification Pre-requisite:**
  ```bash
  PYTHONDONTWRITEBYTECODE=1 uv run pytest -q
  uv run python -m harness.audit_config candidates/S32/bundle
  ```
