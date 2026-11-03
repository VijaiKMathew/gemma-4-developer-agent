# EXPERIMENT SPEC — S6 (Arm 1: early-edit + STATE breadcrumbs + stagnation guard + reference sampler)

**Tag:** `S6` | **sha:** `52976c3c126f` | **Charted by:** docs/roadmaps/PENDING_TASKS.md P1-4, `docs/templates/reusable_project_kit/EXPERIMENT_SPEC_AND_PROMOTION_CARD.template.md`

## Arm content (single batched arm per the playbook batching rule)
1. **Early-edit call plan** (prompt-structural): localize → read ≤6 calls → *edit by call 10 mandatory*, best-guess edit allowed on uncertainty; verify ≤3 calls; call 21+ = finalize/submit only. Targets cohort **C1** (localized-not-edited; first-edit 106 s solved vs 183 s failed).
2. **STATE breadcrumbs**: one plain-text line before every tool call (`STATE: phase | file:lines | found/edited/tested`) — survives ADK 1.36 compaction, which drops raw tool calls at 14,336 tokens. Targets cohort **C3**.
3. **Stagnation / resend guard** (DECISION RULES): rejected or mangled calls never retried identically; ≤2 attempts on a broken call shape then pivot; editor-failure recovery wording. Targets cohorts **C2/C8**.
4. **Reference sampler**: T 0.2, top_p 1.0 (ssain18 monotonic sweep 3/4/6-of-10 at 0.5/0.8/1.0), 8,192 out, 4,096 thinking, `include_thoughts: true` (summaries-off = −16/129). Budget: 8 min / 28 calls / 80 turns / 240 s (S5-family proven envelope; submit-gated on measured panel).

Not in this arm: .traces/ write-through (deferred: STATE breadcrumbs cover compaction memory; open only if C3 persists), time reminders (disproven), architecture changes (disproven).

## Hypothesis
Mechanism: fewer trajectories that localize but never edit (C1), fewer lost-context and wasted-retry trajectories (C3/C2/C8), plus measured sampler advantages → Δ ≥ +1 task on the 21-task solvable panel vs the S1 baseline.

## Protocol
- **Baseline (must land first):** running now — S1 (sha `9445ab062e20`) on `configs/panel_solvable.json` (21 tasks, seed 0), kernel `vijaikm/g4-agent-eval`.
- **Treatment:** same panel, same seed, same kernel pipeline, tag S6: `uv run python -m harness.eval_candidate --tag S6 --panel solvable --n 21 --push` (after the S1 version exits).
- **Runs:** 3 per config (identical env; re-run gold-only only if the wheelhouse/kernel image/SDK changes — pool is environment-relative).
- **Budget gate:** at ~4–5 min/task mean (S5-forum evidence), S6 projects ≈ 10–11 h — `harness.submit` enforces ≤ 11.0 h projection before any LB submission.

## Scorecard (fill as runs land)

| Config | Run | resolved/21 | mean agent s/task | Notes |
|---|---|---|---|---|
| S1 | 1 | **16** | 201.9 | kernel 2026-11-03; 5 fails = 3 × session-timeout no-patch (fastapi_14873 all 20 lean calls burned, rich_3521 18 calls, rich_3506 5 calls), 2 × wrong-fix test fail (rich_3676 test_notes, rich_4077 test_isatty); resolved mean 177 s; projected 12 h total ≈ 7.7 h |
| S1 | 2 | | | |
| S1 | 3 | | | |
| S6 | 1 | | | kernel generated (sha 52976c…); **push blocked: weekly GPU quota (30 h) exhausted** — push on reset |
| S6 | 2 | | | |
| S6 | 3 | | | |

## Promotion gate
Δ = S6 mean − S1 mean ≥ +1 task over 3+ runs each, CI excludes zero, AND per-task wall-clock not worse by >20%. Promotion card → `docs/research/experiments/PROMOTION_JOURNAL.md` via the kit renderer; CHAMPION.json updated.

## Attribution rules
- Cohort tally per run per `docs/playbooks/DIAGNOSTIC_LOCALIZATION_AND_PATCH_PLAYBOOK.md` (F1–F11 → C1–C10); the arm may only claim cohorts it targets.
- Any ±1-task single-draw difference is in-run noise (15% flip baseline; panel SD ~1.5–2.2) — treat as inconclusive, run more.
