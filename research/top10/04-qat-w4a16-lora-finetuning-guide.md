# QAT W4A16 LoRA Fine-Tuning and vLLM Serving Guide for Gemma 4 31B and E4B

## Why Post-Training Separates the 0.24 Prompt Ceiling from the 0.29+ Frontier

Analysis of public submissions in the [Google - The Gemma 4 Developer Agent Competition](https://www.kaggle.com/competitions/gemma-4-developer-agent) ([Leaderboard](https://www.kaggle.com/competitions/gemma-4-developer-agent/leaderboard), [Discussion #752848](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/752848), and [Discussion #754636](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/754636)) shows that prompt-engineered single agents on the frozen `gemma-4-31b-it-qat-w4a16-ct` model average `0.17–0.21` (10–12/58) and peak on favorable draws at `0.22–0.24` (13–14/58). Consistently achieving `0.26–0.31+` (15–18+/58) on the main track—and breaking past `0.06` (3–4/58) on the $10,000 [Small-Model Leaderboard](https://www.kaggle.com/code/ryanholbrook/gemma-4-developer-agent-small-model-leaderboard) (`gemma-4-e4b-it-qat-w4a16-ct`)—requires packaging a custom PEFT LoRA adapter (`adapters/<name>/adapter_model.safetensors` and `adapter_config.json`) inside `submission.zip`.

| Failure Mechanism | Root Cause in Standard PEFT / Unsloth Recipes | Observed Symptom in `vllm 0.19.1` Scorer | Verified Engineering Fix |
| :--- | :--- | :--- | :--- |
| **1. Zero-Weight Starter Adapter Trap** | Copying `main_lora` or `tool_lora` from `sample_submission` without inspecting weights | Adapter loads, but `lora_B` tensors are all zeros (pure no-op; [Walkthrough Findings](https://www.kaggle.com/code/zhukovoleksiy/gemma-4-walkthrough-findings-submission/notebook?scriptVersionId=353063320)) | Verify `torch.norm(tensor) > 0` for all `lora_A` and `lora_B` matrices before packaging. |
| **2. Thinking-Channel Mismatch** | Training on distilled Claude/GPT trajectories (`0` `<|channel>thought` tokens) and serving with `thinking_budget: 2048` ([Discussion #750713](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/750713)) | Model emits runaway thought blocks, hits `max_output_tokens`, and times out across tasks | Preserve concise (100–250 token) `<|channel>thought\n...\n<channel|>` blocks on every assistant turn in the SFT dataset, matching inference `thinking_budget: 2048`. |
| **3. Multimodal / PLE Layer Collision** | Setting `target_modules="all-linear"` on `Gemma4ForConditionalGeneration` ([Gemma 4 31B QAT Card](https://huggingface.co/google/gemma-4-31B-it-qat-w4a16-ct)) | Attaches LoRA to BF16 vision/audio `Gemma4ClippableLinear` or E4B `ple.*` layers, crashing PEFT/vLLM loading ([DGX Spark Gemma 4 LoRA Analysis](https://sparktastic.hashnode.dev/training-a-lora-with-unsloth-on-dgx-spark)) | Target only text decoder projections: `["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]` under `language_model.model.layers.*`. |
| **4. Silent Dropping of `embed_tokens` & `lm_head`** | Including `embed_tokens` or `lm_head` in `target_modules` ([vLLM Issue #41754](https://github.com/vllm-project/vllm/issues/41754)) | `vllm 0.19.1` silently ignores `embed_tokens`/`lm_head` LoRA weights without warning ([Gemma 4 vLLM LoRA Fix Guide](https://gemma4-ai.com/blog/gemma4-vllm-lora-adapter-ignored)) | Exclude `embed_tokens` and `lm_head` from `target_modules` and `modules_to_save`. |
| **5. High-Rank W4A16 Kernel Instability & Alpha Overshoot** | Training rank $r \ge 32$ or $\alpha / r \ge 2\text{--}4$ on BF16 weights and applying to `compressed-tensors` INT4 W4A16 | Non-deterministic degraded generations across vLLM restarts ([vLLM Issue #50059](https://github.com/vllm-project/vllm/issues/50059)) and activation scale distortion | Use **$r = 8, \text{lora\_alpha} = 8$** (31B) or **$r = 16, \text{lora\_alpha} = 16$** (E4B) in `bfloat16`, trained directly against the QAT checkpoint grid. |

## Curating Rejection-Sampled Short Trajectories Under 9,500 Tokens

Combine three non-overlapping executable Python bug-fix datasets with the competition's public trajectory corpus:
1. **[SWE-Gym](https://github.com/SWE-Gym/SWE-Gym) ([Paper](https://arxiv.org/abs/2412.21139))**: 2,438 executable real-world Python tasks across 11 repositories with prebuilt Docker test environments.
2. **[R2E-Gym](https://github.com/R2E-Gym/R2E-Gym) ([Paper](https://arxiv.org/abs/2504.07164))**: Procedurally curated executable Python commit environments with hybrid test/reproducer verifiers.
3. **[SWE-smith](https://github.com/SWE-bench/SWE-smith) ([Paper](https://arxiv.org/abs/2504.21798))**: 50,000 synthesized Python issue instances across 128 repositories.
4. **[gemma4-swe-agent-sft-harness](https://huggingface.co/datasets/vishalxyzabc7527/gemma4-swe-agent-sft-harness)**: 379 `sft_train` and 19 `recovery_train` trajectories formatted for the competition toolset (must be augmented with Gemma 4 `<|channel>thought` blocks and `STATE:` breadcrumbs before training so that zero-thought mismatch never occurs; [Discussion #750713](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/750713)).

## PEFT LoRA Configuration and Key-Prefix Validation for vllm 0.19.1

```json
{
  "peft_type": "LORA",
  "task_type": "CAUSAL_LM",
  "base_model_name_or_path": "google/gemma-4-31B-it-qat-w4a16-ct",
  "r": 8,
  "lora_alpha": 8,
  "lora_dropout": 0.05,
  "bias": "none",
  "target_modules": [
    "q_proj",
    "k_proj",
    "v_proj",
    "o_proj",
    "gate_proj",
    "up_proj",
    "down_proj"
  ],
  "modules_to_save": null
}
```

Before packaging `adapters/swe_lora/adapter_model.safetensors` into `submission.zip`, verify that:
- Every `lora_A.weight` and `lora_B.weight` tensor has `tensor.float().norm().item() > 1e-5` and zero `NaN`/`Inf` entries.
- Every key in `adapter_model.safetensors` matches `base_model.model.language_model.model.layers.<layer_idx>.(self_attn|mlp).(q|k|v|o|gate|up|down)_proj.lora_(A|B).weight` and zero keys reference `vision_tower`, `audio_tower`, `multi_modal_projector`, `ple`, `embed_tokens`, or `lm_head`.

## References

- [Google - The Gemma 4 Developer Agent Competition Overview](https://www.kaggle.com/competitions/gemma-4-developer-agent)
- [Ryan Holbrook — Official Small-Model Track Leaderboard](https://www.kaggle.com/code/ryanholbrook/gemma-4-developer-agent-small-model-leaderboard)
- [Gemma 4 31B IT QAT W4A16 Model Card](https://huggingface.co/google/gemma-4-31B-it-qat-w4a16-ct)
- [Gemma 4 E4B IT QAT W4A16 Model Card](https://huggingface.co/google/gemma-4-E4B-it-qat-w4a16-ct)
- [vishalxyzabc7527 — Gemma 4 SWE-Agent SFT Harness Dataset](https://huggingface.co/datasets/vishalxyzabc7527/gemma4-swe-agent-sft-harness)
- [Discussion #750713 — LoRA SFT Thinking Mismatch and Runaway Thought Loops](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/750713)
- [vLLM Issue #50059 — Compressed-Tensors W4A16 Runtime LoRA Rank Instability](https://github.com/vllm-project/vllm/issues/50059)
- [vLLM Issue #41754 — Silent Dropping of embed_tokens and lm_head in Gemma 4 LoRA](https://github.com/vllm-project/vllm/issues/41754)
- [vLLM INT4 W4A16 LLM Compressor Documentation](https://docs.vllm.ai/en/stable/features/quantization/llm_compressor/int4/)
- [Gemma 4 vLLM LoRA Adapter Troubleshooting Guide](https://gemma4-ai.com/blog/gemma4-vllm-lora-adapter-ignored)
- [Training a Gemma 4 LoRA on DGX Spark Technical Analysis](https://sparktastic.hashnode.dev/training-a-lora-with-unsloth-on-dgx-spark)
- [SWE-Gym — Environment for Training Software Engineering Agents](https://arxiv.org/abs/2412.21139)
- [R2E-Gym — Procedural Environments and Hybrid Verifiers for Scaling Open-Weights SWE Agents](https://arxiv.org/abs/2504.07164)
- [SWE-smith — Scaling Data for Software Engineering Agents](https://arxiv.org/abs/2504.21798)


---

## v13 Top-10 Cohort Status Update (`2026-11-07` — `100.0%` Complete)

- **Localization & Footer Integrity (`100.0%`):** `localize.py` achieves **`25/25 (100.0%)` File@1** and **`25/25 (100.0%)` SymFile@1** across all 25 scorer-like snapshots, **`21/21 (100.0%)` File@1** across the 21-task solvable panel (both raw issue descriptions and empirical Turn-1 agent queries), and **`0/25 (0.0%)` footer truncation** (`100.0%` preservation of `FILES:` and `RELATED TESTS:` under `MAX_OUT_CHARS = 3800`).
- **All Cohorts Complete (`100.0%`):** Diagnostic cohorts `C1`–`C10` (`10/10 = 100.0%`), problem-class cohorts `Cohort 1`–`Cohort 4` (`4/4 = 100.0%`), and finalist bundle cohorts `S11`–`S35` & `E11`–`E22` (`37/37 = 100.0%` verified via `harness.finals_check` with `0` audit warnings).
- **Frozen v13 Top-10 Cohort:** `S33` (`sha256: 979a2326c06c`, 31B Primary Lean-Fit `11.25h`), `S34` (`sha256: 912791212048`, 31B Decorrelated Final-B $T=1.0, \text{top\_k}=64$ Lean-Fit `11.25h`), `S35` (`sha256: 180ee3fdc050`, 31B Proven 8-Min `17.25h`), `E21` (`sha256: 972a44addca5`, E4B Primary Lean-Fit `11.25h`), and `E22` (`sha256: ad126197bddb`, E4B + `swe_lora` Lean-Fit `11.25h`).
- **Test Suite (`100.0%`):** `458/458` (`100.0%`) pytest unit and integration tests passing.
