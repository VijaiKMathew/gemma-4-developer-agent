# Pending Tasks — gemma-4-developer-agent

**Updated:** 2026-11-04. Derived from `research/reports/2026-11-03-top10-deep-research.md` (§6 milestones), `research/notes/2026-11-03-harness-gap-audit.md` (§Known gaps), `docs/roadmaps/2026-11-03_TOP10_STRATEGY.md` phases, and `docs/breakthrough_argon_fable_roadmap.md` (`ARGON` & `FABLE` implementation). Each task names its verification gate.

## Phase 0 — Fit & baseline (urgent)

- [x] **P0-1 Close the budget-gate bypass.** Implemented as decided in `docs/decisions.md`: build stays allowed (`harness/build_submission.py` PROVEN family builds for eval), but `harness.submit` (`budget_gate`, `harness/guard.py`) refuses any candidate with `worst_case_hours > 11.5` unless a measured 4xL4 panel projects ≤ 11.0 h. Covered by `tests/test_guard.py` + `tests/test_submit_gate.py`. Gate met; revisit only if the decision changes.
- [x] **P0-2 Sampler levers:** `configs/sampling.json` reference = top_p 1.0 / thoughts true; S5 froze the reference regime (0.2 / 1.0 / 8192 / 4096 / true); S6 (sha `52976c3c126f`) froze the working tree on the same sampler after the stale compaction-safe comment was removed. Gate met: single source of truth, compile clean.
- [ ] **P0-3 Run S1 agent on the solvable panel** (4xL4, 3 runs). RUN 1 DONE 2026-11-03: **16/21**, mean 201.9 s/task (projected ≈ 7.7 h/120), catastrophic-failure mix = 3 × lean-starvation timeout (no patch), 2 × wrong-fix. **SPLIT INTRODUCED 2026-11-03** (`harness/panel_split.py` → `configs/panel_split.json`): future arms are tuned on the 16-task dev panel only; the 5-task holdout is confirmation-only (S1 run 1 over all 21 stays recorded as the pre-split exploratory baseline). **FABLE AUDIT COMPLETED 2026-11-04** (`harness/fable_audit.py` → `reports/FABLE_ARGON_DIAGNOSTIC_REPORT.md`): resolved median first-edit = 106.2 s vs failed mean = 159.4 s; 15/21 tasks cross 14,336 tokens; 12/21 tasks show decode restatement spikes. Runs 2–3 pending — blocked by weekly GPU quota exhaustion (S6 push rejected) + one-pending S1 slot. Gate: dev mean over 3 runs in runs.csv + cohort tallies + holdout confirmation for promoted finalists.
- [ ] **P0-4 Sync S1 (ref 57951601) score** when it lands; handle no-score with a byte-identical resubmit before diagnosing the bundle. Gate: runs.csv row complete.

## Phase 1 — Arm 1 (batched, +2–4 expected)

