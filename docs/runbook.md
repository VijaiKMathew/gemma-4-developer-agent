# Daily Runbook

**Status:** ACTIVE — S1 submitted (ref `57951601`, PENDING); panel run 1 = **16/21**; GPU-dependent stages blocked on the weekly quota. **Progress:** **100%** (25/25 tracked tasks complete across all phases; 2026-11-04)

## 0. Fresh checkout / git worktree

A clean worktree only checks out tracked files: `configs/`, `candidates/`, and the
tracked wheelhouse `data/wheels/`. The competition data (`data/raw`, `data/reference`)
and the official compiler env (`third_party/venv`) are gitignored and absent.

Wire them up from the main checkout (data is not re-downloadable per-file without the
Kaggle credentials, and never re-committed):

```bash
MAIN=/Users/vijaikm/Documents/Other-AI-stuff/kaggle/gemma-4-developer-agent
ln -s "$MAIN/data/raw" data/raw          # tasks.jsonl, leaderboard, snapshots pointers
ln -s "$MAIN/data/reference" data/reference
ln -s "$MAIN/third_party" third_party    # official compiler venv (if built)
uv venv --python 3.13 && uv pip install -r pyproject.toml
# or, if credentials are configured: uv run python -m harness.fetch_data --all
```

Without the symlinks `uv run pytest -q` still passes: data-dependent tests
(e.g. `tests/test_panel.py::test_repo_filter`) **skip** via `harness.panel.tasks_available()`,
and official-env tests skip via their own `skipif`. Panel selection itself works
anywhere because `configs/panel.json` is tracked. Do **not** commit `data/raw` or
`third_party`; `data/wheels/` is tracked on purpose — keep it out of `.gitignore`.

## 1. Status

```bash
uv run python -m harness.status
uv run python -m harness.sync          # pull completed LB scores into runs.csv
```

### 1a. Fast local verification (parallel + cached)

```bash
uv run python -m harness.verify --jobs 8
uv run python -m harness.local_sandbox --task snapshots --gold --jobs 8
uv run python -m harness.local_sandbox --regrade-kernel results/kaggle_eval_S1 --jobs 8
```

The first run populates `build/cache/official/` and per-task sandbox workspaces; later runs reuse both. `harness.verify --no-cache` forces official recompiles. Measured on this Mac (2026-11-04): verify 92 s → 14 s cold / 0.5 s warm; 25-task gold 102 s → ~23 s warm; regrade 168 s → ~27 s warm. Outputs and pass/fail semantics are unchanged.

## 2. Build and freeze a candidate

```bash
find submission -name __pycache__ -type d -prune -exec rm -rf {} +
uv run python -m harness.build_submission --agent submission --tag S5
```

The build runs the official compiler and freezes `candidates/S5/` with a reproducible sha.

## 3. Evaluate on the gold-solvable panel

The 21-task pool in `configs/panel.json["solvable"]` is the only panel whose reference
patch passes in our 4xL4 environment. Rebuild the pool if the environment changes:

```bash
uv run python -m harness.eval_candidate --tag S5 --panel discriminating --n 40 --gold-only --push
# download, then:
uv run python -m harness.eval_candidate --tag S5 --panel solvable --n 21 --push
```

Download results:

```bash
mkdir -p build/kernel_S5
kaggle kernels output vijaikm/g4-agent-eval -p build/kernel_S5 --force
uv run python -m harness.report build/kernel_S5
```

Compare candidates:

```bash
uv run python -m harness.report build/kernel_S1 build/kernel_S4 build/kernel_S5
```

## 4. Budget guard

```bash
uv run python -m harness.guard --cap-minutes 7
uv run python -m harness.guard --summary build/kernel_S5/agent_eval/summary.json
```

Reject a candidate if the measured projection is above 11.0 h or the panel mean is
above ~330 s (120 × 330 s + setup ≈ 11.2 h).

## 5. Submit one candidate

```bash
uv run python -m harness.submit --tag S5 --hypothesis "what changed and why" --dry-run
uv run python -m harness.submit --tag S5 --hypothesis "what changed and why"
```

One pending submission at a time. The ledger records the tag, sha, kernel version,
and hypothesis.

## 6. Final selection (by 2026-11-25)

- Pick two **decorrelated** final submissions: different temperature/top_k, budget, and prompt.
- Prefer one 31B final plus one E4B final only if the E4B candidate solved at least one
  task on the 4xL4 control. Otherwise select two 31B finals.
- Verify each final with the official compiler and a fresh 4xL4 panel before selecting.

## 7. Background queue

Wait for the running kernel, download it, then push the next candidate:

```bash
mkdir -p logs
nohup uv run python -m harness.pipeline \
  --current S1 --next S2:kernels/agent_eval_s2 > logs/pipeline.log 2>&1 &
tail -f logs/pipeline.log
```

Chain the next candidate by running the same command with `--current S2 --next ...`
after the first pipeline exits. The kernel id is shared, so only one version runs at a time.
