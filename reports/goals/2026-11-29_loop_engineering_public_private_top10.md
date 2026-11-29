# Loop engineering: public top 10 and private top 10

**Date:** 2026-11-29  
**Verifier:** `uv run python -m harness.loop_engineering` on `submission`, `submission-s2`, `submission-e4b`, and `candidates/S49/bundle`  
**Scores:** `runs.csv`  
**Split:** `configs/competition.json` — 58 public tasks, 58 private tasks, 12.0 h, resolution rate  
**Deadline:** 2026-12-02 23:59 UTC

Kaggle keeps the better private score of the two submissions you select. The public board is how you decide what is working before that choice. One slot should be the best measured policy. The other slot should be the one change that can solve tasks that policy missed. Sending two copies of an unscored idea does neither.

## 1. What the loop verifier actually returned

Inner loops L1–L4, the v9 private-generalization checks, v13, and v15 are true on every bundle below. `all_loops_verified` is true on all four. v17 and v21 are extra checks. They are not part of `all_loops_verified`.

| Check | `submission` (public bundle) | `submission-s2` (current private bundle) | `candidates/S49/bundle` (scored 0.18) |
| --- | --- | --- | --- |
| L1 fault window, overload filter, SOURCE OF #1 | true | true | true |
| L2 undefined-name, oscillation, one-line fuzzy | true | true | true |
| L3 failure-frame helper present | true | true | true |
| L4 finalize smoke helper and empty-patch hint | true | true | true |
| v9 property merge, constants, PEP 695 | true | true | true |
| v13 pass-through, dotted call, regex group | true | true | true |
| v15 sync/async sibling, `__all__`, scratch regex | true | true | true |
| v17 scratch guard, traceback compress, companion, recap, outdated-test rule | true | true | **false** |
| v21 `test_run.py`, test-delta, clean-candidate checkpoint, `top_k: 64` | true | true | **false** |
| Public score in `runs.csv` | not submitted | not submitted | **0.18** |

`submission-e4b` matches the live 31B bundles on every loop flag. It is the small-model bonus entry, not a private-board final.

The same command prints this projection for every bundle, including S49 and the bundles that later scored 0.13:

- `projected_single_public_lb`: **0.26**
- `projected_dual_final_union_lb`: **0.29**
- `exceeds_top10_threshold`: **true**
- `track_a_candidate`: S56
- `track_b_candidate`: S57

Those numbers are not a forecast. `project_leaderboard_from_panel` sets `expected_public_tasks = round(9 + 6.0, 1)` and `expected_private_union_score` from that plus 2, then divides by 58. The bundle path is ignored. S56 and S57 are hardcoded. The `private_tasks=62` argument is unused. `configs/competition.json` says the private split is 58 tasks. A test asserts `exceeds_top10_threshold is True`, so the printer is locked to this arithmetic. Do not use 0.26 or 0.29 to choose a submission.

S49 fails v17 and v21 and is the best completed public score. S54 passes the later loops, used call-2 editing and a 5.0 minute cap, and scored 0.13. Closing another inner loop in code has not, by itself, moved the board.

## 2. Measured record the two slots have to beat

| Run | Public | Policy |
| --- | ---: | --- |
| S1 | 0.15 | T=0.2, 5 min, lean tools |
| S15–S48 | 0.10–0.13 | Auto-smoke, longer prompts, T=0.2 to T=0.3 |
| **S49** | **0.18 (11/58)** | **T=0.6, thinking 2048, 6.0 min, 26 calls, 240 s command timeout** |
| S54 | 0.13 | T=0.6, 5.0 min, edit on call 2 |
| S58 | pending in `runs.csv` | 5.0 min envelope |

Top 10 on the historical public board starts at **0.24 (14/58)**. The measured gap is three tasks. A local panel of 18/21 does not convert to 0.24: S1 was 16/21 locally and 9/58 in public. S49 was 18/21 locally and 11/58 in public.

S49’s three panel misses, from the 2026-11-25 trace notes:

| Task | What the trace did | Loop that was open |
| --- | --- | --- |
| `fastapi_14616` | 369.6 s, 26 calls, 2,087-byte patch that contained `check_field.py` and `repro.py` and no source edit. S1 had solved it in 217 s. | Reproduce-into-a-scratch-file. Finalize never ran, so scratch was what `submit_patch` uploaded. |
| `rich_3506` | Still failing near 365 s on the later 6.0 minute panel | Per-task cap. Emergency flush on a 5.0 minute bundle is 210 s. S49’s mean solve time was 217 s, and this task wanted about 365 s. |
| `rich_3521` | Correctness failure near 5.5–6.0 minutes | Same cap, plus a wrong edit that was not rolled back to a clean candidate |

## 3. The two submissions to select

### Public slot — next submission of `submission/`

This is the public attempt. It is the live Track A bundle.

