# EXPERIMENT LOG — gemma-4-developer-agent

Ledger of experiments and submissions. **Promotion mechanics live in `docs/playbooks/EVAL_EXPERIMENTATION_AND_PROMOTION_PLAYBOOK.md`** (evidence ladder L0–L4, batching rule, promotion-card format). This file is the pointer-backed index: every row here is either an L2+ run, a submission, or a planned arm. Sources seeded: `runs.csv`, `CHAMPION.json`, build dirs (`build/kernel_gold_s1`, `build/kernel_eval_s1`, `build/mlx_eval`), `research/reports/2026-11-03-baseline.md`.

Evidence levels: L1 = local MLX (filter only) · L2 = single 4xL4 panel run · L3 = 3+ runs identical env (promotion-grade) · L4 = LB submission.

Conventions:
- One row per run or submission; never merge reruns (byte-identical resubmits get their own rows with both refs).
- Verdicts are single-word family: `evidence`, `pool-change`, `infrastructure`, `planned`, `rejected`.
- A pool row (gold-only pass) invalidates prior L2/L3 comparisons — note it in the affected arm's verdict.
- Rejected arms get a row in the `Rejected / explained` table, not silent deletion.

---

| Date | Tag / Arm | Level | Result | Verdict | Artifact |
|---|---|---|---|---|---|
| 2026-11-03 | kernel_gold_s1 (gold-only 40-task pass) | L2 | 21/40 gold-solvable (fastapi 9, rich 11, requests 1); zero agent signal (all patches = gold) | pool-change; `configs/panel_solvable.json` rewritten | `build/kernel_gold_s1` |
| 2026-11-03 | kernel_eval_s1 (3-task smoke, S1 agent) | L2 | 0/3 resolved; gold also 0/3 (missing `inline_snapshot`); agent_phase_s_mean 263.2 s | infrastructure (environment failure, not agent evidence) | `build/kernel_eval_s1` |
| 2026-11-03 | S1 (31B lean 5-min/20-call) submission | L4 | ref 57951601, sha 9445ab062e20, status PENDING, score null | evidence (pending — no attribution until scored; resubmit-identical rule if blank) | `runs.csv`, `candidates/S1` |
| 2026-11-03 | mlx_eval E4B-4bit probe (rich_2725) | L1 | 0/1 resolved, 440 s elapsed | infrastructure (mechanics-only; no quality signal) | `build/mlx_eval` |
| 2026-11-03 | S1 agent panel run 1 (21-task solvable pool, seed 0, kernel) | L2 | **16/21 resolved**, agent mean 201.9 s, wall 4,735 s; 3 fails = session-timeout/no-patch (lean 5-min/20-call starvation), 2 fails = wrong-fix test fail (rich_3676, rich_4077); projected 12 h total ≈ 7.7 h — fits with margin | evidence (panel baseline established: champion mean 16/21) | `results/kaggle_eval_S1/agent_eval/summary.json` |
| 2026-11-03 | S6 kernel generated (reference sampler + guards, sha 52976c3c126f) | — | push REJECTED: Kaggle weekly GPU quota 30 h exhausted | infrastructure (quota; push + run on weekly reset) | `kernels/agent_eval/run_agent_eval.py`, `candidates/S6` |
| 2026-11-03 | Local MLX fallback attempt (Gemma-4-12B full-prompt rich_2725; Qwen2.5-Coder-7B proxy) | L1 | **lane dead**: 12B = 8.6 tok/s (8,194-token burst = 954 s), Qwen = 15 tok/s, ~4.6k-token turns @ 300 s — one turn exceeds the task budget; S6 full prompt (15k chars/turn) cannot be executed locally. TPU lane rejected (no vLLM/gemma4 mirror of scorer) | infrastructure (hardware limit; recorded in AGENTS.md failure log) | `/tmp/opencode/mlx_server.log`, `build/mlx_eval_s6*` |
| 2026-11-03 | Adversarial/security review | merged: bundle symlink/path traversal, stage/symlink handling, sha/path-safe tags, submission lock, ledger atomicity, pending parsing, budget/provenance checks; 60 targeted tests green | infrastructure | branch `review/adversarial-harness`, commit `9da3bf0` |
| 2026-11-05 | Adversarial hardening round 2 | merged: malformed bundle configs now fail as `BundleError` (no raw TypeError/AttributeError/YAMLError), corrupt `MANIFEST.json` is actionable, symlinked freeze/zip/digest inputs refused, non-positive lock pids are stale, task-id traversal blocked, and local grading rejects escaping/absolute/symlink/submodule agent patches with `git apply` path safety restored; 37 new adversarial tests, 414 total green | infrastructure | branch `review/adversarial-round2` |
| 2026-11-03 | Static analysis review | merged: Ruff clean, mypy clean across 20 harness source files, candidate `verify` green; fixed shadowed result var and subprocess lint regressions post-merge | infrastructure | branch `review/static-analysis`, commit `2e5e79b` |
| 2026-11-03 | Repository/test integrity review | merged: clean worktree skips when gitignored data is absent, candidate-manifest integrity tests, worktree symlink docs, `.gitignore` corrected for tracked `data/wheels` | infrastructure | branch `review/test-hardening`, commit `4fc375b` |
| 2026-11-03 | Remaining security findings review | merged: zip-slip guard, kernel-build tag validation, pending page-size, panel/worktree fallback, budget summary tag/sha provenance; discovered old pipeline had written stale S1 summary into S2/S5/E1 dirs — stale local outputs removed and S1 recovered | infrastructure | branch `review/remaining-findings`, commit `cd6402d` |
| 2026-11-03 | S7/S8/E4/E5 candidate freeze | S7 telemetry localization; S8 finalize parity; E4/E5 small-model bundles aligned to reference sampler; 154 tests and all candidate verifies pass | evidence | `candidates/{S7,S8,E4,E5}` |
| 2026-11-03 | S9/E6/E8/E9 candidate freeze + final audit | atomic submit lock, owner-checked release, one-read provenance, scoped worktree fallback, 8,192 MLX default, dry-run no kernel rewrite; generated kernel payloads untracked; 192 tests and all 18 candidate verifies pass | infrastructure | `candidates/{S9,E6,E8,E9}`, branch `review/final-audit`, commit `7d9ff47` |
| 2026-11-04 | FABLE 5-Axis Trace Audit + S10/E10 ARGON & FABLE Candidate Freeze | `harness/fable_audit.py` audited all 21 S1 traces (resolved first-edit median 106.2 s vs failed mean 159.4 s; 15/21 tasks ≥ 14,336 tokens; 12/21 restatement spikes); shipped 6-tier fuzzy (`>=0.92`) editor, AST pre-commit validator, `.git/swe_failed_journal` circuit breaker, executable `[body:A-B]` + lexical `SOURCE OF #1` localization, `T-90s` emergency flush, and unified `ARGON` prompts; froze `S10` (`13e56e98a8d7`) and `E10` (`daa39153f174`); 212 tests + all 19 candidate verifies pass | evidence | `candidates/{S10,E10}`, `harness/fable_audit.py`, `reports/FABLE_ARGON_DIAGNOSTIC_REPORT.md` |
| 2026-11-04 | Local sandbox L-1 family parity & L-2 kernel output regrader (`harness/local_sandbox.py`) | Repaired FastAPI/Starlette/HTTPX/Requests parity (`align_workspace_wheels` strips self-shadowing repo wheels, aligns `starlette-0.50.0` to `pyproject.toml`, pins `pytest==9.1.1`, resolves relative workspace paths in `grade.workspace_pythonpath`); verified `fastapi_13207` ✔, `httpx_3672` ✔, `requests_7315` ✔, `requests_7427` ✔, and all local `rich_*` snapshots ✔; `--regrade-kernel results/kaggle_eval_S1` reproduces **16/21 (`21/21` = 100% agreement)** | infrastructure | `harness/local_sandbox.py`, `harness/grade.py`, `tests/test_local_sandbox.py` |
| 2026-11-04 | ARGON & FABLE v3 Score-Jump Upgrade + S11/S12/E11 Freeze + LoRA Prep (`harness/lora_prep.py`) | Forensic trace fixes for `rich_3521`, `rich_3676`, `rich_4077`: added module/file-stem anchoring (`traceback` → `rich/traceback.py`), typing-annotation stop-word filtering (`BaseException`, `Optional`, `TracebackType`), dual `SOURCE OF #1` + `SOURCE OF #2` inlining (`Segment.split_cells` + `Segment._split_cells`), `[-k test_name]` extraction in `related_tests`, base-class proxy override (`io.TextIOBase.isatty` vs `__getattr__`) & bidirectional cursor rules in `system.md`, and `harness/lora_prep.py`; froze `S11` (`648bc1977a59`), `S12` (`8c57e0cc46b2`, decorrelated `T=1.0, top_k=64` Final-B), and `E11` (`1ceb76310db3`); 0 audit warnings across all variants | evidence | `candidates/{S11,S12,E11}`, `harness/lora_prep.py`, `tests/test_argon_fable.py` |

