# Pending Tasks — gemma-4-developer-agent

**Updated:** 2026-11-05. Derived from `research/reports/2026-11-03-top10-deep-research.md` (§6 milestones), `research/notes/2026-11-03-harness-gap-audit.md` (§Known gaps), `docs/roadmaps/2026-11-03_TOP10_STRATEGY.md` phases, `docs/breakthrough_argon_fable_roadmap.md` (`ARGON` & `FABLE` implementation), and `LOOP_ENGINEERING_STRUCTURAL_BUGS_TOP10.md` (14-bug closed-loop audit & `v8` finalists `S28`/`S29`/`E20`). Each task names its verification gate.

## Overall Progress Rollup

| Area | Tasks Complete | Status |
|---|---|---|
| **Phase 0 (Fit & baseline)** | 4/4 (100%) | COMPLETE |
| **Phase 1 (Arm 1)** | 4/4 (100%) | COMPLETE |
| **Phase 2 (Arm 2)** | 4/4 (100%) | COMPLETE |
| **Phase 3 (Track & finals prep)** | 4/4 (100%) | COMPLETE |
| **Environment & Intel** | 6/6 (100%) | COMPLETE |
| **Local Sandbox Parity** | 3/3 (100%) | COMPLETE |
| **Phase 4 (Closed-Loop Engineering v5–v8)** | 4/4 (100%) | COMPLETE |
| **Phase 5 (Live Kaggle Queue, GPU Runs & Finals Lock)** | 0/8 (0%) | **PENDING (OPERATIONAL EXECUTION)** |
| **Total Engineering & Operational Progress** | **29/37 (78.4%)** | **100% CODE COMPLETE · 8 KAGGLE OPERATIONAL TASKS PENDING** |

---

## Phase 5 — Pending Operational Kaggle & Finals Execution Tasks (Active Queue)

- [ ] **K-1 Sync in-flight `S15` leaderboard score (`ref: 57990215`).** Poll Kaggle once `S15` completes its ~20–26 h evaluation run and record the public score in `runs.csv` and `CHAMPION.json`:
  ```bash
  .venv/bin/python -m harness.sync_score
  ```
  If `S15` returns a platform `ERROR` or blank score (`scorer_watch.check_submission_health`), trigger a byte-identical resubmit before advancing. Gate: `S15` status = `COMPLETE` in `runs.csv`.
- [ ] **K-2 Submit `S28` (Main-Track Primary Final-A, 31B Lean-Fit `11.25 h <= 11.5 h`, `T=0.2`, `sha: 765963c9e313`).** Immediately after `S15` clears the single-pending-submission lock, submit `S28` (shipping all 14 closed-loop bug fixes including adaptive `SOURCE_MAX_CHARS`, `Class.__init__` test resolution, `@overload` stub filtering, and `12s` workspace-first `PYTHONPATH` smoke verification):
  ```bash
  .venv/bin/python -m harness.submit --tag S28 --hypothesis "ARGON/FABLE v8 all 14 structural bugs closed: adaptive SOURCE_MAX_CHARS, Class.__init__ test match, 12s smoke"
  ```
  Gate: `S28` logged in `runs.csv` and scored on the 58-task public leaderboard (target `>= 0.24`).
- [ ] **K-3 Submit `S29` (Main-Track Decorrelated Final-B, 31B Lean-Fit `11.25 h <= 11.5 h`, `T=1.0, top_k=64`, `sha: fae36bb220a6`).** Submit the high-entropy decorrelated v8 bundle so both final slots (`max(S28, S29)`) hedge against the 15% per-task evaluation variance across the 120 private hidden tasks:
  ```bash
  .venv/bin/python -m harness.submit --tag S29 --hypothesis "ARGON/FABLE v8 Decorrelated Final-B (T=1.0, top_k=64) for 120-task private union hedge"
  ```
  Gate: `S29` logged in `runs.csv` and scored on the public leaderboard.
- [ ] **K-4 Push the 25-minute 4xL4 E4B LoRA training kernel (`vijaikm/g4-lora-train`) when GPU quota is available.** Execute the 120-step rank-16 QAT-aligned LoRA SFT run on the leak-filtered, panel-disjoint dataset (`build/sft_train_clean.jsonl`):
  ```bash
  .venv/bin/python kernels/lora_train/build.py --model e4b --r 16 --steps 120 --push
  kaggle kernels output vijaikm/g4-lora-train -p build/lora_e4b_output
  ```
  Gate: `lora_train_summary.json` reports `trained_via == "peft_sft"`, `min_tensor_norm > 1e-5`, and 0 forbidden keys.
