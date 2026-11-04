# GPU Compute & Training Assessment: Can Heavy GPU Runs Improve the Score by a Lot?

**Date:** 2026-11-04  
**Competition:** `gemma-4-developer-agent` (Featured, $75,000 prize pool)  
**Target:** Securing Top-10 / Gold Medal (`0.24+` public score) and Small-Model Track Prize  

---

## 1. Executive Answer: Do We Need Heavy GPU Training?

**No.** In this competition, heavy GPU fine-tuning is **not** how the top leaderboard scores are achieved. 

Extensive forensics on the leaderboard and internal ablation logs demonstrate that spending dozens of GPU hours on large-scale model training has either **failed outright (scoring 0.00)** or degraded performance compared to clean, deterministic agent scaffolding.

The competitive ceiling (`0.29` LB — Team Yurnero) has remained completely flat since October 29 without model retraining. As Rank 1 documented on the Kaggle forums:
> *"Making your solution stable is one of the intended challenges."*

The score frontier is won through **harness reliability, deterministic time-budget control, eliminating procrastination timeouts, and robust file editing**, not gradient weight updates.

---

## 2. Empirical Evidence: Why Heavy Fine-Tuning Fails

1. **Generic Trajectory SFT Causes Catastrophic Tool-Use Drift:**
   - Multiple public attempts at generic trajectory SFT on Gemma-4 resulted in `0.00` LB scores or performance drops from `4/32` to `2/32`.
   - **Root Cause:** Gemma-4 is already instruction-tuned. Fine-tuning across noisy external trajectories breaks its adherence to Google ADK's strict JSON tool-calling schema, introduces distribution drift on unseen repository structures, and induces token repetition loops in the `<|channel>thought` stream.
2. **The "Gold Gap" (+5 Tasks to Gold) Is 100% Mechanical:**
   Our audit of 21 solvable tasks on the Kaggle 4xL4 evaluator (`reports/FABLE_ARGON_DIAGNOSTIC_REPORT.md`) proved that the gap between our `0.15` baseline (9/58 tasks) and the `0.24` Gold Medal threshold (14/58 tasks) comes down to **three specific mechanical failure modes**:
   - **Horizon Exhaustion / Procrastination:** 100% of failed solvable tasks ran out of clock before landing an edit (solved tasks edit at ~106s; failed tasks spent 5–18 reading turns and timed out with 0 edits).
   - **Compaction Amnesia:** At 14,336 tokens, ADK background summarization dropped previous tool arguments, causing the model to loop through repetitive file searches.
   - **Parser / Syntax Rejections:** Near-miss search blocks caused repeated rejection loops and wasted tool calls.

👉 **Fixing these 3 mechanical leaks via ARGON/FABLE v4 (shipped in candidate `S15`) recovers +3 to +5 tasks without consuming any training GPU compute.**

---

## 3. Where GPU Compute *IS* Valuable (And the Exact Time Required)

There are only **two specific scenarios** where GPU compute is genuinely useful in this competition. Neither requires external cloud clusters, multi-day runs, or Colab Pro:

| Scenario | Hardware & Location | Duration | High Score Lift? | Purpose & Impact |
| :--- | :--- | :---: | :---: | :--- |
| **A. Offline Validation Panel** (`harness.eval_candidate`) | Kaggle 4xL4 Kernel | **~1.5 hours** | **Essential** | Evaluates candidate agents on the 21-task solvable panel offline, preventing the burning of our 1 daily Kaggle submission slot on regressions. |
| **B. Targeted E4B Editing LoRA** (`kernels/lora_train/`) | Kaggle 4xL4 Kernel | **~20–25 minutes** | **Massive for Small-Model Track** | Trains a minimal PEFT adapter (rank 16, 7 linear layers) on clean, leak-filtered trajectories to fix wrong-file editing on E4B. (Public leader is only `0.06`). |

---

## 4. Compute Breakdown for Available GPU Runs

```mermaid
flowchart TD
    A["Need Compute?"] --> B{"Which Track?"}
    B -- "Main Track 31B (Gold Medal)" --> C["0 Training GPU Hours Needed"]
    C --> D["S15 ARGON/FABLE v4 already submitted (Ref 57990215)"]
    D --> E["Wait for Kaggle Scorer Queue (~20-26h total turnaround)"]
    
    B -- "Small-Model Track (E4B)" --> F["Targeted PEFT LoRA (120 steps)"]
    F --> G["Kaggle 4xL4 GPU: 20-25 minutes total"]
    G --> H["Inject adapter into E13 bundle"]
```

### 1. Kaggle Evaluation Queue for `S15` (`ref: 57990215`)
- **Location:** Kaggle internal evaluation cluster (no local or user GPU consumed).
- **Execution Time:** ~7.5 to 11.25 hours (120 hidden benchmark tasks sequentially at up to 5.0 minutes per task).
- **Total Turnaround (Queue + Execution):** **~20 to 26 hours**. (Measured from `S1`: 24h 26m from submission to leaderboard display).

### 2. Targeted E4B LoRA Training (`kernels/lora_train/build.py`)
- **Location:** Single Kaggle 4xL4 GPU kernel (`vijaikm/g4-lora-train`).
- **Setup & Trajectory Filtering:** ~2 to 3 minutes.
- **LoRA SFT Training (120 steps):** ~15 to 20 minutes.
- **vLLM Verification & Checkpointing:** ~3 to 5 minutes.
- **Total Runtime:** **~25 minutes total**.

---

## 5. Strategic Conclusion

1. **Main Track (Gold Medal):** Do **not** attempt large-scale model training. All required algorithmic breakthroughs are already built, validated, and actively running in the Kaggle queue under submission `57990215` (`S15`).
2. **Small-Model Track:** When ready to contest the small-model prize category, execute the ready-made 20-minute script:
   ```bash
   uv run python kernels/lora_train/build.py --model e4b --r 16 --steps 120 --push
   ```
