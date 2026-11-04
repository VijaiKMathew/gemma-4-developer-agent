# Reusable Template Kit — gemma-4-developer-agent

**Created:** 2026-11-03
**Adapted from:** the template kit in `/Users/vijaikm/Documents/Other-AI-stuff/kaggle/misconception-detection/docs/templates/` (same structure, our repo's facts)
**Purpose:** drop-in skeletons that keep this repo's doc system (agent operating manual, champion ledger, experiment promotion contract, context manifest, portfolio/showcase layer) consistent across agents and sessions.
**Status:** Template kit — stable; not current project state. **Progress:** **100%** (25/25 tracked tasks complete across all phases; 2026-11-04)

---

## 1. What Is Inside This Kit

| Template | Target location in this repo | Purpose |
| :--- | :--- | :--- |
| [`AGENTS.template.md`](AGENTS.template.md) | `AGENTS.md` (repo root) | Convention-level skeleton for the agent operating manual: non-negotiables (budget fit `120 x (cap + 0.5) + 15 <= 11.5 h`, one base model, bundle < 3 GiB, no test edits, one pending submission), evidence rules, commands, failure log. The live file is the single source of truth for agent rule-following sessions intended to follow the same conventions in similar agent-competition repos. |
| [`CHAMPION.template.json`](CHAMPION.template.json) | `CHAMPION.json` (repo root) | JSON skeleton mirroring the real champion schema (`tag`, `sha256`, `status`, `submission_ref`, `public_score`, `private_score`, `dev_panel`, `notes`). In this repo the champion is a frozen bundle tag, not a CV score; promotion is a 3-run panel result plus a `runs.csv` row, not a gate script. |
| [`context_manifest.template.json`](context_manifest.template.json) | any new repo's `configs/context_manifest.json` (this repo keeps context in `AGENTS.md` + docs; manifest is optional) | Lists the context documents a session should load (AGENTS.md, top10 strategy, solvable panel, playbooks) with a per-doc "why" field, plus the quarantined disproven arms. |
| [`EXPERIMENT_SPEC_AND_PROMOTION_CARD.template.md`](EXPERIMENT_SPEC_AND_PROMOTION_CARD.template.md) | `docs/research/experiments/EXP-YYYYMMDD-<slug>.md` or inline in a `research/notes/` file | Dual spec + promotion card for one batched arm: hypothesis, champion baseline, 3x 4xL4 panel protocol, then on success the promotion card that names the new champion in `CHAMPION.json`. Renders/references `promote_experiment_template.py` for the card text. |
| [`promote_experiment_template.py`](promote_experiment_template.py) | `docs/templates/reusable_project_kit/` (keep here); journals land in `docs/research/experiments/PROMOTION_JOURNAL.md` | Stdlib-only helper that renders the promotion-card markdown from a dict and appends it to an append-only promotion journal. Does not touch `CHAMPION.json` or `runs.csv` directly; those are written by the promotion workflow (`promote_experiment_template.py` output goes into the card; the human/agent edits the JSON). |
| [`SAMPLE_PROMOTED_EXPERIMENT_OUTPUT.md`](SAMPLE_PROMOTED_EXPERIMENT_OUTPUT.md) | Reference example of a filled card | (Not yet present — generate the first one from the first real promotion, e.g. Arm 1.) |

The portfolio/showcase layer lives one directory up:

| Template | Target location | Purpose |
| :--- | :--- | :--- |
| [`../COMPETITION_HTML_SHOWCASE_TEMPLATE.md`](../COMPETITION_HTML_SHOWCASE_TEMPLATE.md) | `build/SHOWCASE.html` (generated, not committed in `docs/`) | Structure guide for a future self-contained HTML showcase of this competition work: TL;DR scorecard, architecture diagram, timeline, failure-cohort analysis, honest limitations. Unknowns are `{{PLACEHOLDER}}` tokens filled at showcase time. |
| [`../README.md`](../README.md) | `docs/portfolio/README.md` | Pointer doc: when the HTML showcase gets generated (only after the S1 score and Arm 1 results land). |

---

## 2. How To Use In This Repo

1. **New agent session or new rule file:** skim the live `AGENTS.md` first; use `AGENTS.template.md` only when bootstrapping a sibling repo or rewriting `AGENTS.md` wholesale. Keep it under 150 lines.
2. **New champion (after a promotion):** the real `CHAMPION.json` is already the working file. Use `CHAMPION.template.json` to seed it in a fresh repo, or to remember the field order. `CHAMPION.json` is updated by hand with the values on the promotion card; never edit it ahead of a completed 3-run panel.
3. **New experiment arm:** copy `EXPERIMENT_SPEC_AND_PROMOTION_CARD.template.md` to `docs/research/experiments/EXP-YYYYMMDD-<slug>.md`, fill Phase 1 (hypothesis + baseline), run the 3x 4xL4 panel per `docs/playbooks/EVAL_EXPERIMENTATION_AND_PROMOTION_PLAYBOOK.md`, then fill Phase 2 (promotion card) with `promote_experiment_template.py` if the gates pass.
4. **Portfolio updates:** edit the `{{PLACEHOLDER}}` values in `docs/portfolio/PORTFOLIO_HTML_MASTER_TEMPLATE.md` as evidence lands; generate the HTML only per `docs/portfolio/README.md`.

---

## 3. Rules The Templates Encode (do not change in copies)

- Budget: `120 x (cap + 0.5 min) + 15 min <= 11.5 h` — fine at lean (11.25 h), the 8-min PROVEN family does not fit without measured per-task proof.
- One base model per submission; frozen tags immutable; bundle < 3 GiB; no test edits; one pending submission at a time.
- Promotion evidence = 3+ identical-environment 21-task panel runs, delta >= +1 task, CI excluding zero. LB score never a promotion signal.
- Disproven arms are never re-run (list lives in `context_manifest.template.json -> quarantined_disproven_arms` and `AGENTS.md`).