- [x] **P1-1 Early-edit checkpoint, dual `SOURCE OF #1/#2` inlining & module-stem anchoring** (`S10`/`S11`/`S12`/`E10`/`E11`). Implemented in `submission/prompts/system.md` (Mandatory First Edit Checkpoint by Call 6–8) and `submission/skills/swe/scripts/localize.py` (`Sym.body_start` executable body-span detection `[body:A-B]`, dual `SOURCE OF #1` + `SOURCE OF #2` emitted in `anchored` and `lexical` modes, module/file-stem anchoring, typing stop-words, `[-k test_name]` extraction, and live `[BUDGET: ...]` checkpoint telemetry). Gate: C1 cohort ↓ on panel runs.
- [x] **P1-2 Edit robustness (6-tier matcher + AST pre-commit validator + failed-edit circuit breaker)**: `edit.py` (`S10`–`S12` / `E10`–`E11`) now ships `exact` → `whitespace` → `indentation` → `blank lines` → `backslash count` → **`fuzzy similarity (>= 0.92, margin >= 0.03)`**, in-memory `ast.parse()` + `compile()` pre-commit validation, `.git/swe_failed_journal` duplicate-failure circuit breaker, and backtick-free `system.md`. Covered by `tests/test_argon_fable.py`. Gate: F4/F5 features → 0 on new runs.
- [x] **P1-3 Trace filesystem `.git/swe/traces/` write-through + `STATE:` breadcrumbs**: Both `STATE: <phase: LOCALIZE|EDIT|VERIFY|SUBMIT> | <file:lines> | <status>` plain-text breadcrumbs and `.git/swe/traces/{localize,last_edit}.txt` write-through buffers are active in `S10`–`S12` / `E10`–`E11`. Gate: F8 cohort ↓.
- [ ] **P1-4 Arm 1 experiment spec + 3× panel runs + promotion card**. Frozen as `S11` (`sha256: 648bc1977a59`), `S12` (`sha256: 8c57e0cc46b2`, decorrelated `T=1.0, top_k=64` Final-B), and `E11` (`sha256: 1ceb76310db3`); statistical promotion gate codified in `harness/fable_audit.py::evaluate_promotion_gate`. Gate: Δ ≥ +1 task on dev panel, 95% CI excludes zero.

## Phase 2 — Arm 2 (batched hygiene)

- [x] **P2-1 Fixed stage plan + hard submit-mode trigger** (`T-90s` / `elapsed >= 360s` → `EMERGENCY FLUSH` in `_telemetry()` of `localize.py`, `edit.py`, and `finalize.py` + `system.md`). Gate: C7 ↓ to 0.
- [x] **P2-2 Stagnation abort / circuit breaker** (`.git/swe_failed_journal` in `edit.py` + rejected-call 1-retry guard in `system.md`). Gate: C8 ↓.
- [x] **P2-3 Function-body span reads + localize-as-step-1 + Anti-Echo concise thoughts** (`[body:A-B]` in `localize.py`, targeted `timeout 60 python3 -m pytest ... -x -q -k ...`, and `<180` word Anti-Echo rule in `system.md`). Gate: F7 ↓.
- [ ] **P2-4 Arm 2 spec → 3 runs → card/rejection.** Batched into `S11` / `S12` / `E11`; awaiting weekly 4xL4 GPU quota reset. Gate: same as P1-4.

## Phase 3 — Track & finals

- [ ] **P3-1 Mini targeted editing LoRA for E4B/E2B** (C9 wrong-file is the target; E4B currently 0/31, wrong file 13/31). Data: `dmitriigluzdov/gemma-4-serving-and-lora-verification-kit` (103 resolved 31B trajectories + ~1,600 external), **filter at first read outside `/workspace`, exclude empty-patch-resolved tasks**. GROUNDWORK DONE 2026-11-04: `harness/distill_filter.py` (+ `tests/test_distill_filter.py`, 46 tests green) implements the hygiene rules, and `harness/lora_prep.py` (+ `tests/test_argon_fable.py`) implements panel-disjointness verification (`verify_panel_disjointness`), QAT-aligned `<|channel>thought` + `STATE:` SFT turn formatting (`format_sft_turn`), and PEFT `adapter_config.json` validation (`validate_adapter_config`, enforcing `r in {8, 16}`, `alpha == r`, and 7 linear projections). Remaining: run GPU LoRA fine-tuning on `data/distill/*_clean.jsonl`. Gate: E-bundle ≥ some non-zero on panel; never generic trajectory SFT (disproven).
- [ ] **P3-2 Decide Final B** by ~Nov 12: decorrelated 31B (`S12`, `T=1.0/top_p=1.0/top_k=64/budget=4096`, sha `8c57e0cc46b2`) vs small-track E4B (`E11`, sha `1ceb76310db3`). Gate: both finalists measured on panel; choose by mean + decorrelation argument.
- [ ] **P3-3 Finals submitted & confirmed before 2026-11-25 entry close.** Gate: two selected finals on the LB; daily slots reserved thereafter for confirmation, not changes.
- [ ] **P3-4 Endgame variance confirmation** (Nov 20+): resubmit identical finalist occasionally to measure own noise; keep a pending slot free for scorer-failure reruns. Gate: no arm work after this date.

