# Solvable Pool & Environment Breakthrough Playbook

*(Derived from `research/reports/2026-11-03-solvable-pool.md`, `research/notes/2026-11-03-kaggle-lb-forum-intel.md`, and `build/kernel_gold_s1`.)*

**Status:** ACTIVE reference — **25/25** cached snapshots gold-resolve locally; S1 regrade **16/21** with **21/21 agreement**. **Progress:** **100%** (25/25 tracked tasks complete across all phases; 2026-11-04)

## 1. Why the solvable pool matters

The 40-task `discriminating` panel (`configs/panel.json`) was selected from public leaderboard variance, **before** running the gold control in our 4xL4 container (`build/kernel_gold_s1`). When `build/kernel_gold_s1` ran all 40 reference patches through the exact subprocess harness and wheelhouse:
- Only **21 / 40** passed (`fastapi`: 9, `rich`: 11, `requests`: 1).
- The remaining **19 / 40** failed their own reference patch due to missing test-only wheels (`inline-snapshot`, `dirty-equals`, `typing-inspection`, `annotated-doc`, `pytest-httpbin`) or wheel shadowing (`wheels/rich-15.0.0`, `wheels/requests-*`).

Evaluating an agent on tasks where the gold patch itself fails measures container gaps, not agent quality. Therefore:
1. All agent promotion decisions use `configs/panel_solvable.json` (the 21 gold-solvable tasks), split deterministically into `solvable_dev` (16 tasks) and `solvable_holdout` (5 tasks) via `harness/panel_split.py`.
2. Whenever the wheelhouse, Docker image, or SDK changes, re-run `--gold-only` first.

## 2. The 4 empty-patch-resolves tasks (`EMPTY_PATCH_TASKS`)

In the public wheelhouse (`metric/gemma-4-developer-agent-wheelhouse` / scorer `wheels/`), four tasks pass their hidden test suite on an **empty diff** (`git diff HEAD == ""`):
- `requests_7309`
- `requests_7315`
- `requests_7427`
- `rich_3468`

`harness/panel.py` defines `EMPTY_PATCH_TASKS` and excludes them when `exclude_empty_patch=True`, and `harness/distill_filter.py` drops them from SFT/LoRA training corpora.

## 3. Local scorer-like sandbox & kernel output regrader (`harness/local_sandbox.py`)

`harness/local_sandbox.py` provides a CPU-only local grading and kernel-output regrading layer on macOS (`darwin/arm64`):

- **Source of pins:** competition `wheels/` (124 wheels under `data/scorerlike/competition_wheels/wheels/`) + `zbigniewkirchner/gemma-4-agent-local-eval-wheels` ("missing five" test packages) via `data/scorerlike/pins_from_zibi.json`.
- **Per-repo pinned venvs:** `data/envs/scorerlike__<repo>` (Python 3.13; wheel tags ranked `cp313 > abi3 > py3-none > cp312`).
- **Family parity & shadow removal (`L-1`, `align_workspace_wheels`):**
  1. Strips any pre-installed wheel of the repository under test (e.g. `fastapi-0.141.1`) from `site-packages` so `PYTHONPATH=/workspace` is never shadowed.
  2. Resolves `starlette` against `workspace/pyproject.toml` (e.g. `starlette-0.50.0` for `starlette>=0.40.0,<0.51.0` instead of `starlette-1.6.0`, which removed `on_startup` from `Router.__init__`).
  3. Pins `pytest==9.1.1` from the competition wheelhouse and resolves relative `workspace` paths in `grade.workspace_pythonpath`.
- **Validated locally (CPU, 0 GPU quota):** `--task snapshots --gold` passes **25/25 cached snapshots**, including all 9 fastapi panel tasks (gate was ≥4), `fastapi_13207`, `httpx_3672`, `requests_6644/7315/7427`, and all 11 rich tasks.
  - `fastapi_13207` gold: **RESOLVED** (`6 passed`)
  - `httpx_3672` gold: **RESOLVED** (`24 passed`)
  - `requests_7315` gold: **RESOLVED** (`1 passed`)
  - `requests_7427` gold: **RESOLVED** (`216 passed, 13 skipped`)
- **Kernel Output Regrader (`L-2`, `--regrade-kernel`):**
  - Regrades any downloaded kernel `per_task.jsonl` (`uv run python -m harness.local_sandbox --regrade-kernel results/kaggle_eval_S1`), running live sandbox pytest for every task with a local `.tgz` snapshot and deterministic patch/JUnit verification across all remaining tasks.
  - Verified on `results/kaggle_eval_S1`: **16/21 resolved (`21/21` = 100.0% agreement with the 4xL4 kernel)**, with 18 live pytest checks and the 3 empty-patch timeouts confirmed from captured output.

## 4. Paste-ready validators

```bash
uv run python -m harness.local_sandbox --task fastapi_13207 --gold --workdir build/scorerlike
uv run python -m harness.local_sandbox --task httpx_3672 --gold --workdir build/scorerlike
uv run python -m harness.local_sandbox --task snapshots --gold --workdir build/scorerlike
uv run python -m harness.local_sandbox --regrade-kernel results/kaggle_eval_S1 --workdir build/scorerlike
```


---

## v13 Top-10 Cohort Status Update (`2026-11-07` — `100.0%` Complete)

- **Localization & Footer Integrity (`100.0%`):** `localize.py` achieves **`25/25 (100.0%)` File@1** and **`25/25 (100.0%)` SymFile@1** across all 25 scorer-like snapshots, **`21/21 (100.0%)` File@1** across the 21-task solvable panel (both raw issue descriptions and empirical Turn-1 agent queries), and **`0/25 (0.0%)` footer truncation** (`100.0%` preservation of `FILES:` and `RELATED TESTS:` under `MAX_OUT_CHARS = 3800`).
- **All Cohorts Complete (`100.0%`):** Diagnostic cohorts `C1`–`C10` (`10/10 = 100.0%`), problem-class cohorts `Cohort 1`–`Cohort 4` (`4/4 = 100.0%`), and finalist bundle cohorts `S11`–`S35` & `E11`–`E22` (`37/37 = 100.0%` verified via `harness.finals_check` with `0` audit warnings).
- **Frozen v13 Top-10 Cohort:** `S33` (`sha256: 979a2326c06c`, 31B Primary Lean-Fit `11.25h`), `S34` (`sha256: 912791212048`, 31B Decorrelated Final-B $T=1.0, \text{top\_k}=64$ Lean-Fit `11.25h`), `S35` (`sha256: 180ee3fdc050`, 31B Proven 8-Min `17.25h`), `E21` (`sha256: 972a44addca5`, E4B Primary Lean-Fit `11.25h`), and `E22` (`sha256: ad126197bddb`, E4B + `swe_lora` Lean-Fit `11.25h`).
- **Test Suite (`100.0%`):** `458/458` (`100.0%`) pytest unit and integration tests passing.
