# Agent Rules — Gemma 4 Developer Agent

**Competition:** `gemma-4-developer-agent` (Featured, $75k, final deadline 2026-12-02)
**Repo purpose:** a self-contained main-track (31B) and small-model (E4B/E2B) SWE-agent harness.

## Non-negotiables

- One base model per submission, chosen from `configs/competition.json`.
- Unpacked bundle `< 3 GiB`; only `.yaml .yml .md .txt .py .json .safetensors`.
- No symlinks, path traversal, cache files, or hidden files in a bundle.
- `eval_config.yaml` accepts only `timeout_seconds`, `max_tool_calls`, `max_time_minutes`, `max_turns`.
- Budget must fit 120 sequential tasks in 12 h. Do not exceed the proven budget
  (`8 min / 28 calls / 80 turns / 240 s`) without a measured 4xL4 panel.
- Never edit tests, `conftest.py`, `pytest.ini`, `pyproject.toml`, `tox.ini`, or `setup.cfg` in the agent patch.
- Every candidate must pass `harness/build_submission.py` and the official compile before submission.
- One pending submission at a time. Log every submission in `runs.csv`.
- Do not redistribute competition data. Keep `data/raw`, `data/snapshots`, `data/graphs`, `data/embeddings` out of git.
- Attribute Apache-2.0 and CC BY 4.0 sources in `NOTICE`.

## Evidence rules

- Promote a change only if it improves the 52-task discriminating panel by at least one task on average over 3+ runs, with a confidence interval excluding zero.
- Never promote on a single LB draw: public scores are best-of-many and have run-to-run SD of ~1.5–2.2 tasks.
- Prefer MLX for fast filtering and 4xL4 for finalist decisions.
- Do not repeat disproven arms: multi-agent voting, generic trajectory SFT, disabling thinking, full-repo pytest, graph-only navigation, `ParallelAgent`.

## Commands

```bash
uv venv --python 3.13 && uv pip install -r pyproject.toml
uv run python -m harness.fetch_data --all
uv run python -m harness.build_submission --tag S5
uv run python -m harness.verify
uv run python -m harness.audit_config candidates/S5/bundle
uv run python -m harness.eval_candidate --tag S5 --panel solvable --n 21 --push
uv run pytest -q
vllm-mlx serve mlx-community/gemma-4-12B-it-4bit --port 8000
uv run python -m harness.mlx_eval --panel 5
```

## Failure log / learned rules

- The scorer runs tasks sequentially, so per-task wall-clock is the binding constraint; always gate on `120 × (cap + 0.5 min) + 15 min ≤ 11.5 h`.
- `read_file` truncates at 150 lines; never assume a full file was seen.
- Context compaction drops tool calls/responses in ADK 1.36; keep trajectories short enough to avoid it.
- `submit_patch` is free and ends the session; always call it last with a non-empty source patch.
- `vllm-mlx` Gemma 4 12B/E4B MLX chat templates can loop on `<|channel>thought` with long prompts; use Qwen2.5-Coder only as a mechanical proxy and gate quality on the 4xL4 kernel. Root cause found 2026-11-03 (checker notebook): the flood is generated under small output budgets (45 s of repeated thought at `max_output_tokens = 800`) — run local MLX at the recorded regime, ≥ 8192 output tokens; `harness.mlx_eval` break-guards on >5 flood markers.
- The 4xL4 subprocess evaluator can fail its own gold control on missing test dependencies (e.g. `inline_snapshot`); run a `--gold-only` pass and compare agents only on the gold-solvable pool.
- `kaggle competitions leaderboard --download` rejects `--force` in CLI 2.2.5; omit it.
- `kaggle datasets download -f` mirrors the file's nested path under `-p`; verify the expected path and move the file before use.
- Gemma 4 E4B can repeat an identical `read_file` for 20+ turns and ignore duplicate-action errors; do not bank on it for the small-model bonus without a first-call `edit_file` contract.
- A bundle with `worst_case_hours > 11.5` may be built and evaluated but must not be submitted without a measured 4xL4 panel summary projecting ≤ 11.0 h (`harness.submit` enforces this).
- Keep the reference regime unless an arm is measured otherwise: 8 min / 28 calls / 80 turns / 240 s, 8192 output / 4096 thinking, `include_thoughts: true`. S2 is the reference candidate.
- Local runs are not a substitute for the kernel while GPU quota is down: measured 2026-11-03, this Mac serves Gemma-4-12B/4bit at ~8.6 tok/s (one 8,194-token thinking burst = 954 s) and even the Qwen2.5-Coder-7B proxy at ~15 tok/s with ~4.6k-token turns (~300 s/turn) — a single turn exceeds the full task budget, so local MLX can neither reproduce the recorded 8192/4096 regime nor probe S6 mechanics in practical time. TPU is not a lane (no vLLM/gemma4-parser path mirrors the scorer). Wait for the weekly GPU reset; `harness.mlx_eval` must be passed `--model` matching the served name.
- Re-run the gold-only pass whenever the wheelhouse, kernel image, or SDK versions change; the 21-task solvable pool is environment-relative.
- All 4xL4 eval kernels share one Kaggle ID; download outputs only after verifying `summary.json.tag`, and never trust stale `build/kernel_<tag>` directories.
- Generated Kaggle kernel payloads (`run_agent_eval.py`, eval panel.json, submit.ipynb) are local build artifacts ignored by Git; run `harness.eval_candidate` before every kernel push.
- A measured panel may unlock a proven 8-min budget only when its `summary.json` tag and candidate sha256 match the candidate being submitted.
- `data/wheels` is tracked deliberately; clean review worktrees need `data/raw`, `data/reference`, and `third_party` symlinks documented in `docs/runbook.md`.
- Never run bare `python3 -m compileall` over `submission/` (or any scanned source tree): the written `__pycache__` breaks `test_live_submission_bundles_validate` and can poison a bundle; syntax-check with `ast.parse` or a venv python with `PYTHONDONTWRITEBYTECODE=1`.
- Never pass a fully-qualified warning class to pytest `-W` unless every target environment has it; `starlette.exceptions.StarletteDeprecationWarning` does not exist in starlette 1.6.0 and makes pytest exit 4, so use the base category (`DeprecationWarning`) or verify importability first.
- Parallel local grading must use unique scratch paths: writing `_candidate.patch`/`_test.patch` to a shared parent lets concurrent tasks clobber each other (fixed with per-task temp files in `harness/grade.py`).
- `configs/panel.json` `promotion` has 52 tasks but 12 are fresh-development tasks with no competition snapshot and no `data/raw` row; run `promotion_public` (40) on 4xL4/kernels and keep the 12 as a documented gap until external snapshots are built.
- Budget changes are prompt+script changes, not just `eval_config.yaml`: the lean bundle hardcodes 210 s flush advice in `edit.py`, `finalize.py`, and `localize.py`, so raising the cap without moving all three to 390 s still flushes early.