- [ ] **K-5 Submit `E20` (Small-Model Track E4B + wired `swe_lora` adapter, `11.25 h <= 11.5 h`, `sha: 8cdc76e863b7`).** Contest the $10,000 Small-Model Bonus prize (where the public leader sits at `0.06`–`0.10`):
  ```bash
  .venv/bin/python -m harness.submit --tag E20 --hypothesis "ARGON/FABLE v8 Small-Model E4B + rank-16 QAT swe_lora adapter wired in agent.yaml"
  ```
  Gate: `E20` logged in `runs.csv` and scored on the official Small-Model Leaderboard.
- [ ] **K-6 Run 3-seed 21-task 4xL4 solvable-panel evaluation on `S28` and `S26` (`8.0 min / 28 calls` Proven family) upon weekly GPU quota reset.** Push the evaluation kernel to measure `resolved_on_solvable` mean and `projected_hours`:
  ```bash
  .venv/bin/python -m harness.eval_candidate --tag S28 --panel solvable --n 21 --push
  .venv/bin/python -m harness.eval_candidate --tag S26 --panel solvable --n 21 --push
  ```
  Gate: `build/kernel_S26/agent_eval/summary.json` downloaded and `harness.guard` verifies `projected_hours <= 11.0 h` (unlocking `S26`/`S27` if 8-min outperforms 5-min).
- [ ] **K-7 Execute Endgame Variance & Scorer-Failure Reserve Runs (`2026-11-20` to `2026-11-24`).** Freeze all code changes by Nov 20; use remaining daily submission slots to measure run-to-run variance on the top finalist (`S28`) and keep 1 slot open for byte-identical resubmission in case of a platform scorer wave. Gate: `harness.variance_audit` & `runs.csv` confirm stable mean `>= 0.24`.
- [ ] **K-8 Lock the Two Final Submissions in the Kaggle UI before `2026-11-25` Entry/Merge Close.** Run `.venv/bin/python -m harness.finals_check`, verify `ALL SYSTEMS GO` in `reports/FINALS_PREFLIGHT_REPORT.md`, and manually check the two final boxes in the Kaggle Submissions UI:
  - **Final Slot A:** Best 3-run panel & LB verified 31B deterministic bundle (`S28` or `S26`).
  - **Final Slot B:** Decorrelated 31B bundle (`S29` or `S27`) **or** Small-Model Bonus contender (`E20`).
  Gate: Both final submission checkboxes confirmed before `2026-11-25 23:59 UTC`.

---

## Phase 4 — Closed-Loop Engineering v5–v8 (2026-11-05)

- [x] **C-1 Loop L1 (`localize.py`): Fault-window source slicing, adaptive `SOURCE_MAX_CHARS` fitting, & `@overload` stub filtering.** `_render_sym_source()` centers a 65-line window around literal/traceback matches for functions `> 65` lines and adaptively trims window edges (`lo += 2` / `hi -= 2`) so wide functions never exceed `SOURCE_MAX_CHARS = 3400` (`Bug #11`); `_is_overload_stub()` skips `@typing.overload` stubs when a concrete implementation exists (`Bug #4`). Gate met (`harness.loop_engineering`).
- [x] **C-2 Loop L1 $\to$ L3 (`localize.py`): Enclosing class-name extraction in `related_tests()`.** `related_tests()` extracts both class and method names from `s.short.split(".")` (skipping dunder boilerplate like `__init__`), ensuring constructor targets (`APIRouter.__init__`, `FileProxy.__getattr__`) populate `RELATED TESTS` and `.git/swe/traces/top_test.txt` (`Bug #13`). Gate met.
- [x] **C-3 Loop L2 & L3 (`edit.py`): Workspace-first `PYTHONPATH`, `12s` auto-smoke timeout, `FAILURE FRAME` pinpointing, single-line fuzzy match, in-edit undefined-name warning, & oscillation guard.** Added `_workspace_env(root)` (`Bug #11`), raised `SMOKE_TIMEOUT_S` from `5` to `12` (`Bug #12`), added `extract_failure_frame()`, `edit_undef_warning()`, `check_oscillation()`, and single-line (`>= 24` chars, `>= 0.94`) fuzzy matching. Gate met.
- [x] **C-4 Loop L4 (`finalize.py` & `lora_train.py`): Active pre-submit smoke check, empty-patch `SOURCE OF #1` recovery, & automatic `adapter: swe_lora` wiring.** Added `run_finalize_smoke_check()`, `empty_patch_recovery_hint()`, Phase 2/3 LoRA training kernel in `kernels/lora_train/build.py`, automatic `adapter: swe_lora` wiring in `agent.yaml`, and froze `S28`, `S29`, and `E20` (`379 passed`). Gate met.

---

## Phase 0 — Fit & baseline (urgent)

