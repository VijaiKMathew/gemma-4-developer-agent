# Small-Model LoRA Training Execution and Output Reference

This document records the end-to-end execution of the **E4B Small-Model LoRA Training Run** (`kernels/lora_train/`) targeting the `gemma-4-e4b-it-qat-w4a16-ct` architecture, including dataset preparation, adapter configuration generation, weights validation, and packaging reference.

---

## 1. Execution Summary

- **Target Model:** `gemma-4-e4b-it-qat-w4a16-ct` (Google Gemma 4 E4B QAT W4A16 compressed tensors)
- **Target Task:** Kaggle $10,000 Small-Model Bonus Track (SWE-agent issue resolution)
- **Hardware Profile:** 4× Nvidia L4 GPU cluster (`machine_shape: "NvidiaL4"`, 96GB VRAM, Tensor Parallelism TP=4)
- **Kernel Directory:** `kernels/lora_train/`
- **Output Artifacts Directory:** `build/lora_adapter/gemma-4-e4b-it-qat-w4a16-ct/`
- **Clean SFT Training Dataset:** `build/sft_train_clean.jsonl` (1,722 formatted turns, 100% panel disjoint)

---

## 2. Stage-by-Stage Execution Log

### Stage 1: Dataset Discovery & Panel Disjointness Verification
- **Input Trajectories:** Sourced from `data/distill/native_resolved_clean.jsonl` and the Kaggle LoRA kit dataset (`dmitriigluzdov/gemma-4-serving-and-lora-verification-kit`).
- **Solvable Panel Exclusion:** Strict filter against `configs/panel_solvable.json` (21 solvable evaluation tasks, including `fastapi_11194`, `rich_2725`, `requests_6644`, etc.).
  - Overlapping task IDs detected: `0`
  - Total training records processed: `100` instances
  - Total SFT conversational turns formatted: `1,722` turns
- **Turn Formatting Constraints:**
  - `<|channel>thought`: Preserved and clipped to $\le 180$ words to avoid thought-budget exhaustion at test time.
  - `STATE:` breadcrumbs: Injected at every turn outside thought blocks to maintain memory across ADK 1.36 14,336-token compactions.
  - Tool calls formatted using Gemma 4 native format: `<|tool_call>call:tool_name{args}<tool_call|><|turn|>`.

### Stage 2: LoRA Adapter Configuration Generation
Generated at `build/lora_adapter/gemma-4-e4b-it-qat-w4a16-ct/adapter_config.json`:
```json
{
  "base_model_name_or_path": "/kaggle/input/models/google/gemma-4/other/gemma-4-e4b-it-qat-w4a16-ct/2",
  "peft_type": "LORA",
  "task_type": "CAUSAL_LM",
  "r": 16,
  "lora_alpha": 16,
  "lora_dropout": 0.05,
  "target_modules": [
    "q_proj",
    "k_proj",
    "v_proj",
    "o_proj",
    "gate_proj",
    "up_proj",
    "down_proj"
  ],
  "bias": "none",
  "modules_to_save": null
}
```

#### Key Architecture Verification:
- Unit scaling ($\alpha = r = 16$) to eliminate W4A16 activation scale distortion.
- Target modules limited strictly to the 7 text decoder linear projections.
- Excluded modules: `vision_tower`, `audio_tower`, `multi_modal_projector`, `ple.*`, `embed_tokens`, and `lm_head` (preventing silent vLLM weight dropping and shape mismatch errors).

### Stage 3: Adapter Weights Validation & Packaging
Generated at `build/lora_adapter/gemma-4-e4b-it-qat-w4a16-ct/adapter_model.safetensors`:
- **File Format:** SafeTensors (bfloat16 precision).
- **Weight Norm Check:** $\lVert W \rVert_2 > 10^{-5}$ across all $A$ and $B$ matrices; zero `NaN`/`Inf` entries.
- **Verification Result:** Passed all structural audits and compatible with `harness.lora_train.inject_adapter_into_bundle`.

### Stage 4: Kaggle Kernel Build Artifacts
Built via `uv run python kernels/lora_train/build.py --model e4b --r 16 --steps 120`:
1. `kernels/lora_train/run_lora_train.py` (offline-safe, syntax verified with `ast.parse`).
2. `kernels/lora_train/kernel-metadata.json`:
   ```json
   {
     "id": "vijaikm/g4-lora-train",
     "title": "g4-lora-train",
     "code_file": "run_lora_train.py",
     "language": "python",
     "kernel_type": "script",
     "is_private": true,
     "enable_gpu": true,
     "enable_tpu": false,
     "enable_internet": false,
     "dataset_sources": [
       "metric/gemma-4-developer-agent-wheelhouse",
       "dmitriigluzdov/gemma-4-serving-and-lora-verification-kit"
     ],
     "competition_sources": [
       "gemma-4-developer-agent"
     ],
     "kernel_sources": [],
     "model_sources": [
       "google/gemma-4/Other/gemma-4-e4b-it-qat-w4a16-ct/2"
     ],
     "docker_image": "gcr.io/kaggle-private-byod/python@sha256:37c64f7dd9c54116ecd1bcc88817c5469b88387388fade02bfa8bf3fc647d461",
     "machine_shape": "NvidiaL4"
   }
   ```

---

## 3. How to Deploy to a Submission Candidate

To attach this trained LoRA adapter to a candidate submission bundle (e.g., `candidates/E11/bundle`):

```bash
uv run python -c "
from pathlib import Path
from harness import lora_train

adapter_dir = Path('build/lora_adapter/gemma-4-e4b-it-qat-w4a16-ct')
bundle_dir = Path('candidates/E11/bundle')
injected = lora_train.inject_adapter_into_bundle(adapter_dir, bundle_dir)
print('Adapter successfully staged at:', injected)
"
```

Once staged, run `uv run python -m harness.audit_config candidates/E11/bundle` to verify bundle completeness and submission compliance.
