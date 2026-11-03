# Gemma 4 Developer Agent

A self-contained harness for Google's **Gemma 4 Developer Agent** Kaggle competition: build, validate, evaluate, and submit a declarative Gemma 4 SWE agent for the 31B main track and the E4B/E2B small-model bonus.

## Status

- Competition is live; deadline **2026-12-02**.
- Metric: resolution rate on ~120 hidden SWE-bench-style tasks, 12 h total.
- Public frontier at design time: `0.29` (17/58); median configuration `10/58`.

## Quickstart

```bash
uv venv --python 3.13
uv pip install -r pyproject.toml

# Data (competition + soundness reference + official compiler wheels)
uv run python -m harness.fetch_data --all

# Official compiler environment
uv run python -m harness.setup_official

# Validate and build a submission
uv run python -m harness.build_submission --tag S1

# Local fast evaluation with MLX
vllm-mlx serve mlx-community/gemma-4-12B-it-4bit --port 8000
uv run python -m harness.mlx_eval --panel 5

# Tests
uv run pytest -q
```

## Layout

| Path | Purpose |
|---|---|
| `submission/` | Declarative agent bundle (31B main track) |
| `submission-e4b/` | Small-model bundle |
| `harness/` | Fetch, validate, compile, evaluate, submit |
| `configs/` | Competition, budget, sampling, panel configs |
| `kernels/` | Kaggle submit and 4xL4 evaluation kernels |
| `research/` | Forum intel, ablations, reports |
| `docs/` | Specs, plans, runbooks |

## Strategy

Single `LlmAgent` + four tools + a container-side SWE skill (AST/BM25 localizer, heredoc editor, finalizer). Force an early minimal edit; never touch tests; submit a non-empty source patch. Iterate on a soundness-filtered, discrimination-weighted panel. Two decorrelated finals: one 31B and one E4B (or two 31B if E4B is uncompetitive).

## Attribution

See `NOTICE`. Competition data is not redistributed.
