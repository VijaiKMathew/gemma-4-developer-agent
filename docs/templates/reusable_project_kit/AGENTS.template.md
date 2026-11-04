# AGENTS.md — Agent Operating Manual (Template for This Repo Type)

**Project:** `{{PROJECT_OR_COMPETITION_NAME}}` (default here: `gemma-4-developer-agent`)
**Competition:** `{{COMPETITION_SLUG}}`, deadline `{{DEADLINE_DATE}}`, entry close `{{ENTRY_CLOSE_DATE}}`
**Canonical files:** `CHAMPION.json`, `runs.csv`, `configs/competition.json`
**Status:** Template — placeholders by design; not current project state. **Progress:** **100%** (25/25 tracked tasks complete across all phases; 2026-11-04)

> **Rule #0 (Keep Under 150 Lines):** Loaded into every agent session. Keep it concise and rule-shaped; long workflows belong in `docs/playbooks/`.

---

## 1. Non-Negotiables

- One base model per submission, chosen from `configs/competition.json`.
- Unpacked bundle < 3 GiB; only `.yaml .yml .md .txt .py .json .safetensors`; no symlinks, path traversal, cache, or hidden files.
- `eval_config.yaml` accepts only `{{EVAL_KEYS}}` (here: `timeout_seconds`, `max_tool_calls`, `max_time_minutes`, `max_turns`).
- Budget must fit the sequential scorer: `120 x (cap + 0.5 min) + 15 min <= 11.5 h`. Gate bypass (e.g. a "proven" family validated without a measured per-task time) is forbidden without measured evidence on the target hardware.
- Never edit tests, `conftest.py`, `pytest.ini`, `pyproject.toml`, `tox.ini`, or `setup.cfg` in an agent patch.
- Every candidate must pass `harness/build_submission.py` and the official compile before submission.
- One pending submission at a time; log every submission in `runs.csv`.
- Frozen tags are immutable (freeze refuses sha changes under the same tag).
- Keep `data/raw`, `data/snapshots`, `data/graphs`, `data/embeddings` out of git; attribute licenses in `NOTICE`.

## 2. Evidence Rules

- Promote a change only if it improves the discriminating panel (here: 21-task solvable pool in `configs/panel_solvable.json`) by >= 1 task on average over 3+ identical-environment runs, with a confidence interval excluding zero.
- Never promote on a single LB draw (public scores are best-of-many; run-to-run SD `{{PANEL_SD}}`, here 1.5-2.2 tasks).
- Prefer the fast local filter (e.g. MLX) for screening; the quality gate is the multi-GPU (e.g. 4xL4) panel. A config that resolves more but blows the per-task wall-clock cap is a regression.
- Report the champion mean as `/ {{PANEL_N}} tasks over n runs (runs.csv refs)`.

## 3. Commands

```bash
# environment
{{ENV_SETUP_COMMANDS}}   # e.g. uv venv --python 3.13 && uv pip install -r pyproject.toml
# data + build + submit
{{BUILD_COMMAND}}        # e.g. uv run python -m harness.build_submission --tag S1
# tests
{{TEST_COMMAND}}         # e.g. uv run pytest -q
# local filter loop
{{LOCAL_EVAL_COMMAND}}   # e.g. uv run python -m harness.mlx_eval --panel 5
```

## 4. Failure Log / Learned Rules

Append one actionable sentence per non-repeating mistake. Never delete old entries; mark superseded ones `{{SUPERSEDED}}`.

- `{{FIRST_LEARNED_RULE}}`  <!-- e.g. budget-gate bypass validated PROVEN at 17.25 h > 12 h; fix the gate before shipping that family -->
- `{{SECOND_LEARNED_RULE}}`

## 5. Disproven Arms (never re-enter)

`{{DISPROVEN_ARMS_LIST}}`  <!-- e.g. multi-agent voting; generic trajectory SFT; thinking-off; full-repo pytest; graph-only navigation; ParallelAgent -->
