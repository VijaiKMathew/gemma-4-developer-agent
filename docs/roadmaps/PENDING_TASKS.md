# Pending Tasks — gemma-4-developer-agent

**Updated:** 2026-11-03. Derived from `research/reports/2026-11-03-top10-deep-research.md` (§6 milestones), `research/notes/2026-11-03-harness-gap-audit.md` (§Known gaps), and `docs/roadmaps/2026-11-03_TOP10_STRATEGY.md` phases. Each task names its verification gate.

## Phase 0 — Fit & baseline (urgent)

- [x] **P0-1 Close the budget-gate bypass.** Implemented as decided in `docs/decisions.md`: build stays allowed (`harness/build_submission.py` PROVEN family builds for eval), but `harness.submit` (`budget_gate`, `harness/guard.py`) refuses any candidate with `worst_case_hours > 11.5` unless a measured 4xL4 panel projects ≤ 11.0 h. Covered by `tests/test_guard.py` + `tests/test_submit_gate.py`. Gate met; revisit only if the decision changes.
- [x] **P0-2 Sampler levers:** `configs/sampling.json` reference = top_p 1.0 / thoughts true; S5 froze the reference regime (0.2 / 1.0 / 8192 / 4096 / true); S6 (sha `52976c3c126f`) froze the working tree on the same sampler after the stale compaction-safe comment was removed. Gate met: single source of truth, compile clean.
- [ ] **P0-3 Run S1 agent on the 21-task solvable panel** (4xL4, 3 runs). RUN 1 DONE 2026-11-03: **16/21**, mean 201.9 s/task (projected # 7.7 h/120), catastrophic-failure mix = 3 × lean-starvation timeout (no patch), 2 × wrong-fix. Runs 2–3 pending — blocked **two ways**: weekly GPU quota exhausted (S6 push rejected) + one-pending S1 slot. Gate: mean over 3 runs in runs.csv + cohort tallies.
- [ ] **P0-4 Sync S1 (ref 57951601) score** when it lands; handle no-score with a byte-identical resubmit before diagnosing the bundle. Gate: runs.csv row complete.

## Phase 1 — Arm 1 (batched, +2–4 expected)

- [ ] **P1-1 Early-edit checkpoint** (harness-inserted at call ~3–10, not prompt-only). PARTIAL: prompt-level call plan ("edit by call 10", locate-then-edit window) shipped in the working tree + S6; the true harness-inserted structure is limited by the declarative bundle format. Gate: C1 cohort ↓ on panel runs.
- [x] **P1-2 Edit robustness**: the `edit.py` skill already ships exact → whitespace → indentation-shift → fuzzy-similarity closest-region fallback, duplicate-block journal rejection, and machine-readable failure reasons with line numbers (`submission/skills/swe/scripts/edit.py`, `_shift`/`_bs_scaler`/`closest`/`apply_blocks`). identical-call resend guard + no-trailing-backtick rule now also in `system.md` DECISION RULES (S6). Remaining gate: F4/F5 features → 0 on new runs.
- [ ] **P1-3 Trace filesystem** `.traces/` write-through (compaction survival). SUPERSEDED-in-part: STATE breadcrumb rule (plain-text compaction memory) shipped instead; open a panel arm only if C3 cohort proves the breadcrumb insufficient. Gate: F8 cohort ↓.
- [ ] **P1-4 Arm 1 experiment spec + 3× panel runs + promotion card**. This is now the S6 arm (STATE breadcrumbs + early-edit plan + stagnation guard + reference sampler). Gate: Δ ≥ +1 task, CI excludes zero.

## Phase 2 — Arm 2 (batched hygiene)

- [ ] **P2-1 Fixed stage plan + hard submit-mode trigger** (T−90 s → finalize+submit). Gate: C7 ↓ to 0.
- [ ] **P2-2 Stagnation abort** (≥3 identical canonical actions → pivot or submit). Gate: C8 ↓.
- [ ] **P2-3 Timeout clamp** (per-call = min(240 s, remaining)) + function-span reads + localize-as-step-1. Gate: F7 ↓.
- [ ] **P2-4 Arm 2 spec → 3 runs → card/rejection.** Gate: same as P1-4.

## Phase 3 — Track & finals

- [ ] **P3-1 Mini targeted editing LoRA for E4B/E2B** (C9 wrong-file is the target; E4B currently 0/31, wrong file 13/31). Data: `dmitriigluzdov/gemma-4-serving-and-lora-verification-kit` (103 resolved 31B trajectories + ~1,600 external), **filter at first read outside `/workspace`, exclude empty-patch-resolved tasks**. GROUNDWORK DONE 2026-11-03: `harness/distill_filter.py` (+ `tests/test_distill_filter.py`, 46 tests green) implements the hygiene rules: bare-root/external-path leak-cut, empty-patch exclusion list, protected-file-only patch rejection, ≥3-identical-call loop drop. Remaining: download the verification kit, extract empty-resolves ids + trajectories, run the filter, then build the LoRA arm. Gate: E-bundle ≥ some non-zero on panel; never generic trajectory SFT (disproven).
- [ ] **P3-2 Decide Final B** by ~Nov 12: decorrelated 31B (S3, T=1.0/top_k=64) vs small-track E4B. Gate: both finalists measured on panel; choose by mean + decorrelation argument.
- [ ] **P3-3 Finals submitted & confirmed before 2026-11-25 entry close.** Gate: two selected finals on the LB; daily slots reserved thereafter for confirmation, not changes.
- [ ] **P3-4 Endgame variance confirmation** (Nov 20+): resubmit identical finalist occasionally to measure own noise; keep a pending slot free for scorer-failure reruns. Gate: no arm work after this date.

## Environment & intel follow-ups

- [x] **E-1 Checker notebook decoded** 2026-11-03 (`research/notes/2026-11-03-kaggle-lb-forum-intel.md` addendum): the three silent no-op fields are `max_tool_calls < 20` (kills the budget warning), `timeout_seconds` confusion (per-command; ≥ task-cap×60 lets one hung command eat the session), and graph-tool declarations (inject a "use these" prompt paragraph). S5/S6 audit: calls 28 ≥ 20 ✓, timeout 240 < 480 ✓, no graph tools ✓. Open flag: S6 verify wraps `timeout 45` vs S5's 150 — one panel look. Bonus facts: kit-measured 143.8 s/task + 35 s setup ⇒ ~6.4 h for 129 tasks at the mean; 8192/4096 is the recorded trajectory regime (grounds the reference sampler).
- [ ] **E-2 Watch the scorer-failure wave** (byte-identical zips scoring 0/blank; no confirmed slot refunds): log every no-score with both refs in runs.csv.
- [ ] **E-3 Re-run `--gold-only`** if wheels/public env change; the 21-task pool is environment-relative. Gate: pool hash recorded with every promotion card.
- [ ] **E-4 Track queue/slot mechanics** (one pending at a time; 14–61 h queue; ~1/day): keep ≤1 build-in-flight per day. Gate: runs.csv shows no queue-conflict days.
- [ ] **E-5 Do NOT build on `wheels/rich-15.0.0`** (post-public upstream fixes, readable outside `/workspace`); if distilling trajectories, cut at the first out-of-workspace read. Gate: sft data audit line in the LoRA spec.
- [x] **E-6 MLX local filter loop** decision CLOSED 2026-11-03: root cause of the `<|channel>thought` flood is a small output budget, not the chat template (checker notebook) — `harness/mlx_eval` now defaults to 8192 and break-guards on >5 flood markers. Second finding the same day: this Mac sustains only ~8.6 tok/s (12B) / ~15 tok/s (Qwen proxy) ⇒ a single turn (4.6k tokens) exceeds the entire task budget — **the local lane cannot execute the recorded regime at all, and TPU offers no vLLM/gemma4 mirror**. Both are options only after faster silicon or new wheels; until then all quality evidence is 4xL4-kernel-only. See AGENTS.md failure log.

## Explicitly closed (do not reopen)

Multi-agent voting · generic trajectory SFT · thinking disabled · full-repo pytest · graph-only navigation · ParallelAgent · time-awareness prompting · per-task best-of-N/MCTS · 12B speed play · coder–analyzer split (+1/129) · voting reviewers.
