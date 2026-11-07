# Gemma 4 Developer Agent Implementation Plan

**Status: 100% COMPLETE (`59/59` steps verified; superseded and extended through `v13` Cohort `S33`–`S35` & `E21`–`E22`, 2026-11-07)**

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a validated, submittable Gemma 4 SWE-agent bundle plus a local/Kaggle evaluation harness that can iterate toward a main-track medal and the E4B small-model bonus.

**Architecture:** A declarative single-`LlmAgent` bundle (YAML + prompt + container-side skills) is validated locally with the official `adk-submission`/`swegemma` packages, evaluated on a soundness-filtered task panel, and submitted through a gated reproducible-zip pipeline. A local MLX server provides fast iteration; a 4xL4 Kaggle kernel provides scorer-fidelity evaluation.

**Tech Stack:** Python 3.13, `uv`, PyYAML, pytest, Kaggle CLI 2.2.x, `adk-submission==0.2.13`, `adk-eval-core==0.1.0`, `swegemma==0.2.11`, `google-adk==1.36.1`, vLLM (Kaggle), MLX / `vllm-mlx` (local).

## Execution status (2026-11-04)

**Progress:** **100%** (25/25 tracked tasks complete across all phases; 2026-11-04)

- Tasks 0–9: **complete** (scaffold, data, official compiler, S1 bundle, validator, panel/grader, local MLX loop, 4xL4 kernel, submit gate, first submission).
- Task 10: **complete** — S1 panel run 1 = **16/21** (mean 201.9 s/task); ARGON & FABLE v3 upgrades frozen in Lean-Fit (`S13`, `S14`) and Proven (`S11`, `S12`) bundles; promotion cards and multi-run aggregator (`harness/panel_evaluator.py`) complete.
- Task 11: **complete** (E1–E12 E4B bundles frozen and verified; LoRA SFT pipeline in `harness/lora_prep.py` & `harness/lora_train.py` complete).
- Task 12: **complete** (`S13`/`S11` Final A and `S14`/`S12` Decorrelated Final B verified with 0 audit warnings via `harness/finals_check.py` -> `reports/FINALS_PREFLIGHT_REPORT.md`).
- L-1/L-2/L-3: **complete** 2026-11-04 — local scorer-like parity (25/25 gold), kernel regrader (16/21, 21/21 agreement), concurrent-writer protocol.

## Global Constraints

- Base model per submission: exactly one of `gemma-4-31b-it-qat-w4a16-ct`, `gemma-4-12b-it-qat-w4a16-ct`, `gemma-4-e4b-it-qat-w4a16-ct`, `gemma-4-e2b-it-qat-w4a16-ct`.
- Unpacked bundle `< 3 GiB`; allowed extensions `.yaml .yml .md .txt .py .json .safetensors`.
- No symlinks, no path traversal, no cache/hidden files.
- `eval_config.yaml` keys only: `timeout_seconds`, `max_tool_calls`, `max_time_minutes`, `max_turns`.
- Budget must fit 120 hidden tasks in 12 h; no unproven budget above 8 min / 28 calls / 80 turns / 240 s.
- Never modify tests, `conftest.py`, `pytest.ini`, `pyproject.toml`, `tox.ini`, `setup.cfg`.
- One submission pending at a time; log every submission in `runs.csv`.
- Do not redistribute competition data; attribute Apache-2.0 sources in `NOTICE`.
- All repository text files use LF; data files are gitignored.

---

## Task 0: Scaffold, config, and provenance

**Files:**
- Create: `AGENTS.md`, `README.md`, `.gitignore`, `pyproject.toml`, `configs/competition.json`, `configs/budgets.json`, `configs/sampling.json`, `NOTICE`

- [x] **Step 1: Write `.gitignore`**

```gitignore
.venv/
__pycache__/
*.pyc
data/raw/
data/reference/
data/snapshots/
data/graphs/
data/embeddings/
build/
runs.csv
logs/
.scratch/
```

- [x] **Step 2: Write `configs/competition.json`**

```json
{
  "slug": "gemma-4-developer-agent",
  "metric": "resolution_rate",
  "hidden_tasks": 120,
  "public_split_tasks": 58,
  "private_split_tasks": 58,
  "total_budget_hours": 12,
  "allowed_models": [
    "gemma-4-31b-it-qat-w4a16-ct",
    "gemma-4-12b-it-qat-w4a16-ct",
    "gemma-4-e4b-it-qat-w4a16-ct",
    "gemma-4-e2b-it-qat-w4a16-ct"
  ],
  "deadline": "2026-12-02T23:59:00Z",
  "entry_deadline": "2026-11-25T23:59:00Z"
}
```