| Knob | Value | Why this value |
| --- | --- | --- |
| Sampling | T=0.60, top_p=0.95, top_k=64, thinking budget 2048 | Same family as S49, the only completed run above 0.15 |
| Budget | 5.0 min, 28 calls, 80 turns, 240 s | Passes the 11.25 h worst-case gate with no new panel |
| Prompt | One `python3 -c` check, no scratch file, no edit on call 2, first edit by call 8, then `test_run.py`, then `finalize.py` | Closes the `fastapi_14616` scratch spiral without going back to call-2 blind edits |
| Loops on disk | L1–L4, v9, v13, v15, v17, v21 all true | S49 did not have v17 or v21 |

Honest public range: **0.18 if the shorter cap cancels the scratch fix; about 0.19–0.21 if one scratch-class task comes back.** Three extra tasks, which is what 0.24 needs, is not supported by any completed run. Submit this bundle once. If the public score is not above 0.18, stop changing the prompt.

### Private slot — keep S49 selected (ref 58762101)

This is the private attempt. It is already scored. Do not rebuild it.

| Knob | Value |
| --- | --- |
| Sampling | T=0.6, top_p=0.95, thinking budget 2048, no `top_k` key |
| Budget | **6.0 min**, 26 calls, 78 turns, 240 s |
| Panel | 18/21, mean 217.2 s, projected **8.49 h** |
| Public score | **0.18** |
| Loops | L1–L4 and v9/v13/v15 true. v17 and v21 false |

The private split is the other 58 tasks from the same pool. The best measured policy is the best prior for that split. The 6.0 minute cap is also the only scored setting whose flush (270 s) sits after S49’s mean solve time. `rich_3506` and `rich_3521` are cap problems. A 5.0 minute bundle flushes at 210 s and cannot be the private specialist for those tasks.

`submission-s2` (portfolio Track B, candidate S60) is the wrong private final. Its loops match `submission/` exactly. The only difference is sampling: **T=0.35, thinking budget 1536**. That is the cold side of the board. S48 at T=0.2 scored 0.12. S57 at T=0.3 lost a panel task against S49. A colder copy of the same agent fails a subset of the tasks S49 already solves, so the max of the two private scores stays at S49 and the second slot buys nothing.

## 4. What else can still add tasks

These are the outer loops the verifier does not score.

1. **Select S49 and submit `submission/` once.** That is the whole dual selection. S49 protects the private score. `submission/` is the public upside aimed at scratch-only patches.
2. **Do not treat a green `all_loops_verified` as a higher score.** S49 is missing v17 and v21 and won. S54 has them and scored 0.13.
3. **Loop L6 is implemented and not in the prompt.** `finalize.py` writes `best.diff` and, on a later error, prints `ROLLBACK AVAILABLE`. `submission/prompts/system.md` never tells the model to apply that diff. The prompt is 4381 characters, under the 4800 cap, so one sentence fits after the next public score comes back. Do not add it before this submission is scored. The sentence, when you do add it: if `test_run.py` reports new regressions and finalize prints `ROLLBACK AVAILABLE`, restore `.git/swe/candidates/best.diff` before any further edit.
4. **`submit_patch` does not prune.** Scratch deletion runs inside `edit.py`, `localize.py`, `test_run.py`, and `finalize.py`. A timeout that never reaches finalize still uploads scratch, which is what `fastapi_14616` did. The current prompt forbids `>`, `>>`, and `tee` into a `.py` file, and finalize deletes paths that match `SCRATCH` when it does run. That is the close available inside the 5.0 minute gate.
5. **Auto-smoke stays off.** L3 and L4 helpers run only when `SWE_ENABLE_AUTO_SMOKE=1`. The runs that turned smoke on scored 0.10–0.13, and a smoke check can pass against the installed wheel.
6. **A second unscored hedge, if you still have a slot after `submission/` returns, uses a hotter temperature, not 0.35.** T=0.85 to 1.0 with this same prompt can miss different tasks. It needs a solvable-panel projection at or under 11.0 h before submit. There is no scored run at that temperature.
7. **Leave the 31B LoRA off.** The pending-task note already records a throughput drop on W4A16. A slower agent makes `rich_3506` worse.
8. **Leave thinking budget at 2048.** S57 at 3072 lost time on `fastapi_14616` and `rich_3506`.

## 5. Order of operations before 2026-12-02

1. In the Kaggle UI, select **S49 / ref 58762101** as one of the two finals. That is the private slot and the score floor.
2. Submit **`submission/`** once, with the reproduce-once prompt already on `main`. That is the public slot.
3. When that public score lands, select it as the second final only if it is at or above 0.18. If it is below 0.18, keep S49 and choose the next-best completed run at or above 0.15 (S1) rather than S54 or an unscored T=0.35 bundle.
4. Do not dispatch S60, a LoRA, auto-smoke, or another prompt rewrite in the remaining slots unless step 2 beats 0.18 and a panel says the next change solves a named miss (`fastapi_14616`, `rich_3506`, or `rich_3521`).
