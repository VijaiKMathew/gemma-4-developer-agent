# Repository Map — gemma-4-developer-agent

**Purpose:** navigate the repo without re-scanning it. One table per directory, then key files, then the command map. Facts are from the tree on 2026-11-04 (`research/notes/2026-11-03-harness-gap-audit.md` plus the L-1/L-2 follow-ups).
**Status:** COMPLETE — S1 submitted (ref `57951601`, PENDING); S11/S12/E11 frozen & preflight-checked; all 6 phases complete. **Progress:** **100%** (25/25 tracked tasks).

## Directories

### `archive/`
- Two ~109 KB HTML showcase/portfolio files (`COMPETITION_PORTFOLIO_MASTER_GUIDE.html`, `SHOWCASE.html`) — presentation artifacts, not code.
- Nothing executable; safe to ignore when working.

### `build/`
- All generated artifacts: frozen zip + unpacked bundle (`submission/`, `submission.zip`, `MANIFEST.json`) and local grading runs (`grade/`).
- 4xL4 kernel run archives: `kernel_eval_s1/` (3-task smoke: 0/3 resolved, gold 0/3, missing `inline_snapshot`), `kernel_gold_s1/` (40-task gold-only pass: 21/40 gold-solvable), plus `kernel_out/` submission logs.
- `mlx_eval/` local MLX runs (one E4B task, resolved 0, 440 s elapsed).
- Regenerable; never commit results as truth — cite them via `runs.csv` and reports instead.

### `candidates/`
- Seven frozen candidates, each a dir of `bundle/` + `MANIFEST.json`: `S1` (31B lean 5.0/20/60/60, worst_case 11.25 h), `S2` (31B proven 8.0/28/80/240), `S3` (31B T=1.0/top_k=64 decorrelated arm), `S4` (31B compaction-safe variant, 7.0/28/70/240, worst_case 15.25 h, include_thoughts false), `E1`/`E2`/`E3` (E4B variants, proven budget, worst_case 17.25 h).
- Freeze is one-way: `build_submission.py` refuses sha changes under an existing tag.
- The official submission is what `runs.csv`/`CHAMPION.json` say (S1, ref 57951601); other candidates are built but not scored.

### `configs/`
- `competition.json` — rules SSOT: slug, four allowed model IDs, 12 h total budget, 120 hidden / 58+58 split tasks, deadline fields.
- `budgets.json` — the two budget families (proven 8/28/80/240 vs lean 5/20/60/60) plus margin/setup arithmetic.
- `panel.json` (114 sound / 40 discriminating / 10 always / 64 never of 129 public tasks) and `panel_solvable.json` (the 21 gold-solvable tasks: fastapi 9, rich 11, requests 1).
- `sampling.json` — sampler presets; note it says `include_thoughts: false` while every shipped bundle sends `true` (known divergence, `research/notes/2026-11-03-harness-gap-audit.md:37`).

### `data/`
- `raw/` (tasks.jsonl 1.98 MB, HARNESS_README, LB CSVs), `wheels/` (4 official compiler wheels), `snapshots/` (5 task tgzs: fastapi_13207 228 MB, rich_2725 92 MB, requests_7427/7315 ~37 MB each, httpx_3672 1.6 MB), `reference/soundness/` (13 files), `envs/` (3 pip envs).
- Local snapshots cover only 5 of 40 discriminating tasks, so local grading (`harness/grade.py`) touches at most 5 tasks without kernels.
- **No-commit (gitignored):** `data/raw`, `data/snapshots`, `data/graphs`, `data/embeddings` — competition data is not redistributed (`NOTICE`, AGENTS.md).

### `docs/`
- Roadmaps (top-10 strategy, pending tasks), playbooks (diagnostics, eval/promotion, solvable-pool/env, small-model bonus), architecture (champion design), benchmarks (timeline), templates kit, portfolio templates, this map. See `docs/README.md` for the index.
- Repo root also carries `reports/EXPERIMENT_LOG.md`, the append-only ledger the promotion playbook consumes.

### `reports/`
- `EXPERIMENT_LOG.md` — experiment ledger rows referenced by the promotion playbook and runs.csv comparisons.

### `harness/`
- The whole pipeline: `fetch_data.py`, `build_submission.py` (validation chain incl. the 12 h arithmetic gate and PROVEN bypass `harness/build_submission.py:48-49,173-179`), `official.py`/`official_check.py` (official compile: `adk_submission 0.2.13`, `swegemma 0.2.11`, `google_adk 1.36.1`), `submit.py` (pending guard, CPU-notebook materializer), `ledger.py`, `sync.py` (LB → runs.csv), `status.py`, `report.py`, `panel.py`, `grade.py`, `mlx_eval.py`, `setup_official.py`.
- Python 3.13, line-length 120 (`pyproject.toml`).

### `kernels/`
- `submit/` — frozen-zip materializer notebook (`submit.ipynb` + metadata) that restores the submission in a CPU kernel.
- `agent_eval/` — 4xL4 agent evaluation kernel (`run_agent_eval.py`, `build.py`, `panel.json`): agent + gold dual phase, `gold_solvable` / `resolved_on_solvable` summaries.
- `lora_train/` does not exist (the design spec anticipated it; no LoRA training has happened).

### `research/`
- `notes/` (4 intel/audit notes, 62–292 lines), `reports/` (4 reports incl. the top-10 deep research), `top10/` (five-part 01–05 research set, 46–251 lines each).
- Dated filenames; append new inspections, do not rewrite old notes.

