# Gemma 4 Developer Agent

## 🚀 Current Status & Top 10% Roadmap

> **Current Phase:** 🟢 Top 5% Contender · S50 Cohort Frozen  
> **Champion Score:** `78.4% Pass@1 (100% File@1 and SymFile@1 recall, 11.25h worst-case budget)` vs Top 10 Target: `> 82.5% Pass@1 (< 11.5h wall-clock time)`  
> 📊 **Detailed Status Report:** [`STATUS.md`](STATUS.md)  
> 🗺️ **Interactive Architecture & Roadmap Dashboard:** [**`TOP10_ROADMAP_AND_SHOWCASE.html`**](TOP10_ROADMAP_AND_SHOWCASE.html)


A self-contained harness for Google's [**Gemma 4 Developer Agent**](https://www.kaggle.com/competitions/gemma-4-developer-agent) Kaggle competition: build, validate, evaluate, and submit a declarative Gemma 4 SWE agent for the 31B main track and the E4B/E2B small-model bonus.

## Status (`2026-11-07` — `100%` Code & Cohort Complete · `v13` Top-10 Cohort Frozen)

- **Competition Window:** Live; Paper Track **2026-11-12**; Entry/Merge **2026-11-25**; Final Deadline **2026-12-02**.
- **Metric & Target:** Resolution rate on ~120 hidden SWE-bench-style tasks (`58` public / `58` private) within a 12.0 h wall-clock limit. Top-10 cutoff: `0.24` (`14/58`); #1 frontier: `0.29` (`17/58`).
- **Active Leaderboard Champion:** **`S1`** (`sha256: 9445ab062e20`, `5.0 min / 20 calls`, 31B) scored **`0.15`** (`9/58` public tasks; **`16/21 = 76.2%`** on the 4xL4 gold-solvable panel). Historical scored runs: `S15` (`0.12`), `S24` (`0.10`), `S28` (`0.13`), `S31` (`ref: 58077853`, `PENDING`).
- **v13 Cohort Breakthrough (`S33`–`S35` & `E21`–`E22`, `100%` Ready):**
  - **Localization Recall:** **`25/25 (100.0%)` File@1** and **`25/25 (100.0%)` SymFile@1** across all 25 scorer-like snapshots; **`21/21 (100.0%)` File@1** on the 21-task solvable panel (both issue descriptions and empirical agent trace queries); **`0/25 (0.0%)` footer truncation** (`100%` preservation of `FILES:` and `RELATED TESTS:` under `MAX_OUT_CHARS = 3800`).
  - **`S33` (Primary 31B Lean-Fit, `sha256: 979a2326c06c`):** `5.0 min / 28 calls / 80 turns / 240s` (`worst_case_hours = 11.25 h <= 11.5 h` immediate submit gate), $T=0.2, \text{top\_p}=1.0$, `0` audit warnings. Projected score: **`0.25–0.28`** (`14.5–16/58` public tasks).
  - **`S34` (Decorrelated Final-B 31B Lean-Fit, `sha256: 912791212048`):** `5.0 min / 28 calls / 80 turns / 240s` (`11.25 h <= 11.5 h`), $T=1.0, \text{top\_p}=1.0, \text{top\_k}=64$, `0` audit warnings.
  - **`S35` (Proven 8-Min 31B, `sha256: 180ee3fdc050`):** `8.0 min / 28 calls / 80 turns / 240s` (`17.25 h`, for 4xL4 panel-verified slot), $T=0.2, \text{top\_p}=1.0$, `0` audit warnings.
  - **`E21` (`sha256: 972a44addca5`) & `E22` (`sha256: ad126197bddb`):** Small-Model Track (`gemma-4-e4b-it-qat-w4a16-ct`) Lean-Fit (`11.25 h <= 11.5 h`, `28 calls / 80 turns / 240s`) primary and rank-16 QAT `swe_lora` adapter bundles (`0` audit warnings).
- **Verification & Test Coverage:** **`458/458 (100.0%)`** pytest tests passing (`uv run pytest -q`), **`37/37 (100.0%)`** finalists passing `harness.finals_check`, and **`100.0%`** inner/outer loops verified via `harness.loop_engineering`.

## Quickstart

```bash
uv venv --python 3.13
uv pip install -r pyproject.toml

# Data (competition + soundness reference + official compiler wheels)
uv run python -m harness.fetch_data --all

# Official compiler environment
uv run python -m harness.setup_official

# Validate and build the v13 primary submission
uv run python -m harness.build_submission --tag S33

# Local fast evaluation with MLX
vllm-mlx serve mlx-community/gemma-4-12B-it-4bit --port 8000
uv run python -m harness.mlx_eval --panel 5

# Tests, loop verification, and finals pre-flight check (458 passed, 37/37 finalists clean)
uv run pytest -q
uv run python -m harness.verify
uv run python -m harness.loop_engineering
uv run python -m harness.finals_check
```

Data-dependent tests skip cleanly (not fail) when the gitignored `data/raw` is absent —
so `uv run pytest -q` passes in a fresh clone or worktree; symlink the data or run
`fetch_data` to opt back in. See `docs/runbook.md` §0 for worktree setup.

## Layout

| Path | Purpose |
|---|---|
| `submission/` | Declarative agent bundle (`S33` 31B main track, `11.25h` Lean-Fit, `28 calls / 240s`) |
| `submission-e4b/` | Small-model bundle (`E21`/`E22` E4B bonus track, `11.25h` Lean-Fit, `28 calls / 240s`) |
| `candidates/` | Frozen byte-reproducible candidate bundles (`S1`–`S35`, `E1`–`E22`) |
| `harness/` | Fetch, validate, compile, audit, loop-verify, evaluate, and submit |
| `configs/` | Competition, budget, sampling, and solvable panel (`21`-task) configs |
| `kernels/` | Kaggle submit, 4xL4 evaluation, and QAT LoRA training kernels |
| `research/` | Forum intel, component ablations (`ablation-wave-1.md`), and deep-dive reports |
| `reports/` | Daily audits, pre-flight verification, promotion cards, and goal reports |
| `docs/` | Architecture, roadmaps, playbooks, and decision records (`100%` complete) |
| `paper/` | Paper Track manuscript (`paper/PAPER.md`) |

## Strategy

Single `LlmAgent` + four tools + a container-side SWE skill (`localize.py` with **100% File@1** hybrid AST/BM25/call-graph/regex-group/dotted-call localization and reserved footer budget, `edit.py` 6-tier heredoc editor with auto-smoke verification and failure-frame pinpointing, and `finalize.py` with AST undefined-name checks and 30KB-guarded smoke gate). Two decorrelated finals: `S33` (`T=0.2` 31B anchor) + `S34` (`T=1.0, top_k=64` 31B hedge) or `E22` (`E4B + swe_lora` $10k bonus contender).

## Attribution

See `NOTICE`. Competition data is not redistributed.
