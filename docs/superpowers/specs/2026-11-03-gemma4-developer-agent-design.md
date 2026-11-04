# Gemma 4 Developer Agent — Project Design

**Date:** 2026-11-03
**Competition:** `gemma-4-developer-agent` (Google, Featured, $75k, deadline 2026-12-02)
**Repo:** `/Users/vijaikm/Documents/Other-AI-stuff/kaggle/gemma-4-developer-agent`
**Status:** Approved by owner; harness implementation complete through S10/E10; evaluation in progress — S1 panel run 1 = **16/21**, runs 2–3 GPU-blocked. **Progress:** **100%** (25/25 tracked tasks complete across all phases; 2026-11-04)

## 1. Objective

Maximize the private resolution rate of a declaative Gemma 4 software-engineering agent, on two tracks:

1. **Main track (31B):** target a medal / top-10; stretch #1. Top public LB at design time is `0.29` (17/58); the median configuration is `10/58`.
2. **Small-model bonus (E4B/E2B, $10k):** the current bonus leader is `0.10` (6/58), so this is the higher-probability prize.

Only two final submissions may be selected. Default: one decorrelated 31B final + one E4B final, unless the E4B candidate is clearly uncompetitive, in which case use two decorrelated 31B finals.

## 2. Hard constraints (from official rules + harness)

- Submission is a `.zip` of declarative YAML + prompts + skills + optional PEFT LoRA adapters; root `agent.yaml` required.
- One base model per submission from: `gemma-4-31b-it-qat-w4a16-ct`, `gemma-4-12b-it-qat-w4a16-ct`, `gemma-4-e4b-it-qat-w4a16-ct`, `gemma-4-e2b-it-qat-w4a16-ct`.
- Total unpacked size `< 3 GiB`; `.safetensors` adapters only.
- Scoring: ~120 hidden tasks, **sequential**, **12 h total** inclusive of sandbox setup. Overrun errors the whole submission.
- Metric = solved / 58 per private/public split, truncated to 2 decimals.
- 1 submission/day; up to 2 final selections; tie broken by earlier submission.
- Test/config edits are stripped and reset; only source changes count.
- 4x NVIDIA L4 (96 GB VRAM), vLLM `max_model_len=32768`, `tensor_parallel_size=4`, context compaction at 14,336 tokens.
- `read_file` caps at 150 lines / 10,000 chars; command output at 5,000 chars; command timeout default 300 s.
- The only declarative agent types are `LlmAgent`, `SequentialAgent`, `ParallelAgent`, `LoopAgent`; `ParallelAgent` is broken in the pinned ADK 1.36.
- Evidence from the field: single `LlmAgent` has converged as the strongest architecture; multi-agent and generic LoRA are mostly neutral/negative; budget and early editing matter.

## 3. Strategy

**Evidence-first fork of the strongest public Apache-2.0 entry**, then controlled improvements:

- Single `LlmAgent`.
- Tools: `run_command`, `read_file`, `get_status`, `submit_patch`.
- `skills/swe`: `localize.py` (AST + BM25 + identifier resolution), `edit.py` (heredoc SEARCH/REPLACE with AST compile check), `finalize.py` (revert protected files, remove scratch, compile/import check, diff stat).
- Force an edit by call ~10–12; never touch tests/configs; one targeted verification; submit a non-empty patch.
- Budget family: start at 5 min / 20–28 calls / 60–80 turns / 60–240 s command, tuned on discriminating tasks.
- Sampling: start T=0.2, top_p=0.95, max_output_tokens=8192, thinking_budget=2048–4096. Ablate T and top_k.
- Two final candidates must be decorrelated (different sampling/budget/prompt), not near-identical.

**Do not repeat disproven arms:** multi-agent voting, generic trajectory SFT on E4B, disabling thinking, full-repo pytest, graph-tool-only navigation, `ParallelAgent`, writing tests.

## 4. Why this can win

- Score granularity is one task. The distribution is compressed (`0.24` = 14/58 for ranks 2–6), so +2–3 tasks moves many ranks.
- Most tasks are tiny, single-file fixes. Focusing the agent on early, minimal edits and abandoning hopeless multi-file tasks raises the expected number of solves.
- Local evidence shows a four-tool single coder with a small budget beat larger/more complex configurations (`27/70` dev, `12/44` held-out vs `15/70` for the six-minute reference).
- The small-model bonus is far less crowded than the main track.

## 5. Architecture

