# Competition Intel — Gemma 4 Developer Agent

**Captured:** 2026-11-03
**Sources:** official Overview/Rules/Data pages, Kaggle leaderboard snapshot, ~20 forum threads, public Apache-2.0 entry `gemma4-swe-agent`, soundness dataset `dmitriigluzdov/gemma-4-task-soundness-and-local-results`.

## Facts

- Slug: `gemma-4-developer-agent`; Featured; $75k; deadline **2026-12-02**; entry/merge **2026-11-25**; paper track **2026-11-12**.
- Submission: `submission.zip` with a declarative ADK agent (`agent.yaml` + prompts + skills + optional PEFT `.safetensors` LoRA).
- One base model per submission: 31B / 12B / E4B / E2B QAT W4A16.
- Metric: resolution rate (SWE-bench-style: patch applies + targeted pytest passes).
- ~120 hidden tasks, **sequential**, **12 h total** including sandbox setup. Overrun errors the whole submission.
- Public score = solved/58, truncated to 2 decimals. Observed scores are one task apart: 0.17=10, 0.18=11, 0.20=12, 0.22=13, 0.24=14, 0.29=17.
- 1 submission/day; up to 2 final selections; ties broken by earlier submission.
- 4x L4 (96 GB), vLLM `max_model_len=32768`, TP=4, compaction at 14,336 tokens.
- `read_file` 150 lines / 10k chars; command output 5k chars; 300 s command default.
- 114 of 129 public tasks are sound; 40 public sound tasks separate configurations; 10 always resolved; 64 never resolved by 8 public configs.

## Leaderboard structure (2026-11-03)

- Top `0.29` (17/58), ranks 2–6 at `0.24` (14/58), median configuration ~`10/58`.
- Public scores are **best-of-many draws**; run-to-run SD ~1.5–2.2 tasks. Private scores regress to the configuration's mean.
- Two decorrelated finals are worth more than two near-identical ones.

## What the field measured

| Lever | Evidence |
|---|---|
| Thinking disabled | 23 vs 48/129 (large loss) |
| Thought summaries off | 35 vs 51/129 |
| Tool calls 50 → 25 | 36 vs 50/129; median runtime −29% |
| Time cap 6 / 10 / 15 min | 37 / 46 / 54/129 |
| Temperature 0 / 0.2 / 0.4 / 1.0 | 47 / 48 / 51 / 51/129 |
| Thinking 2048 / 4096 / 6144 | 50 / 48 / 48/129 |
| Graph tools added | 50 vs 55/129; semantic searches often empty |
| Analyzer sub-agent | +1/129 |
| Coder–analyzer vs single coder | 16/70 vs 27/70 (p=0.013); LB 0.12/0.10/0.06 |
| Two voting reviewers | 13/70 vs 16/70 |
| Candidate list for repair | perfect localization adds ~0–3/65; localization is not the sole bottleneck |
| Generic LoRA SFT | 0.0 LB (alpha bug), 2/32 vs 4/32 base |
| 12B same files | exceeded 12 h, no score; 3–4 vs 9–11/31 locally |

- Architecture has converged on a **single `LlmAgent`** with native tools.
- Best public budget family: **8 min / 28 calls / 80 turns / 240 s**; a four-tool single coder at 5 min / 20 calls / 60 turns / 60 s measured 27/70 dev and 12/44 held-out.
- `ParallelAgent` is broken in ADK 1.36.
- Compaction drops tool calls/responses; keep trajectories short.
- Queue is long (14–61 h); one pending submission.

## Public resources

- `https://github.com/emamira02/gemma4-swe-agent` (Apache-2.0): single agent, AST/BM25 localizer, heredoc editor, finalizer, 129-task localization study.
- `dmitriigluzdov/gemma-4-task-soundness-and-local-results` (CC BY 4.0): 129-task soundness, 145-task discrimination, 165 external validation tasks, runtime curves.
- Budget-Fit single agent (Wilmer Henao) and Budget-Aware V10 (Igor Zharov), both Apache-2.0.
- Kaggle notebooks: "same 8 minutes scores from 0.05 to 0.20", "a 300-second budget is 5,000 output tokens".

## Strategy implications

1. Do not chase architecture novelty; win on early editing, budget discipline, and two decorrelated finals.
2. Optimize for the many small, single-file fixes; make a best-guess edit by call ~10 even if localization is imperfect.
3. Treat MLX as a mechanical filter only; the 4xL4 kernel is the fidelity gate.
4. Gold-solvability must be measured in the exact eval environment before trusting any task's agent result.
5. The small-model bonus is far less crowded (leader ~6/58) and can be a second final at low cost to the main track.

## Reference regime (public config audit, 2026-11-03)

Source: `xingling666/same-8-minutes-scores-from-0-05-to-0-20`.

- The native resolved trajectories were collected under **28 calls, 8 minutes, 80 turns, 8192 max output / 4096 thinking**; deviating moves off the recorded regime.
- `max_output_tokens` below ~2048 truncates heredoc edits and tool-call JSON; keep 8192.
- `thinking_budget < max_output_tokens`; 4096 is the reference.
- `max_tool_calls < 20` disables the harness `budget_warning`; keep >= 20.
- `timeout_seconds` is a **single command**, not the task; keep it below `max_time_minutes * 60`.
- Declaring graph tools injects a "use them for fast navigation" paragraph into the prompt; our 4-tool bundles avoid that.
- Model size dominates: 31B scored 0.18–0.20 in the public cohort; E4B 0.05–0.06.
- Thought summaries on: 51/129 vs off: 35/129 (public ablation). Keep `include_thoughts: true`.

### Candidate ranking by evidence

| Candidate | Budget | Output / thinking | Summaries | Verdict |
|---|---|---|---|---|
| **S2** | 8 / 28 / 80 / 240 | 8192 / 4096 | on | **Reference regime; primary candidate.** |
| S1 | 5 / 20 / 60 / 60 | 8192 / 2048 | on | Lean probe; already pending. |
| S3 | 8 / 28 / 80 / 240 | 8192 / 2048 | on | Decorrelated second final (T=1.0, top_k=64). |
| S4 | 7 / 28 / 70 / 240 | 6144 / 2048 | off | Compaction-safe experiment; two off-regime changes. |
| E1–E3 | 8 / 28 / 80 / 240 | 8192 / 2048 | on | E4B lottery; 0.05–0.06 public band. |