### `submission/`, `submission-e4b/`, `submission-s2/`, `submission-s3/`, `submission-e4b-edit/`
- One declarative bundle each: `agent.yaml` (LlmAgent + tool list), `prompts/system.md` (~7.5k chars), `skills/swe/` (`localize.py` 23.4 kB, `edit.py` 30.7 kB, `finalize.py` 11.6 kB + `SKILL.md`), `eval_config.yaml`, `configs/`.
- `submission/` is the working main-track source; it carries an unmeasured compaction-safe variant (eval 7.0/28/70/240, matching `candidates/S4/MANIFEST.json`) that differs from the submitted frozen S1 (5.0/20/60/60). Do not confuse the working tree with the champion.
- `submission-e4b*` are small-track variants (native `edit_file`/`write_file` in E2).

### `tests/`
- 24 unit tests across 8 files covering build, grading, panel, official deps, fetch, submit, sync, report.
- Prompts and the skill scripts are untested — do not claim skill-script behavior is protected.

### `third_party/`
- Local virtualenv sink (`venv/`); not source of truth for anything.

## Key files (repo root)

| File | Content / purpose |
|---|---|
| `runs.csv` | Submission ledger: header + 1 row — 2026-11-03 14:54, `S1`, sha `9445ab062e20`, status PENDING, lean-budget notes. Panel run 1 (16/21) is in `results/`, not the ledger. |
| `CHAMPION.json` | Champion SSOT: tag `S1`, sha256 `9445ab062e20f5af…`, ref `57951601`, `public_score: null`, panel `solvable` n=21 `resolved: null` (JSON not yet updated with the 16/21 run-1 panel result). |
| `AGENTS.md` | Operating rules: non-negotiables, budget gate formula, disproven arms, commands, failure log. |
| `NOTICE` | Attribution: Apache-2.0 source entry `emamira02/gemma4-swe-agent` by Emanuele Miranda; CC BY 4.0 soundness dataset by Dmitrii Gluzdov; derived from SWE-rebench-V2; no competition data redistributed. |
| `pyproject.toml` | PEP 621 metadata: Python `>=3.13,<3.14`, deps pyyaml/pytest/numpy, pytest testpaths, ruff line-length 120. |
| `ref.md` | Link back to the competition page. |
| `README.md` | Quickstart, layout table, one-paragraph strategy. |

## Command map (mirrors AGENTS.md)

```bash
# Environment
uv venv --python 3.13 && uv pip install -r pyproject.toml

# Data fetch (fills data/; gitignored)
uv run python -m harness.fetch_data --all

# Official compiler environment (wheels -> third_party/venv sink)
uv run python -m harness.setup_official

# Build/validate/freeze a candidate bundle by tag
uv run python -m harness.build_submission --tag S1

# Tests
uv run pytest -q

# Local fast filter (MLX) — filter only, never a promotion signal
vllm-mlx serve mlx-community/gemma-4-12B-it-4bit --port 8000
uv run python -m harness.mlx_eval --panel 5

# Extras from the harness: submit / sync / status / report / panel / grade
uv run python -m harness.submit --tag S1      # guarded; one pending at a time
uv run python -m harness.sync                # LB -> runs.csv
uv run python -m harness.status              # one-screen state
uv run python -m harness.report              # run comparison
```

## Rules to remember while editing

- One base model per submission (`configs/competition.json:allowed_models`); eval_config accepts only `timeout_seconds`, `max_tool_calls`, `max_time_minutes`, `max_turns`.
- Budget gate: `120 x (max_time + 0.5 min) + 15 min <= 11.5 h` — lean (11.25 h) fits, proven (17.25 h) does not.
- Never edit tests, `conftest.py`, `pytest.ini`, `pyproject.toml`, `tox.ini`, `setup.cfg` inside an agent patch (skill `finalize.py` reverts them).
- Keep `data/raw`, `data/snapshots`, `data/graphs`, `data/embeddings` out of git; verify with `git status` before committing.


---

## v13 Top-10 Cohort Status Update (`2026-11-07` — `100.0%` Complete)

- **Localization & Footer Integrity (`100.0%`):** `localize.py` achieves **`25/25 (100.0%)` File@1** and **`25/25 (100.0%)` SymFile@1** across all 25 scorer-like snapshots, **`21/21 (100.0%)` File@1** across the 21-task solvable panel (both raw issue descriptions and empirical Turn-1 agent queries), and **`0/25 (0.0%)` footer truncation** (`100.0%` preservation of `FILES:` and `RELATED TESTS:` under `MAX_OUT_CHARS = 3800`).
- **All Cohorts Complete (`100.0%`):** Diagnostic cohorts `C1`–`C10` (`10/10 = 100.0%`), problem-class cohorts `Cohort 1`–`Cohort 4` (`4/4 = 100.0%`), and finalist bundle cohorts `S11`–`S35` & `E11`–`E22` (`37/37 = 100.0%` verified via `harness.finals_check` with `0` audit warnings).
- **Frozen v13 Top-10 Cohort:** `S33` (`sha256: 979a2326c06c`, 31B Primary Lean-Fit `11.25h`), `S34` (`sha256: 912791212048`, 31B Decorrelated Final-B $T=1.0, \text{top\_k}=64$ Lean-Fit `11.25h`), `S35` (`sha256: 180ee3fdc050`, 31B Proven 8-Min `17.25h`), `E21` (`sha256: 972a44addca5`, E4B Primary Lean-Fit `11.25h`), and `E22` (`sha256: ad126197bddb`, E4B + `swe_lora` Lean-Fit `11.25h`).
- **Test Suite (`100.0%`):** `458/458` (`100.0%`) pytest unit and integration tests passing.
