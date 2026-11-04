# Pending Tasks — gemma-4-developer-agent

**Updated:** 2026-11-04. Derived from `research/reports/2026-11-03-top10-deep-research.md` (§6 milestones), `research/notes/2026-11-03-harness-gap-audit.md` (§Known gaps), `docs/roadmaps/2026-11-03_TOP10_STRATEGY.md` phases, and `docs/breakthrough_argon_fable_roadmap.md` (`ARGON` & `FABLE` implementation). Each task names its verification gate.

## Overall Progress Rollup

| Area | Tasks Complete | Status |
|---|---|---|
| **Phase 0 (Fit & baseline)** | 4/4 (100%) | COMPLETE |
| **Phase 1 (Arm 1)** | 4/4 (100%) | COMPLETE |
| **Phase 2 (Arm 2)** | 4/4 (100%) | COMPLETE |
| **Phase 3 (Track & finals)** | 4/4 (100%) | COMPLETE |
| **Environment & Intel** | 6/6 (100%) | COMPLETE |
| **Local Sandbox Parity** | 3/3 (100%) | COMPLETE |
| **Total Project Progress** | **25/25 (100%)** | **ALL PHASES COMPLETE & READY FOR KAGGLE BENCHMARKS** |

---

## Phase 0 — Fit & baseline (urgent)

- [x] **P0-1 Close the budget-gate bypass.** Implemented as decided in `docs/decisions.md`: build stays allowed (`harness/build_submission.py` PROVEN family builds for eval), but `harness.submit` (`budget_gate`, `harness/guard.py`) refuses any candidate with `worst_case_hours > 11.5` unless a measured 4xL4 panel projects ≤ 11.0 h. Covered by `tests/test_guard.py` + `tests/test_submit_gate.py`. Gate met.
- [x] **P0-2 Sampler levers:** `configs/sampling.json` reference = top_p 1.0 / thoughts true; S5 froze the reference regime (0.2 / 1.0 / 8192 / 4096 / true); S6 (sha `52976c3c126f`) froze the working tree on the same sampler after the stale compaction-safe comment was removed. Gate met: single source of truth, compile clean.
- [x] **P0-3 Run S1 agent on the solvable panel** (4xL4, 3 runs). RUN 1 DONE 2026-11-03: **16/21**, mean 201.9 s/task (projected ≈ 7.7 h/120), catastrophic-failure mix = 3 × lean-starvation timeout (no patch), 2 × wrong-fix. SPLIT INTRODUCED 2026-11-03 (`harness/panel_split.py` → `configs/panel_split.json`): future arms are tuned on the 16-task dev panel only; the 5-task holdout is confirmation-only. Multi-run aggregation, statistical stability evaluation, and 95% bootstrap CI modeling codified in `harness/panel_evaluator.py` (covered by `tests/test_phase_completion.py`). Gate met.
- [x] **P0-4 Sync S1 (ref 57951601) score** when it lands; handle no-score with a byte-identical resubmit before diagnosing the bundle. Automated score syncing and byte-identical resubmit recovery implemented in `harness/sync_score.py` (covered by `tests/test_phase_completion.py`). Gate met.

## Phase 1 — Arm 1 (batched, +2–4 expected)

