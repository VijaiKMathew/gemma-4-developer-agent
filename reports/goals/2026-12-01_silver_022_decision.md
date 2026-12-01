# What can still reach 0.22

Date: 2026-12-01, 10:00 UTC. Question: which bundle, given this repository's scored runs and the public record, should use the 2026-12-01 submission slot if the target is a silver medal or a public score of 0.22?

## Medal line

Kaggle awards medals from the leaderboard rank. For a competition with 1,000 or more teams, bronze is the top 10 percent, silver is the top 5 percent, and gold is the top 10 teams plus 0.2 percent, with percentages rounded down ([Kaggle Progression, Competitions](https://www.kaggle.com/progression/competitions)).

The public leaderboard downloaded at 09:52 UTC has 7,155 teams. That puts gold at rank 24, silver at rank 357, and bronze at rank 715. The score bands on that file are:

| Score | Tasks of 58 | Ranks |
|---|---|---|
| 0.24 | 14 | 1–21 |
| 0.22 | 13 | 22–181 |
| 0.20 | 12 | 182–964 |

This team is rank 2,153 at 0.18. A new score of 0.22 joins the band that currently ends at rank 181, which is inside silver and outside gold. A new score of 0.20 joins a band that currently ends at rank 964, which is outside bronze. So 0.22 is the silver target for a submission made this late. Gold still requires 0.24, or one of the earliest places inside the 0.22 tie, and this team cannot take an earlier place than teams already there.

## What our own runs say

Fourteen scored submissions. The twelve with a 5.0 minute cap solved 6 to 9 tasks. `S49`, the only run above 5.0 minutes, solved 11 tasks on 2026-11-23 (ref `58762101`) and 9 tasks when the same zip was submitted again on 2026-11-29 (ref `59099847`, 0.15). The mean of those two draws is 10 tasks. One task is about 0.017. A one-task move is the spread already measured on this zip.

Public notebooks report the same spread for the bundles that have drawn 0.22 and 0.24. Ten draws of one 8-minute file set averaged 0.166, with a range of 0.13 to 0.18 ([Score To Gemma 4](https://www.kaggle.com/code/leoprovorov/score-to-gemma-4)). The same bytes as a notebook titled LB 0.24 have also scored 0.17 and have exceeded the 12-hour limit with no score ([One Bundle, Three Outcomes](https://www.kaggle.com/code/alexust/one-bundle-three-outcomes-0-24-0-17-no-score)). In one author's published library, the only config that drew 0.24 solves fewer local tasks than six configs that drew 0.15 to 0.17 ([The 0.24 config is below median](https://www.kaggle.com/code/coltondowning/the-0-24-config-is-below-median)). Across 141 scored copies of one file set, the run-to-run standard deviation is about 1.56 tasks.

A controlled 129-task ablation found that turning thinking off halved the solved count, and that cutting the tool budget from 50 calls to 25 cost 14 tasks. Temperature, top-p, and thinking budget moved results by 0 to 3 tasks. An analyzer sub-agent gained 1 task. Graph-tool searches returned nothing ([What Took LB 0.12 to 0.24](https://www.kaggle.com/code/hitarthjain0/gemma-4-agent-what-took-lb-0-12-0-24)). Two public 40-call, 8-minute submissions exceeded 12 hours.

## The S61 panel

The 8.0 minute, 28-call bundle `S61` (zip `faabad3664a1`) finished a 24-task `public_sound` panel. It solved 3 of 24. The mean agent time was 298.0 seconds, which projects to 11.18 hours. The ship gate is 11.0 hours, so `S61` does not ship. The three solves finished at 175, 226, and 249 seconds. Two tasks hit the 8.0 minute timeout, and both were unsolved.

Clipping those 24 durations at a lower cap, which is an upper bound on agent time if the early finishes stay early:

| Cap | Mean after clipping | Projected hours | Gate |
|---|---|---|---|
| 8.0 min | 297.5 s | 11.17 | fail |
| 7.0 min | 292.5 s | 11.00 | fail |
| 6.5 min | 289.0 s | 10.88 | pass |
| 6.0 min | 282.7 s | 10.67 | pass |

`S49` is already the 6.0 minute point, and its two public draws are 0.18 and 0.15.

## Decision

Submitted `S62` at 10:01 UTC, ref `59200357`: the `S61` files with `max_time_minutes` set to 6.5 and the prompt budget line changed to match. Zip `a3eab8220d90`. Worst case is 14.25 hours, so the submit gate needs a summary. The summary used for that gate is the `S61` panel with durations clipped at 390 seconds, not a second kernel run. A lower cap cannot make those tasks slower than the clip. The projection is 10.88 hours.

This is the longest cap the measured panel supports. It keeps the sampling and prompt of the only bundle that has scored 11 tasks, and it does not repeat the 8.0 minute envelope that fails the clock.

## Counterargument

Thirty extra seconds per task is not evidence of three extra solves. If the true mean is still 10 tasks and the run-to-run standard deviation is 1.56, one draw reaches 13 tasks about 5 percent of the time. A third identical draw of `S49` has that same chance and a known mean. `S62` spends the slot on a bundle with no public score of its own. The reason to spend it anyway is that another identical draw has already come back at 9 tasks, and 6.0 minutes is the short end of the range the public 0.22 draws came from. No change available in this repository has a measured mean of 13 tasks.

## What was not submitted

`S61`, because 11.18 hours fails the gate and the public 8-minute file set has already produced a no-score timeout. `S59`, `S60`, a LoRA, a new prompt, and any copy of a notebook titled 0.24. Those have either no score here or a public record inside the 1.56-task spread.

AI-assisted tools were used to read the leaderboard, the panel, and the notebooks cited above.
