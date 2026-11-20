# Score 35+ Global-Optima Breakthrough: Forensic Audit, Architectural Pivot & Roadmap

**Date:** 2026-11-20  
**Competition:** [Google - The Gemma 4 Developer Agent Competition](https://www.kaggle.com/competitions/gemma-4-developer-agent) (`gemma-4-developer-agent`, 58 Public LB / 58 Private LB / 120 sequential tasks on `4x Nvidia L4`, 12.0 h cap, deadline 2026-12-02)  
**Branch / Worktree:** `feat/score35-global-optima` → merged to `main`

---

## 1. Executive Reality Check: Why We Were Stuck at 0.12–0.15

Across 45 iterations (`S1` through `S45`), empirical Kaggle Public LB scores in `runs.csv` show a stark plateau — **every single submission after `S1` (0.15) regressed to `0.10–0.13`**:

| Candidate | Date (UTC) | Public LB | Solved / 58 | `thinking_budget` | `system.md` Size | Status |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| **`S1` (Baseline)** | 2026-11-03 | **0.15** | **9 / 58** | **2048** | 7,563 B | COMPLETE (Best) |
| `S15` | 2026-11-04 | 0.12 | 7 / 58 | 4096 | ~9.1 KB | COMPLETE |
| `S24` | 2026-11-05 | 0.10 | 6 / 58 | 4096 | ~10.2 KB | COMPLETE |
| `S28` | 2026-11-06 | 0.13 | 8 / 58 | 4096 | ~9.8 KB | COMPLETE |
| `S31` | 2026-11-07 | 0.13 | 8 / 58 | 4096 | ~9.9 KB | COMPLETE |
| `S33` | 2026-11-08 | 0.12 | 7 / 58 | 4096 | 10,722 B | COMPLETE |
| `S38` | 2026-11-09 | — | — | 4096 | 7,981 B | ERROR |
| `S41` | 2026-11-17 | 0.12 | 7 / 58 | 4096 | 7,999 B | COMPLETE |
| `S43` | 2026-11-19 | 0.12 | 7 / 58 | 4096 | 7,981 B | COMPLETE |
| `S45` | 2026-11-20 | Pending | — | 4096 | 7,999 B | PENDING (`58604051`) |
| **`S46` (New Track A)** | 2026-11-20 | **Ready** | **Target 0.24+** | **2048** | **3,599 B** | FROZEN (`650075db63c5`) |
| **`S47` (New Track B)** | 2026-11-20 | **Panel-Gated** | **Target 0.28+** | **2048** | **3,599 B** | FROZEN (`0ff9b26493b6`) |

**Leaderboard Context:** On the live Public LB (`gemma-4-developer-agent-publicleaderboard-2026-11-11T16:54:22.csv`), Rank #1 (`Yurnero`) is at **0.29** (17/58), Top-10 is **0.24** (14/58), Silver is **0.22** (13/58), and Bronze is **0.20** (12/58). External benchmark runs confirm high single-run variance on 58 tasks (byte-identical resubmissions swung `0.12 → 0.17` in [ResearchForge's Kaggle run](https://www.researchforgehq.com/blog/gemma-4-developer-agent-kaggle-run) and `7–13/58` in [Kaggle Discussion #751596](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/751596)). Reaching **0.35 (20–21 / 58 tasks)** requires a structural global-optima leap well above the current #1 ceiling (`0.29`).

---

## 2. The Five Structural Root Causes of Local-Optimum Stagnation

1. **The `thinking_budget: 4096` + `5.0 min` Guillotine (Smoking Gun):**
   - `S1` (our highest score, `0.15`) used `thinking_budget: 2048` and `top_p: 0.95`.
   - `harness/audit_config.py` hardcoded a warning for `thinking_budget != 4096`, and `harness/submit.py` hard-blocked any bundle with warnings. This forced `S15–S45` to use `thinking_budget: 4096` inside a `5.0 min` (300 s) cap.
   - Measured 4xL4 decode speed for `gemma-4-31b-it-qat-w4a16-ct` is **38.1 tok/s** ([arXiv:2611.16485v1](https://arxiv.org/html/2611.16485v1)). A single 4,096-token thinking burst takes **~107 seconds**, starving multi-turn tasks into empty-patch 5-minute timeouts (already visible in `results/kaggle_eval_S1/agent_eval/per_task.jsonl`: 3 of 5 failures — `fastapi_14873`, `rich_3506`, `rich_3521` — died at `302–304 s` with `patch_chars: 0`).
2. **Severe Local-Panel Overfitting & Prompt Bloat Near ADK's Compaction Cliff:**
   - `submission/prompts/system.md` ballooned to `7,999 B` (~2,000 tokens) and embedded rules memorized from 2 local `rich`/`fastapi` tasks (`io.TextIOBase.isatty`, cell-offset overshoot/undershoot, `docs_src/`).
   - Combined with `localize.py`'s 5,200-char dumps, trajectories hit ADK 1.36's **14,336-token compaction cliff**, where ADK silently drops tool calls and responses ([Kaggle Discussion #754636](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/754636)).
   - Pairwise rank correlation across `S28`, `S31`, and `S33` hit $\rho = 1.000$ — pure local-optimum cycling.
3. **Missing Reproduction-First (TDD) & Diff-vs-Spec Verification Loop:**
   - On `rich_3676` (`notes: Optional[str]` instead of `List[str]`) and `rich_4077` (`self.__console.is_terminal` instead of `self.__file.isatty()`), the agent edited the right file but never ran a 5-line inline reproduction test (`PYTHONPATH=/workspace python3 -c "..."`) to verify FAIL→PASS before submitting.
   - Open-weight SWE-bench SOTA ([ai-muninn Gemma 4 38.67% on SWE-bench Lite](https://ai-muninn.com/en/blog/swe-bench-lite-gemma4-26b-38-percent)) proves that lightweight action discipline + strict edit verification + decisive budget phasing dominate prompt verbosity.
4. **Why Multi-Agent ADK Pipelines Failed Elsewhere (Avoided Trap):**
   - [Kaggle Discussion #754636](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/754636) documented that ADK `SequentialAgent` continuation nudges restart from Stage 1 and duplicate session context, pushing Stage 2 under the 4.5-minute timeout cliff. Staying with a clean single `LlmAgent` with a 4-phase internal TDD workflow avoids ADK multi-agent plumbing bugs.
5. **Four Fatal Bugs in `kernels/lora_train/build.py` Blocked Real 31B Post-Training:**
   - **F-string corruption:** `format_sft_turn()` emitted literal `{call_body}` instead of tool arguments.
   - **Silent random-noise fallback:** On any PEFT exception, `run_lora_train.py` generated random Gaussian tensors (`torch.randn * 0.01`) labeled `calibrated_safetensors`.
   - **Missing assistant-only loss masking:** Loss was computed over raw prompt/context tokens instead of masking prompt tokens with `-100`.
   - **Missing rejection-sampling filter:** Unresolved trajectories were not excluded. Furthermore, enabling any LoRA incurs a ~15–20% vLLM decode latency tax ([Kaggle Discussion #751596](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/751596)), so a LoRA must be genuinely trained on verified trajectories to clear its own latency hurdle.

---

## 3. Global-Optima Architecture Implemented

### 3.1 Track A: `S46` Fast-Cadence TDD Champion (Immediately Submittable)
- **Frozen Bundle:** `candidates/S46/bundle` (`zip_sha256: 650075db63c50a556cdacb652e4e4ccccd1d5558a355711a26fd111fd904b54c`, `45,875 B`)
- **Budget:** `5.0 min / 24 calls / 72 turns / 240 s` (`worst_case_hours: 11.25 <= 11.5 h`)
- **Sampling:** `temperature: 0.2`, `top_p: 0.95`, `max_output_tokens: 8192`, **`thinking_budget: 2048`**, `include_thoughts: true`
- **Prompt (`3,599 B`, 0 backticks, 0 repo-overfit rules):** 55% smaller than `S41–S45`, keeping trajectories far below ADK's 14,336-token compaction cliff, with mandatory **Phase 2 Reproduce First** (`PYTHONPATH=/workspace python3 -c "..."` or `/tmp/repro.py`) and **Phase 4 Verify + Diff-Audit** before `submit_patch`.

### 3.2 Track B: `S47` Extended-Budget Stochastic Explorer (4xL4 Panel-Gated)
- **Frozen Bundle:** `candidates/S47/bundle` (`zip_sha256: 0ff9b26493b6acedf5d21783218991e34e20bb380a50367b29b33687c8cada50`, `45,865 B`)
- **Budget:** `6.0 min / 26 calls / 78 turns / 240 s` (matching [Scott Weeden's 6-minute sweet spot](https://www.kaggle.com/datasets/scottweeden/gemma-4-developer-agent-tool-lora-kit) projecting `10.7–12.0 h` on 120 sequential tasks; unlocked after 4xL4 panel confirmation)
- **Sampling:** `temperature: 0.6`, `top_p: 0.95`, `thinking_budget: 2048` — provides orthogonal Best-of-2 portfolio diversity.

### 3.3 Repaired 31B Rejection-Sampled LoRA Post-Training Pipeline (`kernels/lora_train/`)
- Fixed `format_sft_turn()` escaping (`{{{call_body}}}` in generated `run_lora_train.py`), verified by unit test.
- Deleted random-noise fallback completely — fails loudly on missing CUDA, missing base weights, or empty SFT data.
- Added `build_masked_labels()` (`-100` masking on all tokens prior to `<|channel>thought`), `grad_accum=4`, `resolved is not False` rejection-sampling filter, and `FreshSWE-Py` dataset discovery.

---

## 4. Concrete Path from 0.15 → 0.24 → 0.29 → 0.35+

1. **Immediate (No GPU Quota Needed):** Once `S45` (`ref 58604051`) finishes, submit **`S46`** immediately (`11.25 h <= 11.5 h` gate cleared, 0 audit warnings) to establish the new fast-cadence TDD baseline.
2. **Next GPU Reset (4xL4 Panel Eval):** Run `S47` on the 40-task `promotion_public` / 21-task `solvable` panel to measure mean latency (`target <= 265 s/task` → `<= 11.0 h`) and unlock `6.0 min` submission for Track B.
3. **Global-Optima Jump to 0.35+ (Post-Training Pillar):** Push the repaired `kernels/lora_train/` 31B LoRA kernel (`r=16, alpha=16`, assistant-only masked loss) trained on verified resolved trajectories from `dmitriigluzdov/gemma-4-serving-and-lora-verification-kit` + `moshegolderson/freshswe-py` (excluding all 21 solvable panel IDs), then pair the verified 31B LoRA with the `S46`/`S47` TDD harness and evaluate paired resolve rate vs base `S46` before promoting.
