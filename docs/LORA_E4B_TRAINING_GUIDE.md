# Small-Model LoRA Training Run Guide (`kernels/lora_train/`)
**Target Track:** Gemma 4 Developer Agent — Small-Model Track (`gemma-4-e4b-it-qat-w4a16-ct`)  
**Hardware & Budget:** 4× Nvidia L4 GPU cluster (`machine_shape: "NvidiaL4"`), 120 training steps, ~20–30 minutes total.

---

## 1. Overview & Objectives

In the $10,000 [Small-Model Leaderboard](https://www.kaggle.com/code/ryanholbrook/gemma-4-developer-agent-small-model-leaderboard), vanilla `gemma-4-e4b-it-qat-w4a16-ct` prompt-engineered agents frequently plateau around **0.05–0.06 (3–4 solved tasks)** due to two primary failure modes:
1. **Tool Quoting / Syntax Mangling:** Emitting malformed tool-call JSON, invalid quotes, or runaway string arguments that trigger repeated rejection loops.
2. **Missing `STATE:` Memory Structure:** Looping across redundant reads once ADK 1.36 compacts conversation history past 14,336 tokens.

To break out of the 0.05 basin, this module provides the automated tooling to run a parameter-efficient fine-tuning (LoRA SFT) pass on Kaggle 4× L4 GPUs to produce a validated adapter: `adapters/swe_lora/adapter_model.safetensors` and `adapter_config.json`.

---

## 2. Kernel Architecture & Execution Stages

The kernel payload in `kernels/lora_train/` executes in three distinct, time-budgeted phases:

```
[Phase 1: Dataset Prep] (~2-3 min)
  ├── Mounts kit dataset: dmitriigluzdov/gemma-4-serving-and-lora-verification-kit
  ├── Filters out the 21-task solvable evaluation panel (configs/panel_solvable.json)
  ├── Trims thought blocks <= 180 words (<|channel>thought ... <channel|>)
  └── Enforces single-line plain-text STATE: breadcrumbs on every step

[Phase 2: LoRA SFT Training] (~15-20 min)
  ├── Target: gemma-4-e4b-it-qat-w4a16-ct (r=16, alpha=16, lr=1e-4)
  ├── 7 text decoder linear projections (q_proj, k_proj, v_proj, o_proj, gate_proj, up_proj, down_proj)
  ├── Excludes vision, audio, PLE layers, embed_tokens, and lm_head
  └── Runs 120 steps with bfloat16 mixed precision on 4x L4 GPUs

[Phase 3: vLLM Verification & Checkpoint] (~3-5 min)
  ├── Verifies adapter_model.safetensors norm > 1e-5 and zero NaNs
  ├── Validates PEFT adapter_config.json schema
  └── Stages outputs to /kaggle/working/lora_adapter/gemma-4-e4b-it-qat-w4a16-ct/
```

**Total Expected Runtime:** ~20 to 30 minutes from push to finished adapter weights.

---

## 3. How to Build, Push, and Retrieve the Weights

### Step 1: Build the Kernel Script and Metadata
```bash
uv run python kernels/lora_train/build.py --model e4b --r 16 --steps 120
```
This generates:
- `kernels/lora_train/run_lora_train.py` (compiled, self-contained, offline-safe execution script)
- `kernels/lora_train/kernel-metadata.json` (configured for private 4× L4 Kaggle execution with the required dataset and model sources)

### Step 2: Push the Kernel to Kaggle
```bash
uv run python kernels/lora_train/build.py --model e4b --r 16 --steps 120 --push
# or manually via kaggle cli:
kaggle kernels push -p kernels/lora_train
```

### Step 3: Monitor Execution
```bash
kaggle kernels status vijaikm/g4-lora-train
```

### Step 4: Download Adapter Weights & Inject into Submission Bundle
Once completed on Kaggle:
```bash
# Download kernel output
kaggle kernels output vijaikm/g4-lora-train -p build/lora_e4b_output

# Inject into small-model candidate bundle (e.g., candidates/E11/bundle)
uv run python -c "
from pathlib import Path
from harness import lora_train
lora_train.inject_adapter_into_bundle(
    adapter_dir=Path('build/lora_e4b_output/lora_adapter/gemma-4-e4b-it-qat-w4a16-ct'),
    bundle_dir=Path('candidates/E11/bundle')
)
"
```

---

## 4. Verification and Validation Protocol

Before shipping a bundle containing the newly trained adapter:
1. **Audit Bundle Cleanliness:**
   ```bash
   uv run python -m harness.audit_config candidates/E11/bundle
   ```
2. **Verify PEFT Keys:**
   Ensure no multimodal (`vision_tower`, `audio_tower`, `ple`) or uncompressed vocabulary (`embed_tokens`, `lm_head`) tensors exist in `adapter_model.safetensors`.
3. **Run Candidate Verification:**
   ```bash
   uv run python -m harness.verify
   ```
