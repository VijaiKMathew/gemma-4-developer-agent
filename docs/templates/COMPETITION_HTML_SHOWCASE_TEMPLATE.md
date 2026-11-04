# Competition HTML Showcase: Structure Template — gemma-4-developer-agent

**Template version:** 1.0
**Target artifact:** `build/SHOWCASE.html` (self-contained, offline, single page)
**Status:** Template skeleton — placeholders by design; not current project state (project: S1 PENDING, panel 16/21). Every value not yet measured in this repo is a `{{PLACEHOLDER}}` describing what to fill at showcase time. Do not fabricate scores.
**Progress:** **100%** (25/25 tracked tasks complete across all phases; 2026-11-04)

> Adapted from the 16-section showcase blueprint in
> `/Users/vijaikm/Documents/Other-AI-stuff/kaggle/misconception-detection/docs/templates/competition_html_showcase_template.md`
> (EIL 2.0 master edition), compressed to the five sections that matter for an
> agentic SWE competition where results are still landing.

---

## 1. Core Principles (inherited)

1. **100% offline self-containment.** Inline `<style>` with CSS variables, dark/light `data-theme` toggle, system font stack (`Inter, -apple-system, ..., monospace`). No CDN CSS or fonts.
2. **Dual-layer architecture diagram.** Inline pure-SVG fallback renders instantly; Mermaid enhancement only if CDN available (same graceful-detection pattern as the master template).
3. **No fabricated numbers.** A metric that has not been measured (e.g. S1 public score) stays a `{{PLACEHOLDER}}` pill rendered as "pending" until it lands.

---

## 2. Section Blueprint (5 sections)

### Section 00: Header, Theme Switcher, TL;DR Scorecard

KPI cards grid (from real files at showcase time):

| Card | Value source |
| :--- | :--- |
| Public LB | `{{S1_PUBLIC_SCORE}}` — `CHAMPION.json -> public_score` (null until S1 scores; render "PENDING, ref {{SUBMISSION_REF}}") |
| Agent quality on the solvable panel | `{{RESOLVED_ON_SOLVABLE}} / 21` — `kernels/*/agent_eval/summary.json -> resolved_on_solvable` (never yet run for the real S1 agent; show "unknown" honestly) |
| Gold-solvable pool (known) | `21 / 40` discriminating tasks from the `--gold-only` pass (`build/kernel_gold_s1/agent_eval/summary.json`) |
| Budget fit | `lean 120 x (5 + 0.5) + 15 = 11.25 h <= 12 h` (S1); the 8-min family = 17.25 h, does not fit |

Header pills: `{{CHAMPION_TAG}}`, `sha256: {{CHAMPION_SHA256}}`, deadline `2026-12-02 / entry close 2026-11-25`.

### Section 01: Architecture Diagram

Dual-layer (SVG fallback + optional Mermaid) flow:

```
Task given
  -> harness tools (run_command / read_file / get_status / submit_patch)
  -> container-side skills (localize.py AST+BM25 RRF, edit.py heredoc SEARCH/REPLACE, finalize.py)
  -> prompt rules (edit-by-call-10 checkpoint, single-file targeted verify, finalize before submit)
  -> submit_patch (free, ends session, always call last)
```

Annotate: single `LlmAgent` declarative bundle, one base model `{{BASE_MODEL}}`, eval-key whitelist, 12 h arithmetic gate in `harness/build_submission.py`.

### Section 02: Score Progress Timeline

Vertical timeline nodes (fill from `runs.csv` + kernel summaries):

- `{{NODE_DATE_1}}` — Harness audit: repo state, 5 frozen candidates, budget contradiction found (PROVEN = 17.25 h > 12 h).
- `{{NODE_DATE_2}}` — 40-task gold-only pass on 4xL4: 21/40 gold-solvable; panel rewritten to 21-task `configs/panel_solvable.json`.
- `{{NODE_DATE_3}}` — S1 built, compiled, submitted (ref `{{SUBMISSION_REF}}`), status pending.
- `{{NODE_DATE_4}}` — `{{ARM_1_RESULT}}` — Arm 1 (early-edit + edit robustness + traces) panel result; promotion or rejection card.
- `{{NODE_DATE_5}}` — `{{FINALS_A_B}}` — two decorrelated finals selected; endgame variance confirmation.

### Section 03: Failure-Cohort Analysis

Honest cohort table (fill after the first real agent panel run):

| Cohort / failure mode | Observed evidence | Source |
| :--- | :--- | :--- |
| Env-fidelity gap (fastapi) | missing `inline_snapshot` killed `fastapi_14791` and the 3-task smoke (0/3) | `build/kernel_eval_s1/`, `research/reports/2026-11-03-baseline.md` |
| Small-model editing reliability | E4B 0/31 resolved; wrong-file edits 13/31 | intel notes |
| Local MLX filter broken | 12B loops on `<|channel>thought` with long prompts; single E4B run 0/1 in 440 s | `build/mlx_eval/summary.json` |
| `{{AGENT_FAILURE_COHORT}}` | `{{FILL_FROM_FIRST_AGENT_PANEL}}` | kernel summary |
| Gold inconsistency | gold control 0/3 in smoke before deps fix; gold-only pass later 21/40 | same |

### Section 04: Honest Limitations + Graveyard

- No agent-quality signal yet on 4xL4 (only gold-only pass exists).
- Local snapshots sparse: 5/40 tasks; local grading is smoke-only.
- `include_thoughts` divergence between `configs/sampling.json` and shipped bundles (thought-summaries-off measured -16/129 — unexamined lever).
- Disproven arms never re-run: multi-agent voting, generic trajectory SFT, thinking-off, full-repo pytest, graph-only nav (`graph tools 50 vs 55` ±1/129), `ParallelAgent`.
- Public LB frontier 0.29 (17/58), top-10 at 0.24 (14/58), run-to-run SD 1.5-2.2 tasks; conclusions framed accordingly.

---

## 3. Fill Checklist Before Generating SHOWCASE.html

1. S1 public score exists (`runs.csv` row no longer PENDING) and Arm 1 verdict is on a promotion card or rejection note.
2. Every `{{PLACEHOLDER}}` resolved or rendered as explicit "pending/unknown".
3. All numbers re-checked against the current `CHAMPION.json`, `runs.csv`, and kernel `summary.json` files.
4. Self-contained render verified offline (`file://`), dark and light themes.