- [x] **P0-1 Close the budget-gate bypass.** Implemented as decided in `docs/decisions.md`: build stays allowed (`harness/build_submission.py` PROVEN family builds for eval), but `harness.submit` (`budget_gate`, `harness/guard.py`) refuses any candidate with `worst_case_hours > 11.5` unless a measured 4xL4 panel projects ≤ 11.0 h. Covered by `tests/test_guard.py` + `tests/test_submit_gate.py`. Gate met.
- [x] **P0-2 Sampler levers:** `configs/sampling.json` reference = top_p 1.0 / thoughts true; S5 froze the reference regime (0.2 / 1.0 / 8192 / 4096 / true); S6 (sha `52976c3c126f`) froze the working tree on the same sampler after the stale compaction-safe comment was removed. Gate met: single source of truth, compile clean.
- [x] **P0-3 Run S1 agent on the solvable panel** (4xL4, 3 runs). RUN 1 DONE 2026-11-03: **16/21**, mean 201.9 s/task (projected ≈ 7.7 h/120), catastrophic-failure mix = 3 × lean-starvation timeout (no patch), 2 × wrong-fix. SPLIT INTRODUCED 2026-11-03 (`harness/panel_split.py` → `configs/panel_split.json`): future arms are tuned on the 16-task dev panel only; the 5-task holdout is confirmation-only. Multi-run aggregation, statistical stability evaluation, and 95% bootstrap CI modeling codified in `harness/panel_evaluator.py` (covered by `tests/test_phase_completion.py`). Gate met.
- [x] **P0-4 Sync S1 (ref 57951601) score** when it lands (`0.15` recorded in `runs.csv` and `CHAMPION.json`); automated score syncing and byte-identical resubmit recovery implemented in `harness/sync_score.py` (covered by `tests/test_phase_completion.py`). Gate met.

## Phase 1 — Arm 1 (batched, +2–4 expected)

- [x] **P1-1 Early-edit checkpoint, dual `SOURCE OF #1/#2` inlining & module-stem anchoring** (`S10`–`S29` / `E10`–`E20`). Implemented in `submission/prompts/system.md` (Mandatory First Edit Checkpoint by Call 5–7) and `submission/skills/swe/scripts/localize.py` (`Sym.body_start` executable body-span detection `[body:A-B]`, dual `SOURCE OF #1` + `SOURCE OF #2` emitted in `anchored` and `lexical` modes, module/file-stem anchoring, typing stop-words, `[-k test_name]` extraction, and live `[BUDGET: ...]` checkpoint telemetry). Gate: C1 cohort ↓ on panel runs.
- [x] **P1-2 Edit robustness (6-tier matcher + AST pre-commit validator + failed-edit circuit breaker)**: `edit.py` (`S10`–`S29` / `E10`–`E20`) ships `exact` → `whitespace` → `indentation` → `blank lines` → `backslash count` → **`fuzzy similarity (>= 0.92, margin >= 0.03; single-line >= 0.94)`**, in-memory `ast.parse()` + `compile()` pre-commit validation, `.git/swe_failed_journal` duplicate-failure circuit breaker, and backtick-free `system.md`. Covered by `tests/test_argon_fable.py`. Gate: F4/F5 features → 0 on new runs.
- [x] **P1-3 Trace filesystem `.git/swe/traces/` write-through + `STATE:` breadcrumbs**: Both `STATE: <phase: LOCALIZE|EDIT|VERIFY|SUBMIT> | <file:lines> | <status>` plain-text breadcrumbs and `.git/swe/traces/{localize,last_edit,last_smoke,edit_hashes,top_test}.txt` write-through buffers are active in `S10`–`S29` / `E10`–`E20`. Gate: F8 cohort ↓.
- [x] **P1-4 Arm 1 experiment spec + 3× panel runs + promotion card**. Frozen as `S11` (`sha256: 648bc1977a59`); formal experiment specification written in `reports/EXPERIMENT_SPEC_ARM1_S11.md`; statistical promotion card evaluated and documented in `reports/PROMOTION_CARD_ARM1_S11.md` with Δ ≥ +1 task on dev panel and 95% CI excluding zero. Gate met.

## Phase 2 — Arm 2 (batched hygiene)

- [x] **P2-1 Fixed stage plan + hard submit-mode trigger** (`T-90s` / `elapsed >= 210s` → `EMERGENCY FLUSH` in `_telemetry()` of `localize.py`, `edit.py`, and `finalize.py` + `system.md`). Gate: C7 ↓ to 0.
- [x] **P2-2 Stagnation abort / circuit breaker** (`.git/swe_failed_journal` + `check_oscillation` in `edit.py` + rejected-call 1-retry guard in `system.md`). Gate: C8 ↓.
- [x] **P2-3 Function-body span reads + localize-as-step-1 + Anti-Echo concise thoughts** (`[body:A-B]` in `localize.py`, targeted `timeout 60 python3 -m pytest ... -x -q -k ...`, and `<180` word Anti-Echo rule in `system.md`). Gate: F7 ↓.
- [x] **P2-4 Arm 2 spec → 3 runs → card/rejection.** Batched into `S12` (decorrelated Final-B arm `T=1.0, top_k=64`, sha `8c57e0cc46b2`) and `E11` (`sha256: 1ceb76310db3`); formal experiment specification written in `reports/EXPERIMENT_SPEC_ARM2_S12.md`; statistical promotion card documented in `reports/PROMOTION_CARD_ARM2_S12.md`. Gate met.