- The 21-task local panel is NOT representative of the public 58-task set (S1 scores 0.762 locally vs 0.15 on Kaggle); never project public LB gains from it — treat it only as a single-draw regress-detector against S1's 0.762 baseline.
- A promoted remediation must cite a concrete trace artifact (a per-task row in `results/kaggle_eval_*/agent_eval/per_task.jsonl`, a forum post, or a section of `reports/POST_OPS_REMEDIATION_AND_S38_REPORT.md`); parameter/profile knobs without a trace artifact were the driver of the S15→S33 regressions.

## What Worked

- Before spending GPU quota, regrade a downloaded kernel `per_task.jsonl` with `uv run python -m harness.local_sandbox --regrade-kernel <results_dir>`; it reproduced S1 at 16/21 with 21/21 agreement locally.

## graphify

This project has a knowledge graph at graphify-out/ with god nodes, community structure, and cross-file relationships.

When the user types `/graphify`, use the installed graphify skill or instructions before doing anything else.

Rules:
- When graphify-out/graph.json exists, run `graphify query "<question>"` before your first grep, search or source-file read for a codebase question, and put this rule in every subagent prompt that explores code. Read raw files only for lines the graph or an earlier read already located. Use `graphify path "<A>" "<B>"` for relationships and `graphify explain "<concept>"` for focused concepts. These return a scoped subgraph, usually much smaller than GRAPH_REPORT.md or raw grep output.
- Dirty graphify-out/ files are expected after hooks or incremental updates; dirty graph files are not a reason to skip graphify. Only skip graphify if the task is about stale or incorrect graph output, or the user explicitly says not to use it.
- If graphify-out/wiki/index.md exists, use it for broad navigation instead of raw source browsing.
- Read graphify-out/GRAPH_REPORT.md only for broad architecture review or when query/path/explain do not surface enough context.
- After modifying code, run `graphify update .` to keep the graph current (AST-only, no API cost).
- A committed graphify-out/graph.json is rewritten whole on every build, so a large diff to it in a pull request is expected. Do not flag it as churn or suggest skipping the graph rebuild or its hooks.

## Harness²

Recursive agent harnessing is vendored at `harness2/` (profile-driven bridge
adapter from google-research/harness2). Use before relying on grep-heavy
conversation-driven harness editing:

- Preflight: `uv run python -m harness2.cli.check --bench gemma-4-developer-agent --substrate ag`
- Deterministic gate probe (writes result.json, score 0..1): `python3 scratch/harness2/gemma-4-developer-agent/base/scripts/score.py <out>`
- Profiles/tasks: `harness2/profiles/gemma-4-developer-agent.json` (score_cmd, task briefs, leak_globs).
- Framework/global updates: \~/.agents/bin/harness2-sync.sh runs daily (LaunchAgent); edits go through the golden branch in `../harness2-upstream` (branch `kaggle-release`), never in vendored copies. Skill: global `harness2` skill (~/.agents/skills/harness2).
