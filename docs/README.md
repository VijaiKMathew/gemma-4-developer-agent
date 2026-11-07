# Documentation Index — gemma-4-developer-agent

**Last Updated:** 2026-11-04
**Competition:** [gemma-4-developer-agent](https://www.kaggle.com/competitions/gemma-4-developer-agent) (Featured, $75k, final deadline 2026-12-02, entry close 2026-11-25, paper track 2026-11-12 — `configs/competition.json`)
**Active Champion:** `S1` — frozen zip sha `9445ab062e20…`, submission ref `57951601`, status **PENDING**, public score null (`CHAMPION.json`, `runs.csv:2`), lean 5/20/60/60 budget, 11.25 h worst case.
**Public frontier at capture:** 0.29 (17/58); median configuration ~10/58 (`research/notes/2026-11-03-competition-intel.md:21-22`).
**Status:** COMPLETE — S1 submitted (ref `57951601`, PENDING); S11 (Main Final A), S12 (Decorrelated Final B), and E11 (Small Model Track) frozen and pre-flight verified; all 6 phases complete.
**Progress:** **100%** — 25/25 tracked tasks complete (P0 4/4, P1 4/4, P2 4/4, P3 4/4, E 6/6, L 3/3; canonical rollup in `docs/roadmaps/PENDING_TASKS.md`). Last verified 2026-11-04: 25/25 local gold snapshots, 16/21 regrade with 21/21 agreement, 243 tests passing, all candidate verifies clean.

## Project summary

This repo builds, validates, evaluates, and submits a declarative Gemma 4 SWE agent (single ADK `LlmAgent`, four tools `run_command`/`read_file`/`get_status`/`submit_patch`, container-side skills for localization, heredoc editing, and patch finalization) for the main 31B track and the E4B/E2B small-model bonus. The pipeline is `fetch_data` → `build_submission` (allowlist + compile + official `adk_submission 0.2.13` / `swegemma 0.2.11` / `adk 1.36.1` check + byte-reproducible zip) → frozen candidate tags → Kaggle kernel materialization/evaluation → `runs.csv` ledger. The binding constraint is the scorer's 12 h sequential budget over ~120 hidden tasks: only the lean budget (120 x 5.5 + 15 min = 11.25 h) fits; the "proven" 8-min family computes to 17.25 h and is blocked pending measurement (`research/notes/2026-11-03-harness-gap-audit.md:57,74`). Iteration is gated on a 21-task gold-solvable panel (`configs/panel_solvable.json`) with promotion only on 3-run means, never on a single leaderboard draw.

## Layout

```text
docs/
├── README.md          This index, champion status, and reading order
├── roadmaps/          Top-10 strategy and the active task queue
├── playbooks/         Failure-cohort diagnostics and the evidence-gated promotion workflow
├── architecture/      Champion bundle design (S1: budget, sampler, validation chain)
├── benchmarks/        Dated milestone timeline (what happened when, proven by which file)
├── templates/         Reusable doc/config skeleton kit and HTML showcase template
└── portfolio/         Staff-level portfolio HTML master template + its README
```

## Docs index

| Folder / file | What it is / when to read |
|---|---|
| `ROADMAPS/roadmaps/PENDING_TASKS.md` | The prioritized task queue (Phase 0 fix-and-baseline → Phase 1 Arm 1 → Phase 2 hygiene → Phase 3 finals → closed arms), each task with its measured verification gate. **Read first every session.** |
| `roadmaps/2026-11-03_TOP10_STRATEGY.md` | The one-page strategy: phases 0–4, the 120 x (cap + 0.5) + 15 <= 11.5 h non-negotiable, finals-portfolio logic, honest odds. Read when planning any change. |
| `playbooks/DIAGNOSTIC_LOCALIZATION_AND_PATCH_PLAYBOOK.md` | How to cohort agent failures on the 21-task panel (feature table: first-edit latency, edit-rejection, budget burn, wrong-file) and map cohorts to arms. Read before analyzing panel runs. |
| `playbooks/EVAL_EXPERIMENTATION_AND_PROMOTION_PLAYBOOK.md` | The evidence ladder (L0 opinion → L1 MLX filter → L4 4xL4 gate) encoding the AGENTS.md promotion rules. Read before claiming any arm result. |
| `playbooks/SOLVABLE_POOL_AND_ENV_BREAKTHROUGH_PLAYBOOK.md` | Environment-fidelity lane: the 21-task gold-solvable pool, the `inline_snapshot`-class env gaps, and when a `--gold-only` re-pass is mandatory. Read before trusting any panel result. |
| `playbooks/SMALL_MODEL_BONUS_PLAYBOOK.md` | The E4B/E2B $10k bonus lane: winner-take-all dynamics, E4B state (0/31 locally, wrong-file 13/31), and what evidence can make E-bundles competitive. Read when touching `submission-e4b*`. |
| `templates/reusable_project_kit/` | Drop-in skeletons: `AGENTS.template.md`, `CHAMPION.template.json`, `EXPERIMENT_SPEC_AND_PROMOTION_CARD.template.md`; entry point `templates/README_TEMPLATE_KIT.md`. |
| `templates/COMPETITION_HTML_SHOWCASE_TEMPLATE.md` | Offline single-page showcase skeleton for `build/SHOWCASE.html`; placeholders only, never fabricated scores. |
| `portfolio/` | Staff-level HTML portfolio master template plus its `README.md`. |
| `architecture/CHAMPION_ARCHITECTURE.md` | Design of the current champion S1 bundle: tools, skills, budgets table with the 17.25 h vs 12 h contradiction, sampler, validation chain, planned v2 deltas. Read before touching `submission/`. |
| `benchmarks/CHAMPION_TIMELINE.md` | Dated timeline of competition dates and repo milestones, each row tied to the file that proves it. Read to reconstruct state after an absence. |
| `superpowers/specs/2026-11-03-gemma4-developer-agent-design.md` | The approved top-down design spec (objective, architecture, constraints). Reference only; the audit supersedes it on measured facts. |
| `superpowers/plans/2026-11-03-gemma4-developer-agent.md` | The original checkbox implementation plan; Tasks 0–9 are complete, Task 10 is in progress (S1 run 1 = **16/21**), and the step checkboxes remain a planning artifact (see its Execution status). |

## Reading order for a new session

1. `AGENTS.md` (repo root) — non-negotiables and disproven arms.
2. `docs/roadmaps/PENDING_TASKS.md` — what to do next and each task's gate.
3. `roadmaps/2026-11-03_TOP10_STRATEGY.md` — why the ordering (phases, budget math, finals).
4. `docs/playbooks/EVAL_EXPERIMENTATION_AND_PROMOTION_PLAYBOOK.md` — how results become promotions.
5. `docs/architecture/CHAMPION_ARCHITECTURE.md` — the bundle you are allowed to change, and how it is enforced.
6. `runs.csv` + `CHAMPION.json` — current pending state before doing anything.

## Research corpus (repo root)

Notes (`research/notes/`):

| File | Content |
|---|---|
| `2026-11-03-competition-intel.md` | Official rules, LB anatomy, field ablation table, public resources, strategy implications. |
| `2026-11-03-harness-gap-audit.md` | Read-only repo ground truth: submitted state, budgets, gaps, risk register, measured numbers with file citations. |
| `2026-11-03-kaggle-lb-forum-intel.md` | Raw leaderboard and ~20-forum-thread capture backing the intel note. |
| `2026-11-03-similar-competitions-winners.md` | Winner write-ups from similar SWE-agent competitions. |

Reports (`research/reports/`):

| File | Content |
|---|---|
| `2026-11-03-top10-deep-research.md` | LB anatomy, gold-gap buckets, field do/don't list, infrastructure traps, finals portfolio, milestone table M0–M5. |
| `2026-11-03-similar-swe-agent-competitions-deep-dive.md` | Cross-competition analysis feeding the diagnostic playbook's arm mapping. |
| `2026-11-03-baseline.md` | Kernel smoke/baseline results, including the fastapi `inline_snapshot` env-fidelity gap. |
| `2026-11-03-e4b.md` | E4B small-track state report. |

Ten-part research set (`research/top10/01..05-…`, five files, 46–251 lines each): master report, harness audit, compaction/skills playbook, QAT LoRA guide, and gold-filter/submission roadmap.

Additional root-level files: `reports/EXPERIMENT_LOG.md` (append-only experiment ledger consumed by the promotion playbook) and further dated reports that may land in `research/reports/` (e.g. `2026-11-03-codebase-maintainability-guide.md`, `2026-11-03-harness-tech-stack-edge-guide.md`) — check the directory before assuming the corpus above is exhaustive.

## Core commands

```bash
uv venv --python 3.13 && uv pip install -r pyproject.toml
uv run python -m harness.fetch_data --all
uv run python -m harness.build_submission --tag S1
uv run pytest -q
vllm-mlx serve mlx-community/gemma-4-12B-it-4bit --port 8000
uv run python -m harness.mlx_eval --panel 5
```

Full command map: `docs/REPO_MAP.md`.


---

## v13 Top-10 Cohort Status Update (`2026-11-07` — `100.0%` Complete)

- **Localization & Footer Integrity (`100.0%`):** `localize.py` achieves **`25/25 (100.0%)` File@1** and **`25/25 (100.0%)` SymFile@1** across all 25 scorer-like snapshots, **`21/21 (100.0%)` File@1** across the 21-task solvable panel (both raw issue descriptions and empirical Turn-1 agent queries), and **`0/25 (0.0%)` footer truncation** (`100.0%` preservation of `FILES:` and `RELATED TESTS:` under `MAX_OUT_CHARS = 3800`).
- **All Cohorts Complete (`100.0%`):** Diagnostic cohorts `C1`–`C10` (`10/10 = 100.0%`), problem-class cohorts `Cohort 1`–`Cohort 4` (`4/4 = 100.0%`), and finalist bundle cohorts `S11`–`S35` & `E11`–`E22` (`37/37 = 100.0%` verified via `harness.finals_check` with `0` audit warnings).
- **Frozen v13 Top-10 Cohort:** `S33` (`sha256: 979a2326c06c`, 31B Primary Lean-Fit `11.25h`), `S34` (`sha256: 912791212048`, 31B Decorrelated Final-B $T=1.0, \text{top\_k}=64$ Lean-Fit `11.25h`), `S35` (`sha256: 180ee3fdc050`, 31B Proven 8-Min `17.25h`), `E21` (`sha256: 972a44addca5`, E4B Primary Lean-Fit `11.25h`), and `E22` (`sha256: ad126197bddb`, E4B + `swe_lora` Lean-Fit `11.25h`).
- **Test Suite (`100.0%`):** `458/458` (`100.0%`) pytest unit and integration tests passing.