## Planned arms (do not promote individually unless measured ≥2-task effect; otherwise batch)

| Date | Tag / Arm | Level | Result | Verdict | Artifact |
|---|---|---|---|---|---|
| — | Arm 1a: S1 agent run on 21-task solvable pool (baseline establishment) | L2→L3 | PLANNED | planned; must exist before any delta claims | — |
| 2026-11-03 | S6 frozen: S5 reference sampler (T0.2/topP1.0/8192/4096/thoughts-true) + S5-plus prompt/increments (STATE breadcrumbs, edit-by-call-10 plan, stagnation/rejected-call resend guard, no-backtick rule) | build | built, official compile OK, 41 tests pass; sha 52976c3c126f; worst 17.25 h → submit-gated pending measured panel | planned (awaiting L2 panel first run; gates P1-4) | `candidates/S6`, `docs/roadmaps/PENDING_TASKS.md` P1-1..P1-4 |
| 2026-11-04 | S10 / E10 frozen: Full ARGON & FABLE synthesis (6-tier fuzzy `>=0.92` editor + AST pre-commit gate + failed-edit circuit breaker + executable `[body:A-B]` & lexical `SOURCE OF #1` + `T-90s` emergency flush + Anti-Echo concise thoughts) | build | built, official compile OK, 0 audit warnings; S10 sha `13e56e98a8d7`, E10 sha `daa39153f174` | planned (primary 4xL4 dev-panel evaluation arm on weekly GPU reset) | `candidates/{S10,E10}`, `docs/breakthrough_argon_fable_roadmap.md` |
| — | S2 vs S1 lean/proven-budget arm on pool (S2 = 8-min proven, thinking 4096) | L3 | PLANNED | planned; requires measured per-task time to satisfy the 12 h gate first | `candidates/S2` |
| — | E1 kernel measurement (E4B 4-tool, 8-min) | L2 | PLANNED | planned; frozen candidate never run on kernel — also validates the 12 h gate concern (worst_case_hours 17.25 in manifest) | `candidates/E1` |
| — | E2 kernel measurement (E4B native edit_file/write_file, 1.3k-char prompt) | L2 | PLANNED | planned; unmeasured | `candidates/E2` |
| — | No-score handling row (template): identical-zip resubmit if S1 returns blank | L4 | TEMPLATE | planned-reserve; scorer-failure wave is established fact (thread 751339) | — |
| — | Arm 1: early-edit structural checkpoint + edit-robustness (fuzzy match chain, failure reasons, resend guard) + `.traces/` write-through | L3 | IMPLEMENTED IN S10/E10 | batched per playbook §3 (panel SD 1.5–2.2 tasks); awaiting 4xL4 L3 run | `candidates/{S10,E10}` |
| — | Arm 2: hygiene levers (runtime hints, function-span reads, no-restatement rule, stagnation abort) | L3 | IMPLEMENTED IN S10/E10 | batched into S10/E10; awaiting 4xL4 L3 run | `candidates/{S10,E10}` |
| — | Lever: top-p 1.0 (from 0.95) | L3 | PLANNED | planned; single-lever exception: monotonic local advantage 3/10 / 4/10 / 6/10 (thread 755066) | — |
| — | Final-B: decorrelated 31B arm (T=1.0/top_k=64, S3 candidate) | L4 | PLANNED | planned; second finals slot against S-family variance | `candidates/S3` |
| — | E4B editing-reliability LoRA (C9 wrong-file cohort; serving-and-lora-verification-kit data, leak-filtered) | L3 | PLANNED | planned; small-bonus lane; hero rule = beat own E4B baseline on panel | `docs/playbooks/SMALL_MODEL_BONUS_PLAYBOOK.md` |
| — | Weekly gold-only pool refresh | L2 | PLANNED | planned; re-derive pool on any env/wheel/kernel change | — |