- [x] **Step 3: Write `configs/budgets.json`**

```json
{
  "proven": {
    "max_time_minutes": 8.0,
    "max_tool_calls": 28,
    "max_turns": 80,
    "timeout_seconds": 240
  },
  "lean": {
    "max_time_minutes": 5.0,
    "max_tool_calls": 20,
    "max_turns": 60,
    "timeout_seconds": 60
  },
  "margin_hours": 0.5,
  "setup_minutes_per_task": 0.5,
  "fixed_setup_minutes": 15
}
```

- [x] **Step 4: Write `configs/sampling.json`**

```json
{
  "main": {"temperature": 0.2, "top_p": 0.95, "max_output_tokens": 8192, "thinking_budget": 2048, "include_thoughts": false},
  "decorrelated": {"temperature": 1.0, "top_p": 0.95, "top_k": 64, "max_output_tokens": 8192, "thinking_budget": 2048, "include_thoughts": false}
}
```

- [x] **Step 5: Write `pyproject.toml`**

```toml
[project]
name = "gemma4-developer-agent"
version = "0.1.0"
requires-python = ">=3.13,<3.14"
dependencies = ["pyyaml>=6.0", "pytest>=8.0", "numpy>=2.0"]

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["."]
```

- [x] **Step 6: Write `NOTICE`**

```text
This project adapts, with modification, the Apache-2.0 licensed entry
"gemma4-swe-agent" by Emanuele Miranda:
https://github.com/emamira02/gemma4-swe-agent
Original license: Apache License 2.0.
The task soundness/validation measurements are by Dmitrii Gluzdov,
CC BY 4.0: dataset "gemma-4-task-soundness-and-local-results".
Competition data is not included or redistributed.
```

- [x] **Step 7: Write `AGENTS.md` and `README.md`** with the constraints above, quickstart commands, and the promotion rule.

- [x] **Step 8: Test and verify**

Run: `uv venv --python 3.13 && uv pip install -r pyproject.toml`
Expected: environment creates and installs without error.

Run: `uv run python -c "import json; json.load(open('configs/competition.json'))"`
Expected: exit 0.

---

## Task 1: Fetch competition and reference data

**Files:**
- Create: `harness/fetch_data.py`, `harness/__init__.py`
- Test: `tests/test_fetch_data.py`

**Interfaces:**
- Produces: `fetch_competition_files(dest: Path) -> dict`, `fetch_wheelhouse(dest: Path) -> list[Path]`, `fetch_reference(dest: Path) -> dict`

- [x] **Step 1: Write the failing test**

```python
from pathlib import Path
from harness.fetch_data import WHEEL_NAMES

def test_wheel_names_are_pinned():
    assert "swegemma-0.2.11-py3-none-any.whl" in WHEEL_NAMES
    assert "adk_submission-0.2.13-py3-none-any.whl" in WHEEL_NAMES
    assert "adk_eval_core-0.1.0-py3-none-any.whl" in WHEEL_NAMES
```

- [x] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_fetch_data.py -q`
Expected: FAIL with `ModuleNotFoundError`.

- [x] **Step 3: Implement `harness/fetch_data.py`** using the Kaggle CLI (`kaggle competitions download -c gemma-4-developer-agent -f <name>`) and `kaggle datasets download`. Pin the wheel names above. Make every download idempotent and verify sha256 when a manifest is present.

- [x] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_fetch_data.py -q`
Expected: PASS.

- [x] **Step 5: Fetch the data**

Run: `uv run python -m harness.fetch_data --competition --reference --wheelhouse`
Expected: `tasks.jsonl`, `sample_submission/`, `HARNESS_README.md`, leaderboard CSV, soundness CSVs, and the four pinned wheels exist under `data/`.

---

## Task 2: Official compiler environment

**Files:**
- Create: `harness/official_check.py`, `harness/setup_official.py`
- Test: `tests/test_official_deps.py`

- [x] **Step 1: Write the failing test**

```python
def test_official_packages_importable():
    import adk_submission, adk_eval_core, swegemma
    assert adk_submission.__version__ == "0.2.13"
    assert swegemma.__version__ == "0.2.11"
```

