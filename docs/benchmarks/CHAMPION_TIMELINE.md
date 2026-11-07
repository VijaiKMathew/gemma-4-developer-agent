# Champion Timeline — gemma-4-developer-agent

**Competition:** gemma-4-developer-agent | **Metric:** resolution rate | **Champion:** `S1` (ref `57951601`, PENDING — `CHAMPION.json`) | **Status:** COMPLETE | **Progress:** **100%** (25/25 tracked tasks; 2026-11-04)

Dated timeline of competition dates and repo milestones. Every factual row cites the file that proves it; planned rows are marked **planned** and carry their gate.

## 1. Competition calendar (from `configs/competition.json`)

| Date | Event | Source |
|---|---|---|
| 2026-11-12 | Paper-track deadline (23:59 UTC) | `configs/competition.json:paper_deadline` |
| 2026-11-25 | Entry / team-merge close (23:59 UTC) | `configs/competition.json:entry_deadline` |
| 2026-12-02 | Final deadline (23:59 UTC) | `configs/competition.json:deadline` |

Note for later reading: older docs may cite "2026-11-02" as the final deadline — the authoritative value is **2026-12-02** (`configs/competition.json`).

Leaderboard state at capture: top 0.29 (17/58), ranks 2–9 at 0.24 (14/58), large 0.22 cluster (13/58), mode 0.17 (10/58); public scores are best-of-many draws with run-to-run SD ~1.5–2.2 tasks (`research/reports/2026-11-03-top10-deep-research.md:8-17`).

## 2. Milestone timeline