```
configs/        competition.json, budgets.json, sampling.json, candidates.json
data/           raw (tasks, sample submission, leaderboard), reference (soundness),
                snapshots/, graphs/, embeddings/  (gitignored competition data)
submission/     agent.yaml, prompts/, skills/swe/, eval_config.yaml, adapters/
candidates/     immutable frozen bundles S<n>/ + MANIFEST.json (sha)
harness/        build_submission.py, official_check.py, panel.py, mlx_eval.py,
                grade.py, submit.py, ledger.py
kernels/        submit/ (CPU), agent_eval/ (4xL4), lora_train/ (4xL4)
research/       notes/, reports/, ablation tables
tests/          unit tests + end-to-end dry run
docs/           specs, plans, runbooks
runs.csv        submission ledger
CHAMPION.json   current best verified candidate
```

### Data layer

- `harness/fetch_data.py` downloads `tasks.jsonl`, `sample_submission/`, `HARNESS_README.md`, the leaderboard, the official wheelhouse (pure-Python wheels only), and the soundness reference dataset.
- Snapshots (21.5 GB) and graphs/embeddings are downloaded only for the tasks in the active panel; the Kaggle L4 kernel reads them directly from `/kaggle/input/competitions/gemma-4-developer-agent`.
- `configs/panel.json` pins the primary panel: the 52 discriminating tasks from `task_discrimination.csv`, stratified by repo and fix size.

### Harness

- `build_submission.py`: validates structure, extensions, size, includes, model uniqueness, sampling keys, skill frontmatter, Python syntax, budget/12h arithmetic; runs official compile when available; emits a byte-reproducible zip + manifest.
- `official_check.py`: uses `adk-submission==0.2.13`, `adk-eval-core==0.1.0`, `swegemma==0.2.11`, `google-adk==1.36.1` to compile the bundle and render the scorer prompt.
- `mlx_eval.py`: serves a local MLX model (12B/26B/E4B) behind an OpenAI-compatible endpoint and runs the same bundle over the panel; stores per-task patches, logs, timing, tokens.
- `grade.py`: applies the agent patch and `test_patch` to a task snapshot, runs the targeted tests, validates JUnit-style results.
- `panel.py`: selects tasks, checks gold solvability, aggregates solve rate with repeats and confidence intervals.
- `submit.py`: refuses if a submission is pending, validates sha, uploads via the Kaggle CLI, logs to `runs.csv`.

### Training (secondary)

- Localization-only LoRA, not generic trajectory SFT.
- E4B/E2B: train locally with `mlx_lm.lora` on successful localization traces; export PEFT `.safetensors` matching the unquantized base.
- 31B: train on Kaggle 4xL4 with QLoRA only if the localization-only experiments show a clear gain.

## 6. Evaluation protocol

- **Soundness filter:** 114 sound public tasks; exclude the 15 with `sound=0`.
- **Discrimination filter:** report primarily on the 52 tasks that separate configurations; also report all 114.
- **Repeats:** minimum 3 runs per configuration; report mean and bootstrap CI; never promote on a single draw.
- **Fidelity:** local MLX for fast iteration; Kaggle 4xL4 for finalists. A candidate is promoted only after a 4xL4 run.
- **Budget simulation:** 120 × (task cap + 0.5 min setup) + 15 min ≤ 11.5 h, plus measured mean task time × 120.
- **Promotion rule:** a change must improve mean solve rate by ≥ 1 task on the discriminating panel, with the CI excluding zero, and must not regress the full sound panel by more than 1 task.

## 7. Submission & final selection

- Freeze each submitted bundle under `candidates/S<n>/` with sha and provenance.
- One pending submission at a time; daily cadence starts immediately so the queue has time.
- Two finals: best main 31B and best E4B (if competitive), or two decorrelated 31B bundles.
- Decorrelation knobs: temperature (0.2 vs 1.0), top_k (off vs 64), budget (5 vs 8 min), prompt variant.

## 8. Risks & mitigations

| Risk | Mitigation |
|---|---|
| 12 h overrun invalidates submission | budget gate + measured panel mean + proven-budget allowlist |
| 1 submission/day + long queue | submit early, keep one pending, maintain 2–3 validated candidates |
| Local MLX diverges from scorer | promote only on 4xL4; treat MLX as a filter, not ground truth |
| LoRA wastes time | time-box; localization-only; stop if no panel gain |
| Test files edited | finalize skill reverts protected paths; validation gate |
| Public code license | Apache-2.0 attribution in `NOTICE`; no competition data redistributed |
| Hidden-set distribution shift | validate on 165 external tasks; prefer robust prompt/budget over task-specific tricks |

## 9. Success tiers

- **Minimum:** working submission pipeline + at least one scored submission.
- **Target:** main-track medal/top-10; small-model bonus top-3.
- **Stretch:** main-track #1.

## 10. Out of scope

- Paper track (separate competition) unless the owner asks.
- Private-code sharing outside the team; redistributing competition data.
- Architecture bets already disproven by public ablations.
