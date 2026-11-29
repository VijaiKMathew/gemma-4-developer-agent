# Score plateau review — 2026-11-29

Source of measured scores: `runs.csv`. Public rate is resolved tasks / 58.

## What the leaderboard actually did

| Run | Public score | Solved / 58 | What changed |
| --- | ---: | ---: | --- |
| S1 | 0.15 | 9 | Lean baseline, T=0.2, 5 min / 20 calls |
| S15 | 0.12 | 7 | Auto-smoke and reverse-caller indexing |
| S24 | 0.10 | 6 | Unweighted fusion diluted the lexical ranker |
| S28, S31 | 0.13 | 8 | Localization repairs, still under S1 |
| S33, S41, S43, S48 | 0.12 | 7 | Longer prompts, more tools, T=0.2 |
| S45 | 0.10 | 6 | Lean 20-call budget |
| **S49** | **0.18** | **11** | T=0.6, thinking budget 2048, **6.0 min**, reproduce before edit |
| S54 | 0.13 | 8 | Same T=0.6, **5.0 min**, edit on call 2, no reproduction |
| S58 | pending in `runs.csv` | — | Still the 5.0 min envelope |

One completed run moved the score up. The next completed run gave that gain back. Runs from 0.10 to 0.15 sit inside about two tasks. A single 0.12 versus 0.13 is not evidence. The 0.12 to 0.18 jump, followed by 0.18 to 0.13 when the workflow and the cap both changed, is the pattern that repeats.

S49's own `eval_config.yaml` sets `timeout_seconds: 240`, not 300. Later write-ups that blame a 300s to 240s cut are wrong. The measured differences versus S54 are the per-task cap (6.0 vs 5.0 minutes) and the prompt (reproduce first vs edit on call 2).

## Code review

### Critical: the live prompt implements the run that scored 0.13

`submission/prompts/system.md` told the model to edit on call 2 and to skip reproduction. That is the S54 policy. S49's prompt did the opposite: observe the failure, then edit.

The 31B prompt now requires one `python3 -c` check before the first edit, forbids an edit on call 2, and requires the first edit by call 8. The 5.0 minute cap is unchanged. `harness/guard.py` prices 5.0 minutes at 11.25h worst case and 6.0 minutes at 13.25h. The submit gate rejects 13.25h unless a measured panel projects at or under 11.0h. S49's panel mean was 217.2s, which projects to 8.49h, so a 6.0 minute cap is safe only with a new measurement of the bundle you actually submit.

### Critical: emergency flush now fires before S49's mean solve time

`localize.py` sets the flush threshold to `max_time_minutes * 60 - 90`. At 6.0 minutes that is 270s. At 5.0 minutes it is 210s. S49's mean agent time was 217s, so the 5.0 minute bundle tells the model to submit before the winning run had typically finished. `edit.py` falls back to `EMERGENCY_FLUSH_S = 210.0` when `flush_s` is missing. The 90s lead is left in place because `finalize.py` import checks can take up to 30s and the task is killed at the cap. Moving the lead without a panel would trade one cutoff for another.

### High: portfolio numbers were not measurements

`configs/submission_portfolio.json` listed an expected public score of 0.241 for bundles that have no public score. That number is 14/58, the old top-10 cutoff, not a result. The file now lists 0.18, which is the measured champion. `harness/dual_select.py` used to overwrite that JSON on every run from an in-code stub that dropped `top_k` and `thinking_budget` and named S50. It now prints the JSON and refuses `--save`.

### High: scratch deletion matches real module names

`SCRATCH` in `edit.py`, `localize.py`, `test_run.py`, and `finalize.py` treats an untracked `template.py` as scratch because `temp\w*` matches `template`. The editor refuses to create that file, then prune would delete it if it appeared as untracked. Tracked project files are not deleted. This blocks a new module whose name matches `temp*`, `debug*`, `verify*`, or `*_bug*`. It did not by itself explain the 0.18 to 0.13 drop. Narrowing it needs a test that `template.py` survives and that `repro.py` still does not.

### Security and shell

Script subprocesses use argument lists. There is no `shell=True` and no `os.system` in the submission scripts. `import {mod}` runs only after every path part passes `str.isidentifier()`. The model already has `run_command` inside the task sandbox, so that import is not a new trust boundary. Auto-smoke stays off unless `SWE_ENABLE_AUTO_SMOKE=1`. Leaving it off is required: earlier runs that turned it on scored 0.10 to 0.13, and a smoke check against the installed wheel can report a pass on code that was not edited.

### Prompt contract

The 31B prompt stays under 4800 characters, contains no backtick character, and still pins `{problem_description}` and `{hints?}`. The E4B prompt stays under 3200 characters and still contains no square brackets. Sampling is unchanged: T=0.60, top_p=0.95, top_k=64, thinking budget 2048. That sampling is the part of S49 that should stay.

## What reaches top 10, and what does not

Top 10 on the public board has historically started at 0.24, which is 14/58. The measured champion is 11/58. The gap is three tasks. Localization is already 21/21 and 25/25 File@1, so another ranker rewrite is not the missing piece. The missing piece is three hidden tasks that the current policy fails and S49's policy, or a longer cap with the same policy, can pass.

Do this with the remaining slots:

1. Keep S49 selected for the final. It is the best completed public score.
2. Submit the reproduce-before-edit prompt at the current 5.0 minute cap once, and stop if it does not beat 0.18. Another prompt rewrite without a score is how S15 through S48 stayed flat.
3. If that run ties S49, the only lever with a measured gain left is the 6.0 minute cap. Build it, run the solvable panel, and submit only if projected hours are at or under 11.0. Do not submit 6.0 minutes on the worst-case gate alone.
4. Do not turn auto-smoke back on. Do not add a second model, a LoRA, or a longer thinking budget. The 31B LoRA note in `PENDING_TASKS.md` already records a throughput drop, and S57's 3072 thinking budget lost a panel task to timeouts.

A local panel of 18/21 does not imply 0.24 on the hidden 58. S1 was 16/21 locally and 9/58 in public. S49 was 18/21 locally and 11/58 in public. Use the public number.