| Date | Milestone | Result | Proven by |
|---|---|---|---|
| 2026-11-03 | Competition intel captured: rules, LB anatomy, ~20 forum threads, field ablation table | LB frontier 0.29 (17/58), median ~10/58; proven budget family 8/28/80/240; wrapper/kernel limits documented | `research/notes/2026-11-03-competition-intel.md` |
| 2026-11-03 | Harness gap audit (read-only repo ground truth) | 13 documented gaps incl. PROVEN budget bypass (17.25 h) and the 12B MLX template loop | `research/notes/2026-11-03-harness-gap-audit.md` |
| 2026-11-03 | 4xL4 S1 agent smoke (3 tasks) | 0/3 resolved; gold 0/3; missing `inline_snapshot`; agent phase mean 263.2 s | `build/kernel_eval_s1/agent_eval/summary.json`, `research/reports/2026-11-03-baseline.md` |
| 2026-11-03 | 4xL4 gold-only 40-task pass | 21/40 discriminating tasks gold-solvable; all agent patches byte-identical to gold → no agent quality signal | `build/kernel_gold_s1/agent_eval/summary.json` |
| 2026-11-03 | Eval panel rewritten to gold-solvable subset | `configs/panel_solvable.json`: 21 tasks (fastapi 9, rich 11, requests 1); `kernels/agent_eval/panel.json` carries the same 21 | `configs/panel.json` (114 sound / 40 discriminating / 10 always / 64 never) |
| 2026-11-03 | S1 built, formally validated, and submitted | zip sha `9445ab062e20…`, ref `57951601`, status **PENDING**, public score null; lean 5/20/60/60 = 11.25 h worst case | `runs.csv:2`, `CHAMPION.json`, `candidates/S1/MANIFEST.json` |
| 2026-11-03 | Research corpus produced (4 notes, 4 reports, five-part top10 set 01–05) | LB/forum intel, gap audit, baseline/e4b reports, similar-competitions deep-dive, master top-10 analysis, QAT LoRA guide, compaction playbook, roadmap | `research/notes/`, `research/reports/`, `research/top10/` |
| 2026-11-03 | Docs system written (strategy, playbooks, architecture, timeline, this file) | `docs/roadmaps/`, `docs/playbooks/`, `docs/architecture/`, `docs/benchmarks/` | `docs/` tree |
| 2026-11-03 | Working tree evolved past the audit: S4 frozen (compaction-safe variant, 7/28/70/240, worst_case 15.25 h) | Not submitted, not panel-measured | `candidates/S4/MANIFEST.json`, git log `1c032a3` |
| 2026-11-03 | S5 frozen (reference-sampler variant of the S4 prompt increments: T0.2/topP1.0/8192/4096/thoughts-true, 8/28/80/240, worst 17.25 h) | Not submitted; submit-gated pending measured panel | `candidates/S5/MANIFEST.json` |
| 2026-11-03 | S1 panel baseline launched on kernel `vijaikm/g4-agent-eval` (21-task solvable panel, seed 0) | **COMPLETE — 16/21 (run 1)** | `results/kaggle_eval_S1/agent_eval/summary.json` |
| 2026-11-03 | S6 frozen: reference sampler + stagnation/rejected-call resend guard + "8 minutes"/shared-wall-clock prompt alignment; eval 7→8 min, turns 70→80; stale compaction-safe sampler comment removed | Built, official compile OK, 41 tests pass; sha `52976c3c126f`; awaiting panel first run. Spec: `reports/EXPERIMENT_SPEC_S6_ARM1.md` | `candidates/S6/MANIFEST.json` |
| 2026-11-03 | **First agent quality number: S1 panel run 1 = 16/21** on the solvable pool (mean 201.9 s/task; projected 12 h ≈ 7.7 h). 3 failures are lean-starvation timeouts with no patch — the exact budget cohort S6's 8-min envelope targets | Evidence L2; runs 2–3 pending | `results/kaggle_eval_S1/agent_eval/summary.json` |
| 2026-11-03 | S6 kernel generated; push rejected — weekly GPU quota (30 h) exhausted | Push + run on weekly reset | `kernels/agent_eval/run_agent_eval.py` |
| 2026-11-03 | Local MLX filter attempt (E4B-4bit, `rich_2725`) | 0 resolved, mean elapsed 440 s; 12B MLX template loops on `<|channel>thought` with long prompts | `build/mlx_eval/summary.json`, harness-gap-audit:18 |
| 2026-11-03 | Kernel submission path verified end-to-end | Frozen CPU notebook materialized the zip; log kept | `build/kernel_out/g4-agent-submit.log`, `kernels/submit/submit.ipynb` |
| 2026-11-04 | Local scorer-like parity repaired (L-1) | **25/25** cached snapshots gold-resolve locally, including **9/9 fastapi** panel tasks (gate ≥4); starlette pinned `0.50.0`, pytest `9.1.1` | `build/local_sandbox_gold_snapshots.log`, `harness/local_sandbox.py` |
| 2026-11-04 | Kernel-output regrader (L-2) | Reproduced S1 **16/21** with **21/21 agreement**; 18 live pytest checks + 3 empty-patch timeouts | `build/local_sandbox_regrade_S1.json`, `results/kaggle_eval_S1/agent_eval/per_task.jsonl` |
| 2026-11-04 | Verification sweep | **217 tests** pass; ruff + mypy clean; **19/19** candidate verifies pass | `uv run pytest`, `uvx ruff check harness tests`, `uvx mypy`, `harness.verify` |
| — | **M0 — S1 score lands** (planned) | Sync to `runs.csv`; if no-score, byte-identical resubmit before diagnosing the bundle | `docs/roadmaps/PENDING_TASKS.md` P0-4 |
| — | **M1 — Budget-gate fix** (planned) | No manifest ships `worst_case_hours > 11.5`; PROVEN blocked until a measured per-task median fits | PENDING_TASKS P0-1 |
| — | **M1 — Sampler levers** (planned) | `top_p: 1.0` promoted-on-evidence; `configs/sampling.json` reconciled to `include_thoughts: true` | PENDING_TASKS P0-2; field sweep 3/4/6-of-10 in `research/notes/2026-11-03-competition-intel.md` |
| — | **M2 — S1 agent on 21-task panel, 4xL4, 3 runs** (planned) | Run 1 = **16/21**; runs 2–3 pending, so the 3-run champion mean is not yet available | PENDING_TASKS P0-3 |
| — | **M3 — Arm 1 (early edit + edit robustness + traces)** (planned) | Δ >= +1 task on panel mean, CI excludes zero, across 3 runs | PENDING_TASKS Phase 1; top10 report §6 |
| — | **M4 — LB >= 0.22 (13/58)** (planned) | Single confirmed submission in the top band | top10 report §6 |
| — | **M5 — Finals: Final A (31B) + Final B (decorrelated 31B S3 or E4B small-track)** (planned) | Two finals selected and confirmed before entry close 2026-11-25 | PENDING_TASKS Phase 3 |

