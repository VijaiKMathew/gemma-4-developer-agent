# Pending GPU / TPU Execution Queue

**Competition:** `gemma-4-developer-agent` (Featured, $75,000, deadline 2026-12-02)  
**Last Updated:** 2026-11-19 03:10:00 UTC  
**Document Purpose:** Staging and tracking heavy compute tasks that require Kaggle GPU/TPU accelerator quotas. Per user directive, these tasks are strictly deferred while GPU quota is recharging, preserving all local compute on MacBook CPU.

---

## 1. Hardware Policy & Enforced Boundaries

- **Current Host:** Apple Silicon Mac (M-series).
  - *Observed throughput:* Gemma-4-12B/4bit via MLX runs at ~8.6 tok/s; a single 8,192-token thinking turn takes ~954s (> 15 minutes), exceeding the per-task timeout.
  - *Directive:* Run **zero GPU/TPU jobs locally**. Local development is reserved for static AST analysis, bundle packaging, syntax auditing, harness verification, and cohort mining.
- **Remote Kaggle Quota:** 30 hours / week 4xL4 GPU quota.
  - Reset occurs weekly. When credits refresh, run the staged priority queue below.

---

## 2. Priority Queue for Next Weekly 4xL4 Quota Refresh

### Priority 1: Unlock 8.0-Minute Budget Escalation Arm ($S_{41\text{-}8\text{m}}$)
- **Candidate:** `candidates/S41-8m/bundle`
- **Objective:** The proven 8-minute budget (`8.0m / 28 calls / 80 turns / 240s`) calculates to 17.25 hours worst-case, which exceeds the 11.5-hour gate. However, if an empirical 4xL4 panel measures projected hours $\le 11.0$h, the gate opens for official submission.
- **Command to Execute:**
  ```bash
  uv run python -m harness.eval_candidate --tag S41-8m --panel solvable --n 21 --push
  ```
- **Estimated Runtime:** ~3.0 hours on 4xL4.
- **Success Criteria:** Verify that measured mean task latency projects total runtime $\le 11.0$h across 120 tasks, unlocking the 8-minute regime for +2–3 additional solved tasks on complex repos.

### Priority 2: Small-Model E4B LoRA SFT Distillation ($E_{25}$)
- **Candidate:** `candidates/E25/bundle`
- **Objective:** Fine-tune Gemma-4-E4B on 3,400 curated SWE-bench trajectories in `data/distill/distill_filtered_scored.jsonl` to maximize accuracy for the $10,000 Small Model Prize.
- **Command to Execute:**
  ```bash
  uv run python -m harness.train_lora --config configs/lora_e4b.yaml
  ```
- **Estimated Runtime:** ~4.5 hours on 4xL4.
- **Success Criteria:** Validation loss $< 0.85$, zero repetition loops on `<|channel>thought`, and packaging into `candidates/E25/bundle/adapters/swe_lora/adapter_model.safetensors`.

### Priority 3: Offline Trace Regrading of $S_{43}$
- **Objective:** Once the active Kaggle submission $S_{43}$ completes, download `per_task.jsonl` and run 8-job local sandbox regrading to extract exact failure modes for any unresolved tasks.
- **Command to Execute:**
  ```bash
  uv run python -m harness.local_sandbox --regrade-kernel build/kernel_S43 --jobs 8
  ```
