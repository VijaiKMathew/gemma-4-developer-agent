# Codebase Maintainability Guide — gemma-4-developer-agent

**Written:** 2026-11-03. Condensed residence rules for THIS repo (the analog of AGENTIC_CODEBASE_MAINTAINABILITY_AND_MAANG_GUIDE). Read together with AGENTS.md; this file explains the *why* behind structure.

---

## 1. `harness/` module contracts (single-purpose modules)

| Module | Contract (one sentence) |
|---|---|
| `build_submission.py` | Validates + zips a candidate bundle (structure/extension/model/sampling/skill/compile/budget gates), byte-reproducibly, freezing sha per tag. |
| `submit.py` | Enforces one-pending, materializes frozen zip via CPU notebook, byte-verifies, records ref. |
| `ledger.py` | Owns `runs.csv` append/read semantics (date, experiment_id, config_hash, public_score, status, notes). |
| `sync.py` | Pulls LB scores/submission status into `runs.csv` (competitions CLI; no `--force` flag games). |
| `status.py` | One-screen status: champion, pending, panel versions, pool freshness. |
| `report.py` | Run comparison across runs/build dirs (resolved_on_solvable, wall-clock, cohort tallies). |
| `mlx_eval.py` | MLX local mechanics filter loop (never a promotion signal — L1 only). |
| `grade.py` | Local grader against snapshot tgzs (smoke-only authority; 4xL4 kernel is the grading authority). |
| `fetch_data.py` | Competition data acquisition into `data/` (never commits data to git). |
| `official_check.py` | Official compile verification against pinned wheelhouse (0.2.13 / 0.2.11 / 1.36.1). |

Rule: each module stays single-purpose; cross-cutting state lives in `runs.csv` + `CHAMPION.json`, not in module globals.

## 2. Testing reach (honest map)

- **Covered:** 24 unit tests across 8 files — `test_build_submission`, `test_grade`, `test_panel`, `test_official_deps`, `test_fetch_data`, `test_submit`, `test_sync`, `test_report` — build/grade/ledger mechanics.
- **Uncovered (known gap):** prompts and skill scripts (`submission/prompts/system.md`; `submission/skills/swe/{localize,edit,finalize}.py`, ~61 KB). **Action to add:** contract tests for skill frontmatter (required fields), script entrypoint signature, `finalize.py` protected-file list, and prompt invariant lines (never-touch-tests, submit-last). Cheap to add; these are the files agents edit most.

## 3. Frozen-artifact discipline

- sha freeze on first build per tag; `freeze()` refuses sha changes under the same tag.
- Byte-reproducible zips: fixed timestamps, LF endings — resubmission of an identical artifact must produce the identical sha (this is also our scorer-failure diagnostic: resubmit before diagnosing).
- Never edit tests, `conftest.py`, `pytest.ini`, `pyproject.toml`, `setup.cfg` in an agent patch (AGENTS.md; mirrored by prompt rules and `finalize.py`).

## 4. Single-source-of-truth configs (and the one known divergence)

- Base model whitelist, budgets (`configs/budgets.json`: proven 8/28/80/240; lean 5/20/60/60), panels (`configs/panel.json` 40 discriminating; `configs/panel_solvable.json` 21 gold-solvable).
- **Known divergence:** `configs/sampling.json` `include_thoughts: false` vs every shipped bundle `true` (gap audit). Divergence between repo config and artifact must be either reconciled or documented at promotion time — never propagated silently.

## 5. The promotion state machine

`runs.csv` (every submission/run, with ref + score) + `CHAMPION.json` (current champion tag, sha, ref, dev-panel state) + promotion cards in `docs/playbooks/EVAL_EXPERIMENTATION_AND_PROMOTION_PLAYBOOK.md` §4. Champion changes only via a promotion card backed by L3 evidence (3+ runs, Δ ≥ +1 task, CI excluding zero); demotion reverts without ceremony.

## 7. Directory map (what lives where)

```
harness/            python modules (§1)          configs/            single-source-of-truth json
submission/         the bundle source (prompts, skills/swe scripts, configs)   kernels/   agent_eval + submit notebooks
candidates/<tag>/   frozen per-tag artifacts + MANIFEST.json                  build/     run outputs (kernel_gold_s1, kernel_eval_s1, mlx_eval)
data/               competition data (gitignored: raw, snapshots, graphs, embeddings)
docs/playbooks/     process playbooks (evidence, diagnostics, pools, small track)
research/notes|.reports  source intel (never cited without date)             reports/   EXPERIMENT_LOG.md
archive/            non-code showcase files (out of scope for agents)
```

## 8. Module dependency rules

- `build_submission.py` is the only module that writes `candidates/<tag>/`; `submit.py` is the only module that submits; `ledger.py` is the only writer of `runs.csv` (direct edits forbidden).
- `grade.py` and `report.py` read-only; `official_check.py` is imported by `build_submission.py` only.
- No module reads `CHAMPION.json` state and mutates `candidates/` in the same pass — promotion is a card-driven human/agent decision, then state update.

## 9. Config-change protocol

1. Identify which artifact the config feeds (`configs/` repo truth vs `submission/configs/` shipped).
2. If they diverge, the shipped artifact wins for scoring; reconcile repo truth in the same change or document the divergence in the promotion card.
3. Panel changes require a fresh `--gold-only` pass (pool is environment-relative; `SOLVABLE_POOL_AND_ENV_BREAKTHROUGH_PLAYBOOK.md` §6) and a ledger row.

## 10. Artifact RACI (who owns what state)

| Artifact | Role | Writer |
|---|---|---|
| `runs.csv` | append-only ledger | `harness/ledger.py` (via submit/sync) |
| `CHAMPION.json` | current promotion state | promotion-card procedure (manual + agent review) |
| `candidates/<tag>/` | immutable frozen artifacts | `harness/build_submission.py` only |
| `build/<run>/` | run outputs (never edit post-hoc) | eval kernels |
| promotion cards | evidence trail | appended per playbook §4 |

## 11. Rules for AI agents editing this repo

1. Read `AGENTS.md` first (this file does not override it).
2. No data commits: `data/raw`, `data/snapshots`, `data/graphs`, `data/embeddings` stay out of git.
3. No symlinks, cache files (`__pycache__`, `.pyc`), or hidden files in anything that could reach a bundle; build verifies this anyway, but do not create waste upstream.
4. Budget-gate invariant: never submit a bundle whose 120 × (cap + 0.5) + 15 min > 11.5 h; PROVEN 8-min bypass requires a measured per-task number.
5. Promotion evidence rule: no promotion on a single LB draw; MLX never promotes; pool-relative evidence only (gold-only pass freshness).
6. One pending submission at a time; every submission logged in `runs.csv`.
7. Never repeat disproven arms (AGENTS.md list).
