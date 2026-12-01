# Project Status: Gemma 4 Developer Agent (Autonomous SWE Benchmark)

> **Status Badge:** Measured champion remains `S49` at `0.18` (11/58, public rank 2,128 of 7,048 on 2026-11-29). Later runs: `S54` `0.13`, `S58` `0.15`.  
> **Last Updated:** 2026-11-29 · **Lead Engineer:** Vijai K. Mathew  
> **Deadline:** `2026-12-02 23:59 UTC`  
> **Plan for the remaining slots:** [`reports/goals/2026-11-29_top10_plan.md`](reports/goals/2026-11-29_top10_plan.md)  
> **What else remains:** [`reports/goals/2026-11-29_remaining_actions.md`](reports/goals/2026-11-29_remaining_actions.md)  
> **Submission queue:** [`docs/status/PROMOTION_QUEUE.md`](docs/status/PROMOTION_QUEUE.md)  
> **2026-12-01 decision:** [`reports/goals/2026-12-01_silver_022_decision.md`](reports/goals/2026-12-01_silver_022_decision.md)  
> **Score review:** [`reports/goals/2026-11-29_score_plateau_code_review.md`](reports/goals/2026-11-29_score_plateau_code_review.md)  
> **Public / private slots:** [`reports/goals/2026-11-29_loop_engineering_public_private_top10.md`](reports/goals/2026-11-29_loop_engineering_public_private_top10.md)  
> **Master Roadmap:** [`ROADMAP.md`](ROADMAP.md) · **Operational Queue:** [`PENDING_TASKS.md`](PENDING_TASKS.md)

---

## Executive Scorecard & Live Leaderboard Standing

| Metric Dimension | Baseline (`S1`) | Certified Champion (`S49`) | In-Flight (`S54`) | Live Top-50 Target |
| :--- | :---: | :---: | :---: | :---: |
| **Public Leaderboard (58 tasks)** | `0.15` (`9/58`) | **`0.18` (`11/58`, `ref 58762101`)** | `S54` completed at `0.13`; `S58` completed at `0.15` | **`0.24` (`14/58`)** is held by 19 teams; rank 10 needs `15/58`, which no team has scored |
| **4xL4 Solvable Panel (21 tasks)** | `16/21 (76.2%)` | **`18/21 (85.7%) @ 8.49h`** | *Unmeasured* | **`>= 19–20/21` (`<= 10.5h`)** |
| **Localization (`File@1` / Footer Trunc.)** | `84.0% / 16.0%` | **`100.0% / 0.0%`** | **`100.0% / 0.0%`** | **`100.0% / 0.0%`** |
| **Worst-Case Wall-Clock Gate** | `11.25h` | `13.25h` *(panel `8.49h`)* | **`11.25h <= 11.5h`** | **`<= 11.5h` (Track A) / `<= 10.5h` panel (Track B)** |

---

## Current Sprint Focus (Path from `0.18` to `0.24`)

### Completed
- [x] **100% `File@1` localization & 0% footer truncation** across 25 snapshots and 21 solvable tasks.
- [x] **`S49` is the only measured gain (`0.18` Public LB, `ref 58762101`):** `T=0.6`, `thinking_budget=2048`, 6.0 minutes, reproduce-before-edit.
- [x] **`S54` completed at `0.13` (`ref 58932233`):** Call-2 instant edit and a 5.0 minute cap. That is a regression, not an in-flight run.

### Next
- [ ] Keep the live 31B prompt on reproduce-before-edit. Do not ship another Call-2 instant-edit bundle.
- [ ] Select `S49` as one of the two final submissions. It is the best completed public score in `runs.csv`.
- [ ] A 6.0 minute resubmit of that policy needs a measured panel. Worst case at 6.0 minutes is 13.25h, which the local gate rejects without that panel. `S49` itself projected 8.49h.
- [ ] Decide whether the 5.0 minute ceiling in `AGENTS.md` still applies. The plan for the remaining slots is the `S49` files at 8.0 minutes / 28 calls (`S61`), gated by a `public_sound` timing panel. All twelve 5.0 minute runs scored 6 to 9 tasks.

---

## 1-Command Verification

```bash
uv run pytest -q && uv run python check_submission.py && uv run python check_secrets.py && uv run python -m harness.verify
```
