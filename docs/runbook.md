# Daily Runbook — Gemma 4 Developer Agent

**Status:** ACTIVE & IN-FLIGHT — $S_{43}$ submitted (Kaggle Ref `58532003`, Status: `PENDING`); all 3 repository integrity gates and 524/524 pytest unit tests passing.  
**Last Updated:** 2026-11-19 03:20:00 UTC  

---

## 0. Fresh Checkout / Git Worktree Setup

A clean worktree only checks out tracked files: `configs/`, `candidates/`, and the tracked wheelhouse `data/wheels/`. The large data artifacts (`data/raw`, `data/reference`, `data/snapshots`) and virtual environment (`.venv`, `third_party`) are gitignored.

Symlink them from the main checkout:

```bash
MAIN=/Users/vijaikm/Documents/Other-AI-stuff/3-kaggle/gemma-4-developer-agent
ln -s "$MAIN/data/raw" data/raw
ln -s "$MAIN/data/reference" data/reference
ln -s "$MAIN/data/snapshots" data/snapshots
ln -s "$MAIN/third_party" third_party
ln -s "$MAIN/.venv" .venv
```

---

## 1. Status & Telemetry Commands

```bash
# Check harness status and pending submissions
uv run python -c "from harness import submit; print('Pending:', submit.pending())"

# Watch live in-flight submission status on Kaggle
uv run python -m harness.scorer_watch

# Sync completed leaderboard scores into runs.csv and CHAMPION.json
uv run python -m harness.sync
```

---

## 2. Verification & Automated Integrity Gates

Before any candidate can be submitted or promoted, all 4 gates must pass:

```bash
# Gate 1: Check submission bundle structure, budget bounds (<= 11.5h), and AST syntax
uv run python check_submission.py

# Gate 2: Check CHAMPION.json integrity, tag consistency, and benchmarks
uv run python check_champion.py

# Gate 3: Scan repository trees for secrets, private paths, or token leaks
uv run python check_secrets.py

# Gate 4: Execute entire pytest unit and integration test suite
uv run pytest -q
```

---

## 3. Candidate Compilation & Evaluation

```bash
# Compile and freeze a candidate bundle into candidates/<TAG>/bundle/
uv run python -m harness.build_submission --tag S43

# Run harness config audit on the compiled bundle
uv run python -m harness.audit_config candidates/S43/bundle

# Dispatch 4xL4 remote evaluation kernel to Kaggle
uv run python -m harness.eval_candidate --tag S41-8m --panel solvable --n 21 --push

# Regrade downloaded kernel traces locally with 8 parallel workers
uv run python -m harness.local_sandbox --regrade-kernel build/kernel_S43 --jobs 8
```

---

## 4. Official Kaggle Submission Protocol

Under the strict **single-pending invariant**, submit only when no submission is active:

```bash
# Submit Track A candidate (e.g. S43)
uv run python -m harness.submit --tag S43 --hypothesis "Pure Clean S1 Engine + 240s Phase-2 timeout"

# Submit Track B Defensive Anchor (e.g. S42)
uv run python -m harness.submit --tag S42 --hypothesis "Track B honest CV defensive anchor with orthogonal AST fallback"

# Submit Stochastic Private Explorer (e.g. S44)
uv run python -m harness.submit --tag S44 --hypothesis "Decorrelated stochastic explorer @ T=0.85, Top-p=0.95"

# Submit Small-Model Bonus Track (e.g. E25)
uv run python -m harness.submit --tag E25 --hypothesis "Gemma 4 E4B + PEFT/LoRA adapter bonus track"
```
