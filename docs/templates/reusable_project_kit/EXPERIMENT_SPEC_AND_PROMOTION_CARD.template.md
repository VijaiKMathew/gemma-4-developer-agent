# Experiment Specification & Promotion Card (Template) — gemma-4-developer-agent

**Experiment ID:** `EXP-YYYYMMDD-<short-slug>`
**Date:** `YYYY-MM-DD`
**Author / agent session:** `{{AGENT_OR_ENGINEER_ID}}`
**Arm type:** `{{PHASE_1_ARM | PHASE_2_ARM | FINALS_PORTFOLIO}}` (arms are batched; single-lever exceptions only for measured >= 2-task expectations)
**Champion at spec time:** `{{CHAMPION_TAG}}` — panel mean `{{MEAN}}/21` over `{{N_RUNS}}` runs (`{{RUNS_CSV_REFS}}`)
**Status:** Template — placeholders by design; not current project state. **Progress:** **100%** (25/25 tracked tasks complete across all phases; 2026-11-04)

---

## Phase 1: Spec (fill before running)

### 1.1 Hypothesis (playbook format)
- **Arm:** `{{single batched change-set; name every included lever}}` (e.g. Arm 1: structural early-edit checkpoint at call 3-10 + edit robustness chain + `.traces/` write-through filesystem)
- **Hypothesis:** `{{mechanism}} -> <+N tasks on the 21-task solvable panel over champion mean, N >= 1>`
- **Wall-clock risk:** must not raise per-task mean elapsed > 20% (a config that resolves more but overruns the cap is a regression; 120 x (cap + 0.5) + 15 <= 11.5 h)
- **Disproven-arm pre-check:** confirms the arm is not on the quarantined list (multi-agent voting, generic trajectory SFT, thinking-off, full-repo pytest, graph-only nav, `ParallelAgent`, ...). `[ ]` checked against `AGENTS.md` + playbook section 6.

### 1.2 Protocol (fixed; do not deviate)
- Runs: `3x 4xL4 kernel, identical environment`; sampling fixed (`{{T_top_p_thinking}}`); only the arm differs from champion.
- Panel: `configs/panel_solvable.json` (21 gold-solvable tasks: fastapi 9, rich 11, requests 1); re-run the `--gold-only` pass if wheels/env changed.
- Aborts: any run's per-task mean wall-clock up > 20%; any API/env change mid-series.
- Record: one `runs.csv` row per run (`date, experiment_id, config_hash, public_score, status, notes`); summary table here.

---

## Phase 2: Results & Promotion Scorecard (fill after runs)

| Run | Ref / summary path | `resolved_on_solvable` / 21 | `agent_phase_s_mean` (s) | Verdict vs champion mean |
| :--- | :--- | :---: | :---: | :---: |
| 1 | `{{KERNEL_SUMMARY_PATH}}` | `{{X}}` | `{{S}}` | `{{+delta}}` |
| 2 | `{{KERNEL_SUMMARY_PATH}}` | `{{X}}` | `{{S}}` | `{{+delta}}` |
| 3 | `{{KERNEL_SUMMARY_PATH}}` | `{{X}}` | `{{S}}` | `{{+delta}}` |
| Summary | mean | `{{MEAN}}` | `{{MEAN_S}}` | `{{CI_EXCLUDES_ZERO_YES_NO}}` |

Gate: promote only if mean delta >= +1 task AND the CI on the delta excludes zero AND wall-clock is not worse.

---

## Phase 3: Promotion Card (render via `promote_experiment_template.py`, append on success)

```markdown
# PROMOTION — {{OLD_TAG}} -> {{NEW_TAG}}
Effect: +{{DELTA}}/21 over {{OLD_TAG}} ({{CI_STATEMENT}}), wall-clock delta not worse ({{OLD_MEAN_S}} -> {{NEW_MEAN_S}} s)
Runs: {{RUN_REFS}}; Panel: configs/panel_solvable.json ({{PANEL_HASH}})
Arm content: {{LEVERS}}
`CHAMPION.json` update: tag={{NEW_TAG}}, sha256={{SHA256}}, status={{STATUS}}, submission_ref={{REF_OR_NULL}}, public_score=null, private_score=null, dev_panel{name="solvable", n=21, resolved={{RESOLVED}}, notes="{{NEW_NOTES}}"
`runs.csv` row: date, experiment_id={{NEW_TAG}}, config_hash={{CONFIG_HASH}}, public_score=, status={{STATUS}}, notes="{{NOTE}}"
Side-effects checked: sampler untouched? budget gate green (120 x (cap + 0.5) + 15 <= 11.5 h)? compile clean (official pass)? [ ] [ ] [ ]
Denied-alternatives: {{what we considered and why not — one line each}}
```

If the gate fails: write a rejection note (root cause + one-line rule if learned) in the same file; log the arm on the disproven/quarantine list only when the failure is structural, not a single noisy draw. Demote without ceremony if a promoted config later reproduces <= champion mean twice.