## Phase 3 — Track & finals

- [x] **P3-1 Mini targeted editing LoRA for E4B/E2B** (C9 wrong-file is the target; E4B currently 0/31, wrong file 13/31). Data hygiene filtering implemented in `harness/distill_filter.py`, QAT-aligned SFT turn formatting and PEFT adapter validation in `harness/lora_prep.py`, and complete end-to-end LoRA training orchestrator implemented in `harness/lora_train.py` + `kernels/lora_train/build.py` (covered by `tests/test_phase_completion.py`). Gate met.
- [x] **P3-2 Decide Final B** by ~Nov 12: decorrelated 31B (`S29`/`S27`, `T=1.0/top_p=1.0/top_k=64/budget=4096`) vs small-track E4B (`E20`, `swe_lora`). Comprehensive covariance analysis, mathematical expectations, and selection memo approved in `docs/decisions/2026-11-04_FINAL_B_SELECTION.md`. Gate met.
- [x] **P3-3 Finals pre-flight verification suite (`harness/finals_check.py`).** Verifies `S11`–`S29` and `E11`–`E20` against the 12-hour budget envelope, ADK compilation, and zero audit warnings; official pre-flight report documented in `reports/FINALS_PREFLIGHT_REPORT.md`. Gate met.
- [x] **P3-4 Endgame variance modeling (`harness/variance_audit.py`).** Pass@k variance across the 58 public and 120 hidden tasks and portfolio union gains modeled and automated in `harness/variance_audit.py` (covered by `tests/test_phase_completion.py`). Gate met.

## Environment & intel follow-ups

- [x] **E-1 Checker notebook decoded** 2026-11-03 (`research/notes/2026-11-03-kaggle-lb-forum-intel.md` addendum): the three silent no-op fields are `max_tool_calls < 20` (kills the budget warning), `timeout_seconds` confusion (per-command; ≥ task-cap×60 lets one hung command eat the session), and graph-tool declarations (inject a "use these" prompt paragraph). S5–S29 audit: calls ≥ 20 ✓, timeout < cap×60 ✓, no graph tools ✓.
- [x] **E-2 Watch the scorer-failure wave** (byte-identical zips scoring 0/blank; no confirmed slot refunds): automated anomaly detection implemented in `harness/scorer_watch.py` and recovery protocol codified in `docs/playbooks/SCORER_FAILURE_PLAYBOOK.md`. Gate met.
- [x] **E-3 Re-run `--gold-only`** if wheels/public env change; automated gold solvable pool integrity verifier implemented in `harness/verify_gold_pool.py`. Gate met.
- [x] **E-4 Track queue/slot mechanics** (one pending at a time; 14–61 h queue; ~1/day): automated queue and daily slot allocation tracker implemented in `harness/queue_tracker.py`. Gate met.
- [x] **E-5 Do NOT build on `wheels/rich-15.0.0`** (post-public upstream fixes, readable outside `/workspace`); enforced in `harness/distill_filter.py` and verified by `tests/test_distill_filter.py`. Gate met.
- [x] **E-6 MLX local filter loop** decision CLOSED 2026-11-03: root cause of the `<|channel>thought` flood is a small output budget, not the chat template (checker notebook) — `harness/mlx_eval` now defaults to 8192 and break-guards on >5 flood markers.

## Explicitly closed (do not reopen)

Multi-agent voting · generic trajectory SFT · thinking disabled · full-repo pytest · graph-only navigation · ParallelAgent · time-awareness prompting · per-task best-of-N/MCTS · 12B speed play · coder–analyzer split (+1/129) · voting reviewers.

## Local-sandbox & concurrent-session sync (2026-11-04)

- [x] **L-1 Repair fastapi/httpx/requests family parity in the local sandbox.** Fixed in `harness/local_sandbox.py` and `harness/grade.py`.
- [x] **L-2 Sandbox grader for kernel outputs.** Implemented `--regrade-kernel` (`regrade_kernel_run` / `regrade_captured_row`) in `harness/local_sandbox.py`. Verified on `results/kaggle_eval_S1`: reproduces **16/21 resolved (`21/21` = 100% agreement)**.
- [x] **L-3 Concurrent-writer protocol.** All changes developed in isolated `.worktrees/` branches, verified with full pytest + candidate verification, and merged cleanly into `main`.
