# What else can still be done

Date: 2026-11-29, 08:00 UTC. This note sits on top of [`2026-11-29_top10_plan.md`](2026-11-29_top10_plan.md). It answers one question: after that plan, is there another change that can put this team in the top ten?

No. The public top ten needs 15 of 58 tasks. No team among 7,048 has scored 15, and 19 teams are tied at 14. The changes that public notebooks still recommend (a new prompt, graph tools, a sub-agent, a LoRA, copying a notebook titled 0.24) have been measured, and they move a score by less than the noise of resubmitting the same files. The only unfinished action that can still raise the expected number of tasks is the one already in the plan: a longer per-task cap, and only after a timing panel shows the 120-task run fits in 12 hours.

## What the 0.24 notebooks actually show

Four public notebooks read on 2026-11-29, after the plan was written:

| Notebook | What it measured |
|---|---|
| [One Bundle, Three Outcomes](https://www.kaggle.com/code/alexust/one-bundle-three-outcomes-0-24-0-17-no-score) | The bundle titled LB 0.24, submitted byte for byte, exceeded the 12-hour limit and scored nothing. The same bytes have drawn 0.24, 0.17, and no score. A 40-call, 8-minute variant also exceeded the limit. The same bundle with the cap cut to 7 minutes finished and scored 0.15 (one draw). |
| [The 0.24 config is below median](https://www.kaggle.com/code/coltondowning/the-0-24-config-is-below-median) | In one author's published run library, the only config that drew 0.24 solves fewer local tasks than six of their other configs, which drew 0.15 to 0.17. Across 141 scored public versions of one file set, the run-to-run standard deviation is about 1.56 tasks. Submission count is the strongest visible correlate of a high public draw. |
| [Same Bytes, Two Scores](https://www.kaggle.com/code/lucifer19/same-bytes-two-scores-gemma-4-agent-lab) | One team's 0.24 recipe scored 0.12 for them. Their 40-call run scored 0.17. A 40-call run with a 60-second verifier exceeded the runtime. |
| [What Took LB 0.12 to 0.24](https://www.kaggle.com/code/hitarthjain0/gemma-4-agent-what-took-lb-0-12-0-24) | A 129-task ablation: turning thinking off halved the solved count; hiding thought summaries cost 16 tasks; cutting the tool budget from 50 calls to 25 cost 14 tasks. Temperature, top-p, and thinking budget moved results by 0 to 3 tasks. An analyzer sub-agent gained 1 task. All 21 graph-tool searches in that run returned nothing. |

Two consequences for this repository:

- Copying a 0.24 notebook spends a slot on a file set whose other draws are 0.12 to 0.17, and whose 8-minute form sometimes returns no score.
- An 8-minute, 28-call bundle sits on the 12-hour line. `S61` (8.0 minutes, 28 calls, the `S49` files) must not be submitted until its timing panel projects 11.0 hours or less. If that panel says it does not fit, the next bundle is 7.0 minutes, which is the cap that finished in the measurement above. A 6.0 minute bundle (`S49`) already finished and scored 11 tasks.

## What not to build

| Idea | Why it does not get a slot |
|---|---|
| Prompt rewrite, new inner loop, fast-exit wording | Twelve 5.0 minute bundles here scored 6 to 9 tasks. Public one-line prompt changes land in the same band as the file set they were applied to. |
| Graph tools, analyzer sub-agent | Measured at zero useful searches, and +1 task, which is inside one resubmit of noise. |
| 31B or E4B LoRA | Held-out runs in a public write-up solved fewer tasks than the base model and often submitted nothing. This repository's own adapter trials lost throughput. |
| Thinking budget 1024, 3072, or 4096 | The 129-task ablation puts this inside 0 to 3 tasks. `S57` at 3072 tokens solved one fewer panel task than `S49` at 2048. |
| 40 tool calls | The same ablation says a higher call cap helps, and two public 40-call submissions exceeded 12 hours. The call cap stays at 28. |
| Temperature 0.2 instead of 0.6 | `S54` and `S58` kept 0.6 and the 5.0 minute cap and scored 8 and 9. The temperature did not carry `S49`'s 11. |
| A second copy of `S49` under a new tag | `tests/test_candidates.py` rejects two candidates with the same zip hash. A second draw uses `harness.submit --tag S49` again. |

## Chance, using the measured spread

Public resubmits of one file set spread by about 1.56 tasks (standard deviation), which is narrower than independent tasks would be. With that spread, the chance a single draw reaches 14 tasks is about 6% if the bundle's true mean is 11, and about 1% if the mean stays at 7.7. Reaching 15, which is what rank 10 requires while 19 teams sit on 14, is about 1% at a mean of 11. Four more draws do not turn that into a plan. The teams at 14 have a median of 25 submissions; this team has 13, and 4 slots remain.

## The three actions left

1. **Run the `S61` timing panel.** It is frozen (`candidates/S61`, zip `faabad3664a1`) and has not started. Kaggle refused the push at 07:41 and again at 07:56 UTC with "Maximum batch GPU session count of 2 reached". Two kernels from other projects were running: `casmi26-jestr-isomer-train` (since 03:37 UTC) and `casmi26-0-511-verbatim-port` (since 07:52 UTC). A retry is running and stops at 19:30 UTC. The earlier retry process exited after one attempt; this one replaces it. GPU quota is not the limit (25.2 of 30 hours remain).
2. **Use today's slot on a measured bundle.** If the panel projects 11.0 hours or less, submit `S61` with that summary. If it does not, build the 7.0 minute variant and panel that before submitting it. If no panel result exists by about 20:00 UTC, resubmit `S49` with `results/kaggle_eval_S49/agent_eval/summary.json`. Do not submit `S61` without a summary: its worst case is 17.25 hours, and the public 8-minute bundle has already produced a no-score timeout.
3. **Select by the mean of the long-cap draws, before the deadline.** The two selected submissions should be the strongest runs at 6.0 minutes or longer. A single 0.24 would be the lucky draw, and the private half does not repeat it. Kaggle breaks equal public scores by earlier submission time, so an older run at the same score outranks a newer one.

Commands for action 2, unchanged from the plan:

```bash
uv run python -m harness.pipeline --current S61
uv run python -m harness.guard --summary build/kernel_S61/agent_eval/summary.json
uv run python -m harness.submit --tag S61 \
  --measured-summary build/kernel_S61/agent_eval/summary.json \
  --hypothesis "S49 files at 8.0 min / 28 calls; timing gated on public_sound n=24"
```

Fallback that needs no new panel:

```bash
uv run python -m harness.submit --tag S49 \
  --measured-summary results/kaggle_eval_S49/agent_eval/summary.json \
  --hypothesis "S49 unchanged, second draw"
```

Today's competition slot is still open. The latest scored submission is `S58` at 0.15 on 2026-11-27. Nothing has been submitted from this note.
