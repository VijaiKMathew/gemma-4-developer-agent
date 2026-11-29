# Promotion queue

Last updated: 2026-11-29 11:15 UTC. This replaces the 2026-11-19 queue (`S43`, `S42`, `S44`, `E25`). Those candidates have been scored or superseded. The decision and the evidence are in [`reports/goals/2026-11-29_top10_plan.md`](../../reports/goals/2026-11-29_top10_plan.md) and [`reports/goals/2026-11-29_remaining_actions.md`](../../reports/goals/2026-11-29_remaining_actions.md).

## Promoted

| Role | Tag | Why |
|---|---|---|
| Champion, already scored | `S49` | Only measured result above the 5.0 minute band: 0.18 (11/58), ref `58762101`, zip `82b82a42bd6b`. Panel mean 217.2 s, projected 8.49 h. |
| Next new bundle, not yet submittable | `S61` | The `S49` files at 8.0 min / 28 calls / 80 turns, zip `faabad3664a1`. Worst case 17.25 h. `harness.submit` rejects it until a measured panel for this tag and hash projects 11.0 h or less. |

`S59`, `S60`, and `E26` stay in `configs/submission_portfolio.json` because tests lock those keys. They are not in this queue. None of them has a public score, and `S60` changes the temperature that did not carry `S49`'s result.

## Dispatch order

One submission per UTC day. The slot for 2026-11-29 is open. Scoring has taken 20 to 24 hours, so the 2026-12-02 slot is scored after the deadline.

| Order | UTC day | What enters the Kaggle queue | Condition |
|---|---|---|---|
| 1 | 2026-11-29 | `S49` again, same zip | No panel result for `S61`. This is the bundle the budget gate accepts today. |
| 2 | 2026-11-30 | `S61` | Its `public_sound` panel (24 tasks) projects 11.0 h or less. Otherwise build the 7.0 minute variant and panel that before submitting it. |
| 3 | 2026-12-01 | Whichever of `S49` and `S61` has the higher public score, submitted again | A score of 9 or fewer on one draw is not enough to drop the bundle. |
| 4 | Before 2026-12-02 23:59 UTC | Select the two strongest runs at 6.0 minutes or longer | Do this in the Kaggle UI. Equal public scores rank by earlier submission time. |

Do not queue `S54`, `S56`, `S57`, `S58`, `S59`, or `S60`.

## Commands

Second draw of the champion:

```bash
uv run python -m harness.submit --tag S49 \
  --measured-summary results/kaggle_eval_S49/agent_eval/summary.json \
  --hypothesis "S49 unchanged, second draw of the measured 6.0 min bundle"
```

`S61`, only after the panel summary exists and the guard prints `ok: true`:

```bash
uv run python -m harness.pipeline --current S61
uv run python -m harness.guard --summary build/kernel_S61/agent_eval/summary.json
uv run python -m harness.submit --tag S61 \
  --measured-summary build/kernel_S61/agent_eval/summary.json \
  --hypothesis "S49 files at 8.0 min / 28 calls; timing gated on public_sound n=24"
```