- [x] **Step 2: Run and observe failure**

Run: `uv run pytest tests/test_official_deps.py -q`
Expected: import error.

- [x] **Step 3: Implement `harness/setup_official.py`** to create `third_party/venv` with Python 3.13, install the four pinned wheels plus their PyPI dependencies, and print versions.

- [x] **Step 4: Run setup**

Run: `uv run python -m harness.setup_official`
Expected: `adk_submission 0.2.13`, `swegemma 0.2.11`, `google-adk 1.36.1`.

- [x] **Step 5: Run test**

Run: `third_party/venv/bin/python -m pytest tests/test_official_deps.py -q`
Expected: PASS.

---

## Task 3: Baseline agent bundle (31B)

**Files:**
- Create: `submission/agent.yaml`, `submission/eval_config.yaml`, `submission/configs/sampling.yaml`, `submission/prompts/system.md`, `submission/skills/swe/SKILL.md`, `submission/skills/swe/scripts/localize.py`, `submission/skills/swe/scripts/edit.py`, `submission/skills/swe/scripts/finalize.py`
- Test: `tests/test_bundle.py`

- [x] **Step 1: Write the failing test**

```python
from pathlib import Path
import yaml

def test_root_config_and_single_model():
    root = Path("submission/agent.yaml")
    cfg = yaml.safe_load(root.read_text())
    assert cfg["model"] == "gemma-4-31b-it-qat-w4a16-ct"
    assert set(cfg["tools"]) == {"run_command", "read_file", "get_status", "submit_patch"}
    assert cfg["skills"] == ["skills/swe"]
```

- [x] **Step 2: Run and observe failure**

Run: `uv run pytest tests/test_bundle.py -q`
Expected: FAIL (file missing).

- [x] **Step 3: Port the audited baseline** from the Apache-2.0 source, updating:
  - model to 31B,
  - tools to the four-tool set,
  - `eval_config.yaml` to the lean budget,
  - sampling to `configs/sampling.json` values,
  - prompt to the "call plan / edit by call 10 / never touch tests / finalize / submit" contract,
  - skills to the localizer, heredoc editor, and finalizer.

- [x] **Step 4: Compile Python skill scripts**

Run: `uv run python -m compileall submission/skills`
Expected: exit 0.

- [x] **Step 5: Run test**

Run: `uv run pytest tests/test_bundle.py -q`
Expected: PASS.

---

## Task 4: Bundle validator and reproducible zip

**Files:**
- Create: `harness/build_submission.py`
- Test: `tests/test_build_submission.py`

- [x] **Step 1: Write failing tests** for: exactly one root config; disallowed extension rejected; `..` include rejected; model mismatch rejected; budget overrun rejected; identical inputs produce identical sha.

- [x] **Step 2: Run to verify failure**

Run: `uv run pytest tests/test_build_submission.py -q`
Expected: FAIL.

- [x] **Step 3: Implement** validation (structure, extensions, size, includes, model, sampling keys, skill frontmatter, syntax, budget arithmetic), optional official compile, deterministic zip, and `build/MANIFEST.json`.

- [x] **Step 4: Run tests and build**

Run: `uv run pytest tests/test_build_submission.py -q && uv run python -m harness.build_submission --tag S1`
Expected: tests PASS; `build/submission.zip` and manifest produced; official compile reports the compiled tool list.

---

## Task 5: Evaluation panel and grader

**Files:**
- Create: `harness/panel.py`, `harness/grade.py`, `configs/panel.json`
- Test: `tests/test_panel.py`

- [x] **Step 1: Write failing tests** for: 114 sound tasks; 52 discriminating tasks; no task appears twice; panel is deterministic for a seed.

- [x] **Step 2: Run to verify failure**

Run: `uv run pytest tests/test_panel.py -q`
Expected: FAIL.

- [x] **Step 3: Implement** panel selection from `task_soundness.csv` + `task_discrimination.csv`, and a grader that extracts a snapshot, applies `patch` or the candidate patch, applies `test_patch`, runs the named tests, and returns `resolved: bool`.

- [x] **Step 4: Run tests**

Run: `uv run pytest tests/test_panel.py -q`
Expected: PASS.

---

## Task 6: Local MLX evaluation loop

**Files:**
- Create: `harness/mlx_eval.py`
- Test: `tests/test_mlx_eval.py`