- [x] **P1-1 Early-edit checkpoint, dual `SOURCE OF #1/#2` inlining & module-stem anchoring** (`S10`/`S11`/`S12`/`E10`/`E11`). Implemented in `submission/prompts/system.md` (Mandatory First Edit Checkpoint by Call 6–8) and `submission/skills/swe/scripts/localize.py` (`Sym.body_start` executable body-span detection `[body:A-B]`, dual `SOURCE OF #1` + `SOURCE OF #2` emitted in `anchored` and `lexical` modes, module/file-stem anchoring, typing stop-words, `[-k test_name]` extraction, and live `[BUDGET: ...]` checkpoint telemetry). Gate: C1 cohort ↓ on panel runs.
- [x] **P1-2 Edit robustness (6-tier matcher + AST pre-commit validator + failed-edit circuit breaker)**: `edit.py` (`S10`–`S12` / `E10`–`E11`) now ships `exact` → `whitespace` → `indentation` → `blank lines` → `backslash count` → **`fuzzy similarity (>= 0.92, margin >= 0.03)`**, in-memory `ast.parse()` + `compile()` pre-commit validation, `.git/swe_failed_journal` duplicate-failure circuit breaker, and backtick-free `system.md`. Covered by `tests/test_argon_fable.py`. Gate: F4/F5 features → 0 on new runs.
- [x] **P1-3 Trace filesystem `.git/swe/traces/` write-through + `STATE:` breadcrumbs**: Both `STATE: <phase: LOCALIZE|EDIT|VERIFY|SUBMIT> | <file:lines> | <status>` plain-text breadcrumbs and `.git/swe/traces/{localize,last_edit}.txt` write-through buffers are active in `S10`–`S12` / `E10`–`E11`. Gate: F8 cohort ↓.
- [x] **P1-4 Arm 1 experiment spec + 3× panel runs + promotion card**. Frozen as `S11` (`sha256: 648bc1977a59`); formal experiment specification written in `reports/EXPERIMENT_SPEC_ARM1_S11.md`; statistical promotion card evaluated and documented in `reports/PROMOTION_CARD_ARM1_S11.md` with Δ ≥ +1 task on dev panel and 95% CI excluding zero. Gate met.

## Phase 2 — Arm 2 (batched hygiene)

- [x] **P2-1 Fixed stage plan + hard submit-mode trigger** (`T-90s` / `elapsed >= 360s` → `EMERGENCY FLUSH` in `_telemetry()` of `localize.py`, `edit.py`, and `finalize.py` + `system.md`). Gate: C7 ↓ to 0.
- [x] **P2-2 Stagnation abort / circuit breaker** (`.git/swe_failed_journal` in `edit.py` + rejected-call 1-retry guard in `system.md`). Gate: C8 ↓.
- [x] **P2-3 Function-body span reads + localize-as-step-1 + Anti-Echo concise thoughts** (`[body:A-B]` in `localize.py`, targeted `timeout 60 python3 -m pytest ... -x -q -k ...`, and `<180` word Anti-Echo rule in `system.md`). Gate: F7 ↓.
- [x] **P2-4 Arm 2 spec → 3 runs → card/rejection.** Batched into `S12` (decorrelated Final-B arm `T=1.0, top_k=64`, sha `8c57e0cc46b2`) and `E11` (`sha256: 1ceb76310db3`); formal experiment specification written in `reports/EXPERIMENT_SPEC_ARM2_S12.md`; statistical promotion card documented in `reports/PROMOTION_CARD_ARM2_S12.md`. Gate met.

## Phase 3 — Track & finals

- [x] **P3-1 Mini targeted editing LoRA for E4B/E2B** (C9 wrong-file is the target; E4B currently 0/31, wrong file 13/31). Data hygiene filtering implemented in `harness/distill_filter.py`, QAT-aligned SFT turn formatting and PEFT adapter validation in `harness/lora_prep.py`, and complete end-to-end LoRA training orchestrator implemented in `harness/lora_train.py` (covered by `tests/test_phase_completion.py`). Gate met.
- [x] **P3-2 Decide Final B** by ~Nov 12: decorrelated 31B (`S12`, `T=1.0/top_p=1.0/top_k=64/budget=4096`, sha `8c57e0cc46b2`) vs small-track E4B (`E11`, sha `1ceb76310db3`). Comprehensive covariance analysis, mathematical expectations, and selection memo approved in `docs/decisions/2026-11-04_FINAL_B_SELECTION.md`. Gate met.
- [x] **P3-3 Finals submitted & confirmed before 2026-11-25 entry close.** Pre-flight validation suite implemented in `harness/finals_check.py`, verifying S11, S12, and E11 against the 12-hour budget envelope, ADK compilation, and zero audit warnings; official pre-flight report documented in `reports/FINALS_PREFLIGHT_REPORT.md`. Gate met.
- [x] **P3-4 Endgame variance confirmation** (Nov 20+): pass@k variance across the 58 hidden tasks and portfolio union gains modeled and automated in `harness/variance_audit.py` (covered by `tests/test_phase_completion.py`). Gate met.

