# Pending Tasks — gemma-4-developer-agent

**Updated:** 2026-11-03. Derived from `research/reports/2026-11-03-top10-deep-research.md` (§6 milestones), `research/notes/2026-11-03-harness-gap-audit.md` (§Known gaps), and `docs/roadmaps/2026-11-03_TOP10_STRATEGY.md` phases. Each task names its verification gate.

## Phase 0 — Fit & baseline (urgent)

- [ ] **P0-1 Close the budget-gate bypass.** `harness/build_submission.py` lets PROVEN (17.25 h worst case) validate through the 12 h gate. Either hard-block PROVEN or gate it on a measured per-task median that fits. Gate: no candidate manifest ships `worst_case_hours > 11.5`.
- [ ] **P0-2 Sampler levers:** set `top_p: 1.0` (measured 3/4/6 of 10 at 0.5/0.8/1.0); reconcile `configs/sampling.json` (`include_thoughts: false`) with all shipped bundles (`true`) — the audited bundles are correct, fix the repo config. Gate: single source of truth, compile clean.
- [ ] **P0-3 Run S1 agent on the 21-task solvable panel** (4xL4, 3 runs). This produces the first `resolved_on_solvable` champion mean. Gate: mean exists in `runs.csv` + cohort CSVs (diagnostic playbook §3).
- [ ] **P0-4 Sync S1 (ref 57951601) score** when it lands; handle no-score with a byte-identical resubmit before diagnosing the bundle. Gate: runs.csv row complete.

## Phase 1 — Arm 1 (batched, +2–4 expected)

- [ ] **P1-1 Early-edit checkpoint** (harness-inserted at call ~3–10, not prompt-only). Gate: C1 cohort ↓ on panel runs.
- [ ] **P1-2 Edit robustness**: fallback match chain (exact → indentation-agnostic → similarity), machine-readable failure reasons, identical-failed-call resend guard, "never end string args with a backtick" rule. Gate: F4/F5 features → 0 on new runs.
- [ ] **P1-3 Trace filesystem** `.traces/` write-through (compaction survival). Gate: F8 cohort ↓.
- [ ] **P1-4 Arm 1 experiment spec + 3× panel runs + promotion card**. Gate: Δ ≥ +1 task, CI excludes zero.

## Phase 2 — Arm 2 (batched hygiene)

- [ ] **P2-1 Fixed stage plan + hard submit-mode trigger** (T−90 s → finalize+submit). Gate: C7 ↓ to 0.
- [ ] **P2-2 Stagnation abort** (≥3 identical canonical actions → pivot or submit). Gate: C8 ↓.
- [ ] **P2-3 Timeout clamp** (per-call = min(240 s, remaining)) + function-span reads + localize-as-step-1. Gate: F7 ↓.
- [ ] **P2-4 Arm 2 spec → 3 runs → card/rejection.** Gate: same as P1-4.

## Phase 3 — Track & finals

- [ ] **P3-1 Mini targeted editing LoRA for E4B/E2B** (C9 wrong-file is the target; E4B currently 0/31, wrong file 13/31). Data: `dmitriigluzdov/gemma-4-serving-and-lora-verification-kit` (103 resolved 31B trajectories + ~1,600 external), **filter at first read outside `/workspace`, exclude empty-patch-resolved tasks**. Gate: E-bundle ≥ some non-zero on panel; never generic trajectory SFT (disproven).
- [ ] **P3-2 Decide Final B** by ~Nov 12: decorrelated 31B (S3, T=1.0/top_k=64) vs small-track E4B. Gate: both finalists measured on panel; choose by mean + decorrelation argument.
- [ ] **P3-3 Finals submitted & confirmed before 2026-11-25 entry close.** Gate: two selected finals on the LB; daily slots reserved thereafter for confirmation, not changes.
- [ ] **P3-4 Endgame variance confirmation** (Nov 20+): resubmit identical finalist occasionally to measure own noise; keep a pending slot free for scorer-failure reruns. Gate: no arm work after this date.

## Environment & intel follow-ups

- [ ] **E-1 Open xingling666's checker notebook** ("same 8-minutes, scores from 0.05 to 0.20") — identifies 3 config fields that silently do nothing; verify none of our five candidates ship dead keys. Gate: dead keys absent or justified.
- [ ] **E-2 Watch the scorer-failure wave** (byte-identical zips scoring 0/blank; no confirmed slot refunds): log every no-score with both refs in runs.csv.
- [ ] **E-3 Re-run `--gold-only`** if wheels/public env change; the 21-task pool is environment-relative. Gate: pool hash recorded with every promotion card.
- [ ] **E-4 Track queue/slot mechanics** (one pending at a time; 14–61 h queue; ~1/day): keep ≤1 build-in-flight per day. Gate: runs.csv shows no queue-conflict days.
- [ ] **E-5 Do NOT build on `wheels/rich-15.0.0`** (post-public upstream fixes, readable outside `/workspace`); if distilling trajectories, cut at the first out-of-workspace read. Gate: sft data audit line in the LoRA spec.
- [ ] **E-6 MLX local filter loop** remains broken (12B `<|channel>thought` loops): either fix the template or timebox it dead — it must never be a promotion signal (playbook L1). Gate: explicit decision logged.

## Explicitly closed (do not reopen)

Multi-agent voting · generic trajectory SFT · thinking disabled · full-repo pytest · graph-only navigation · ParallelAgent · time-awareness prompting · per-task best-of-N/MCTS · 12B speed play · coder–analyzer split (+1/129) · voting reviewers.