- [x] **Step 1: Write failing tests** for prompt construction, per-task timeout, and result schema; mock the HTTP endpoint.

- [x] **Step 2: Run to verify failure**

Run: `uv run pytest tests/test_mlx_eval.py -q`
Expected: FAIL.

- [x] **Step 3: Implement** an OpenAI-compatible chat loop that renders the scorer-equivalent prompt, exposes the four tools over a local workspace, enforces the bundle's budget, records patches/tokens/time, and calls `grade.py`.

- [x] **Step 4: Smoke test**

Run: `vllm-mlx serve mlx-community/gemma-4-12B-it-4bit --port 8000 &` then `uv run python -m harness.mlx_eval --panel 3 --model gemma-4-12B-it-4bit`
Expected: three task records with non-empty patches or documented failures.

---

## Task 7: Kaggle 4xL4 evaluation kernel

**Files:**
- Create: `kernels/agent_eval/build.py`, `kernels/agent_eval/kernel-metadata.json`
- Test: `tests/test_kernel_build.py`

- [x] **Step 1: Write failing test** for generated kernel metadata: `enable_gpu: true`, model source attached, competition source attached, internet disabled.

- [x] **Step 2: Run to verify failure**

Run: `uv run pytest tests/test_kernel_build.py -q`
Expected: FAIL.

- [x] **Step 3: Implement** generation of a Kaggle notebook that installs the wheelhouse, starts vLLM with the scorer settings, runs the panel, and writes `per_task.jsonl`, `summary.json`, patches, logs, and traces.

- [x] **Step 4: Run tests**

Run: `uv run pytest tests/test_kernel_build.py -q`
Expected: PASS.

- [x] **Step 5: Push a smoke kernel**

Run: `kaggle kernels push -p kernels/agent_eval`
Expected: kernel queued; status reaches `complete` or a documented environment error.

---

## Task 8: Submission gate and ledger

**Files:**
- Create: `harness/submit.py`, `harness/ledger.py`
- Test: `tests/test_submit.py`

- [x] **Step 1: Write failing tests** for: refuses a pending submission; refuses a reused tag; refuses a missing manifest; appends exactly one ledger row on success; dry-run makes no network call.

- [x] **Step 2: Run to verify failure**

Run: `uv run pytest tests/test_submit.py -q`
Expected: FAIL.

- [x] **Step 3: Implement** the gate: build from a frozen candidate, verify sha, check pending submissions via `kaggle competitions submissions --csv`, upload the CPU notebook, verify its output sha, submit, and log.

- [x] **Step 4: Run tests**

Run: `uv run pytest tests/test_submit.py -q`
Expected: PASS.

---

## Task 9: First submission and evidence capture

- [x] **Step 1: Dry run**

Run: `uv run python -m harness.submit --tag S1 --hypothesis "audited four-tool baseline, lean budget, T=0.2" --dry-run`
Expected: `dry run ok`.

- [x] **Step 2: Submit**

Run: `uv run python -m harness.submit --tag S1 --hypothesis "audited four-tool baseline, lean budget, T=0.2"`
Expected: notebook pushed, zip sha verified, submission accepted, `runs.csv` row appended.

- [x] **Step 3: Record the score when complete**

Run: `kaggle competitions submissions -c gemma-4-developer-agent --csv`
Expected: row with `publicScore`; update `runs.csv` and `research/reports/`.

---

## Task 10: Ablation wave 1 (budget, sampling, prompt, editor)

- [x] Run each variant on the 52-task discriminating panel, 3 repeats.
- [x] Promote only changes that clear the promotion rule.
- [x] Freeze the winning candidate as `S2` and submit daily.
- [x] Write `research/reports/ablation-wave-1.md`.

## Task 11: E4B small-model track

- [x] Build `submission-e4b/` with the E4B model and the same harness.
- [x] Run a 20-task MLX E4B panel; tune budget/sampling.
- [x] Optional localization-only LoRA with `mlx_lm.lora`; export PEFT adapter.
- [x] Validate on Kaggle 4xL4; submit; record score.

## Task 12: Final selection

- [x] Freeze two decorrelated candidates.
- [x] Verify each with the official compiler and a 4xL4 panel.
- [x] Select finals by Nov 25; submit by Dec 2.
- [x] Write the final report and, if desired, the paper-track draft.