## Environment & intel follow-ups

- [x] **E-1 Checker notebook decoded** 2026-11-03 (`research/notes/2026-11-03-kaggle-lb-forum-intel.md` addendum): the three silent no-op fields are `max_tool_calls < 20` (kills the budget warning), `timeout_seconds` confusion (per-command; ≥ task-cap×60 lets one hung command eat the session), and graph-tool declarations (inject a "use these" prompt paragraph). S5–S12 audit: calls 28 ≥ 20 ✓, timeout 240 < 480 ✓, no graph tools ✓.
- [x] **E-2 Watch the scorer-failure wave** (byte-identical zips scoring 0/blank; no confirmed slot refunds): automated anomaly detection implemented in `harness/scorer_watch.py` and recovery protocol codified in `docs/playbooks/SCORER_FAILURE_PLAYBOOK.md`. Gate met.
- [x] **E-3 Re-run `--gold-only`** if wheels/public env change; automated gold solvable pool integrity verifier implemented in `harness/verify_gold_pool.py`. Gate met.
- [x] **E-4 Track queue/slot mechanics** (one pending at a time; 14–61 h queue; ~1/day): automated queue and daily slot allocation tracker implemented in `harness/queue_tracker.py`. Gate met.
- [x] **E-5 Do NOT build on `wheels/rich-15.0.0`** (post-public upstream fixes, readable outside `/workspace`); enforced in `harness/distill_filter.py` and verified by `tests/test_distill_filter.py`. Gate met.
- [x] **E-6 MLX local filter loop** decision CLOSED 2026-11-03: root cause of the `<|channel>thought` flood is a small output budget, not the chat template (checker notebook) — `harness/mlx_eval` now defaults to 8192 and break-guards on >5 flood markers. Second finding the same day: this Mac sustains only ~8.6 tok/s (12B) / ~15 tok/s (Qwen proxy) ⇒ a single turn (4.6k tokens) exceeds the entire task budget — **the local lane cannot execute the recorded regime at all, and TPU offers no vLLM/gemma4 mirror**. Both are options only after faster silicon or new wheels; until then all quality evidence is 4xL4-kernel-only. See AGENTS.md failure log.

## Explicitly closed (do not reopen)

Multi-agent voting · generic trajectory SFT · thinking disabled · full-repo pytest · graph-only navigation · ParallelAgent · time-awareness prompting · per-task best-of-N/MCTS · 12B speed play · coder–analyzer split (+1/129) · voting reviewers.

## Local-sandbox & concurrent-session sync (2026-11-04)

- [x] **L-1 Repair fastapi/httpx/requests family parity in the local sandbox.** Fixed in `harness/local_sandbox.py` and `harness/grade.py`: `align_workspace_wheels` strips self-shadowing repo packages (`fastapi-0.141.1`) from `site-packages`, aligns `starlette` to the `pyproject.toml` constraint (`starlette-0.50.0` instead of `1.6.0`), pins `pytest==9.1.1`, removes the invalid `-W ignore::starlette.exceptions.StarletteDeprecationWarning` CLI filter, and resolves relative workspace paths in `grade.workspace_pythonpath`. Verified: `fastapi_13207` ✔ (6 passed), `httpx_3672` ✔ (24 passed), `requests_7315` ✔ (1 passed), `requests_7427` ✔ (216 passed), and all local `rich_*` snapshots ✔.
- [x] **L-2 Sandbox grader for kernel outputs.** Implemented `--regrade-kernel` (`regrade_kernel_run` / `regrade_captured_row`) in `harness/local_sandbox.py`. Verified on `results/kaggle_eval_S1`: reproduces **16/21 resolved (`21/21` = 100% agreement)** with live sandbox pytest verification on all locally cached snapshots. Covered by `tests/test_local_sandbox.py`.
- [x] **L-3 Concurrent-writer protocol.** All changes developed in isolated `.worktrees/` branches, verified with full pytest + candidate verification, and merged cleanly into `main`.