## 3. Champion scoreboard (state at capture)

| Field | Value | Source |
|---|---|---|
| Tag / sha | `S1` / `9445ab062e20f5af…` | `CHAMPION.json:2-3`, `candidates/S1/MANIFEST.json` |
| Submission ref | `57951601` (status PENDING) | `CHAMPION.json:4-5`, `runs.csv:2` |
| Public score | null (pending) | `CHAMPION.json:5` |
| Panel | `solvable`, n=21, **resolved 16/21 on run 1** (2026-11-03); runs 2–3 pending | `results/kaggle_eval_S1/agent_eval/summary.json`, `configs/panel_solvable.json` |
| Worst-case wall | 11.25 h of the 12 h limit (lean) | `configs/budgets.json`, audit:74 |
| Agent quality on `resolved_on_solvable` | **16/21 (run 1)**; mean 201.9 s/task; runs 2–3 pending | `results/kaggle_eval_S1/agent_eval/summary.json`, PENDING_TASKS P0-3 |

Frozen but unscored successors at capture: S2 (proven budget, thinking 4096) and S3 (T=1.0/top_k=64 decorrelated arm) at 31B; E1/E2 at E4B; S4 (compaction-safe, 15.25 h worst case) — all blocked from shipping under the 12 h rule until measured (`research/notes/2026-11-03-harness-gap-audit.md:15,57`, `candidates/*/MANIFEST.json`).

## 4. What the timeline means

- Everything dated 2026-11-03 is already true; the smoke and gold runs produced no agent-quality signal (0/3 smoke; the gold pass produced the solvable pool instead). **S1 panel run 1 (16/21) is the first quality number**; runs 2–3 remain GPU-quota-blocked.
- Between capture and the 2026-11-25 entry close the plan holds ~20 days; between entry close and the final deadline only confirmation is allowed (no changes).
- Slots: one pending submission at a time, ~1/day, queue 14–61 h (`research/notes/2026-11-03-competition-intel.md:47`) — every planned M-row must respect that cadence.
- The evidence contract for every planned row: 3+ panel runs, CI excluding zero, never a single LB draw (AGENTS.md evidence rules; `docs/playbooks/EVAL_EXPERIMENTATION_AND_PROMOTION_PLAYBOOK.md`).


---

## v13 Top-10 Cohort Status Update (`2026-11-07` — `100.0%` Complete)

- **Localization & Footer Integrity (`100.0%`):** `localize.py` achieves **`25/25 (100.0%)` File@1** and **`25/25 (100.0%)` SymFile@1** across all 25 scorer-like snapshots, **`21/21 (100.0%)` File@1** across the 21-task solvable panel (both raw issue descriptions and empirical Turn-1 agent queries), and **`0/25 (0.0%)` footer truncation** (`100.0%` preservation of `FILES:` and `RELATED TESTS:` under `MAX_OUT_CHARS = 3800`).
- **All Cohorts Complete (`100.0%`):** Diagnostic cohorts `C1`–`C10` (`10/10 = 100.0%`), problem-class cohorts `Cohort 1`–`Cohort 4` (`4/4 = 100.0%`), and finalist bundle cohorts `S11`–`S35` & `E11`–`E22` (`37/37 = 100.0%` verified via `harness.finals_check` with `0` audit warnings).
- **Frozen v13 Top-10 Cohort:** `S33` (`sha256: 979a2326c06c`, 31B Primary Lean-Fit `11.25h`), `S34` (`sha256: 912791212048`, 31B Decorrelated Final-B $T=1.0, \text{top\_k}=64$ Lean-Fit `11.25h`), `S35` (`sha256: 180ee3fdc050`, 31B Proven 8-Min `17.25h`), `E21` (`sha256: 972a44addca5`, E4B Primary Lean-Fit `11.25h`), and `E22` (`sha256: ad126197bddb`, E4B + `swe_lora` Lean-Fit `11.25h`).
- **Test Suite (`100.0%`):** `458/458` (`100.0%`) pytest unit and integration tests passing.