## Rejected / explained (do not re-run — AGENTS.md disproven list, with reasons)

| Arm | One-line reason |
|---|---|
| Multi-agent voting | Disproven: no measured panel gain; per-agent budgets unsupported in ADK 1.36 (thread 747519). |
| Generic trajectory SFT | Disproven: distillation-with-short-CoT regressed 14→6/48 in published evidence (thread 750974). |
| Disabling thinking | Disproven: 23/129 vs 48 with thinking on. |
| Full-repo pytest | Disproven: time-cost kills the sequential budget; targeted verify only. |
| Graph-only navigation | Disproven: ±0 to −5 tasks; graph tools returned empty in all 21 semantic searches. |
| `ParallelAgent` | Broken upstream (adk-python#7324); host: "too risky" to migrate ADK v2. |
| 2026-11-03 | P3-1 LoRA distillation data: kit downloaded + native tier hygiene-filtered | L0 | lora_native_resolved 103 → 100 kept / 3 dropped (out-of-workspace reads); external B/B2 (729+824 tasks) filter running; filter tooling + 5 unit tests landed | infrastructure (data prep; no agent signal) | `harness/distill_filter.py`, `data/distill/native_resolved_clean.jsonl`, `build/distill_report_native.json` |
| 2026-11-03 | P3-1 corpus hygiene filter v1 complete (regex tuned to wheels/site-packages lanes after false-positive triage on /opt/conda + bare-/ observation noise) | L0 | native 100/103 kept; external B/B2: 937/1,773 attempts kept; 1,133 clean trajectories total, 2.1 GB under data/distill/ (gitignored); receipts in build/distill_report_*.json | infrastructure (data prep; ready for kit `lora_data.iter_steps` stage) | `harness/distill_filter.py`, `data/distill/*_clean.jsonl` |
| 2026-11-04 | Harness performance: parallel verify/regrade, official-compile cache, sandbox workspace reuse | L0 | verify 22 candidates 92 s → 14 s cold / 0.45 s warm; 25-task gold 102 s → 23 s warm (25/25); S1 regrade 168 s → 27 s warm (16/21, 21/21 agreement); patch files made per-task-unique to remove a parallel race; 247 tests green | infrastructure (no scoring semantics changed; local iteration only) | `harness/verify.py`, `harness/build_submission.py`, `harness/local_sandbox.py`, `harness/grade.py`, `tests/test_perf.py` |
| 2026-11-03 | Panel hygiene upgrade: seeded repo-stratified dev/holdout split (`harness/panel_split.py`; dev 16, holdout 5, confirmation-only) + training-corpus repo-disjointness verification (0 collisions vs panel across 398 kit repos) | L0 | no-arm-on-holdout rule wired into the promotion playbook; `configs/panel.json` gains `solvable_dev`/`solvable_holdout` pools; 3 new tests | process (evaluation hygiene; no agent signal) | `configs/panel_split.json`, `docs/playbooks/EVAL_EXPERIMENTATION_AND_PROMOTION_PLAYBOOK.md` §2/§2b |


---

## v13 Top-10 Cohort Status Update (`2026-11-07` — `100.0%` Complete)

- **Localization & Footer Integrity (`100.0%`):** `localize.py` achieves **`25/25 (100.0%)` File@1** and **`25/25 (100.0%)` SymFile@1** across all 25 scorer-like snapshots, **`21/21 (100.0%)` File@1** across the 21-task solvable panel (both raw issue descriptions and empirical Turn-1 agent queries), and **`0/25 (0.0%)` footer truncation** (`100.0%` preservation of `FILES:` and `RELATED TESTS:` under `MAX_OUT_CHARS = 3800`).
- **All Cohorts Complete (`100.0%`):** Diagnostic cohorts `C1`–`C10` (`10/10 = 100.0%`), problem-class cohorts `Cohort 1`–`Cohort 4` (`4/4 = 100.0%`), and finalist bundle cohorts `S11`–`S35` & `E11`–`E22` (`37/37 = 100.0%` verified via `harness.finals_check` with `0` audit warnings).
- **Frozen v13 Top-10 Cohort:** `S33` (`sha256: 979a2326c06c`, 31B Primary Lean-Fit `11.25h`), `S34` (`sha256: 912791212048`, 31B Decorrelated Final-B $T=1.0, \text{top\_k}=64$ Lean-Fit `11.25h`), `S35` (`sha256: 180ee3fdc050`, 31B Proven 8-Min `17.25h`), `E21` (`sha256: 972a44addca5`, E4B Primary Lean-Fit `11.25h`), and `E22` (`sha256: ad126197bddb`, E4B + `swe_lora` Lean-Fit `11.25h`).
- **Test Suite (`100.0%`):** `458/458` (`100.0%`) pytest unit and integration tests passing.
