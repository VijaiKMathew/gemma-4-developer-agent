# Gemma 4 Developer Agent

A self-contained harness for Google's **Gemma 4 Developer Agent** Kaggle competition: build, validate, evaluate, and submit a declarative Gemma 4 SWE agent for the 31B main track and the E4B/E2B small-model bonus.

## Status (2026-11-03)

- Competition is live; deadline **2026-12-02**; entry/merge **2026-11-25**.
- Metric: resolution rate on ~120 hidden SWE-bench-style tasks, 12 h total.
- Public frontier at design time: `0.29` (17/58); median configuration `10/58`.
- **S1** (`5 min / 20 calls`, 31B) submitted, ref `57951601`, pending.
- 4xL4 gold control: **21 of 40** discriminating tasks are solvable in our eval environment; they form the `solvable` panel.
- Candidates: `S1` (lean baseline), `S2` (8 min, thinking 4096), `S3` (decorrelated T=1.0/top_k=64), `S4` (compaction-safe STATE line, 7 min, summaries off), `E1`–`E3` (E4B bonus).
- Local MLX: E4B works mechanically but loops on repeated `read_file`; treat the bonus as a lottery ticket until the 4xL4 control shows a solve.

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

# Tests and candidate verification
uv run pytest -q
uv run python -m harness.verify
```

Data-dependent tests skip cleanly (not fail) when the gitignored `data/raw` is absent —
so `uv run pytest -q` passes in a fresh clone or worktree; symlink the data or run
`fetch_data` to opt back in. See `docs/runbook.md` §0 for worktree setup.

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