## Environment & intel follow-ups

- [x] **E-1 Checker notebook decoded** 2026-11-03 (`research/notes/2026-11-03-kaggle-lb-forum-intel.md` addendum): the three silent no-op fields are `max_tool_calls < 20` (kills the budget warning), `timeout_seconds` confusion (per-command; ≥ task-cap×60 lets one hung command eat the session), and graph-tool declarations (inject a "use these" prompt paragraph). S5–S10 audit: calls 28 ≥ 20 ✓, timeout 240 < 480 ✓, no graph tools ✓.
- [ ] **E-2 Watch the scorer-failure wave** (byte-identical zips scoring 0/blank; no confirmed slot refunds): log every no-score with both refs in runs.csv.
- [ ] **E-3 Re-run `--gold-only`** if wheels/public env change; the 21-task pool is environment-relative. Gate: pool hash recorded with every promotion card.
- [ ] **E-4 Track queue/slot mechanics** (one pending at a time; 14–61 h queue; ~1/day): keep ≤1 build-in-flight per day. Gate: runs.csv shows no queue-conflict days.
- [ ] **E-5 Do NOT build on `wheels/rich-15.0.0`** (post-public upstream fixes, readable outside `/workspace`); if distilling trajectories, cut at the first out-of-workspace read. Gate: sft data audit line in the LoRA spec.
- [x] **E-6 MLX local filter loop** decision CLOSED 2026-11-03: root cause of the `<|channel>thought` flood is a small output budget, not the chat template (checker notebook) — `harness/mlx_eval` now defaults to 8192 and break-guards on >5 flood markers. Second finding the same day: this Mac sustains only ~8.6 tok/s (12B) / ~15 tok/s (Qwen proxy) ⇒ a single turn (4.6k tokens) exceeds the entire task budget — **the local lane cannot execute the recorded regime at all, and TPU offers no vLLM/gemma4 mirror**. Both are options only after faster silicon or new wheels; until then all quality evidence is 4xL4-kernel-only. See AGENTS.md failure log.

## Explicitly closed (do not reopen)

Multi-agent voting · generic trajectory SFT · thinking disabled · full-repo pytest · graph-only navigation · ParallelAgent · time-awareness prompting · per-task best-of-N/MCTS · 12B speed play · coder–analyzer split (+1/129) · voting reviewers.

## Local-sandbox & concurrent-session sync (2026-11-04)

- [x] **L-1 Repair fastapi/httpx/requests family parity in the local sandbox.** Fixed in `harness/local_sandbox.py` and `harness/grade.py`: `align_workspace_wheels` strips self-shadowing repo packages (`fastapi-0.141.1`) from `site-packages`, aligns `starlette` to the `pyproject.toml` constraint (`starlette-0.50.0` instead of `1.6.0`), pins `pytest==9.1.1`, removes the invalid `-W ignore::starlette.exceptions.StarletteDeprecationWarning` CLI filter, and resolves relative workspace paths in `grade.workspace_pythonpath`. Verified: `fastapi_13207` ✔ (6 passed), `httpx_3672` ✔ (24 passed), `requests_7315` ✔ (1 passed), `requests_7427` ✔ (216 passed), and all local `rich_*` snapshots ✔.
- [x] **L-2 Sandbox grader for kernel outputs.** Implemented `--regrade-kernel` (`regrade_kernel_run` / `regrade_captured_row`) in `harness/local_sandbox.py`. Verified on `results/kaggle_eval_S1`: reproduces **16/21 resolved (`21/21` = 100% agreement)** with live sandbox pytest verification on all locally cached snapshots. Covered by `tests/test_local_sandbox.py`.
- [x] **L-3 Concurrent-writer protocol.** All changes developed in isolated `.worktrees/` branches, verified with full pytest + candidate verification, and merged cleanly into `main`.
