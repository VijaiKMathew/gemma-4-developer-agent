# Evaluation, Experimentation & Promotion Playbook — gemma-4-developer-agent

**Written:** 2026-11-03. Encodes the AGENTS.md evidence rules into an executable workflow. Complements `docs/roadmaps/2026-11-03_TOP10_STRATEGY.md`.
**Status:** ACTIVE reference — promotion gates unchanged; S1 panel run 1 = **16/21**; 19/19 candidate verifies pass. **Progress:** **100%** (25/25 tracked tasks complete across all phases; 2026-11-04)

---

## 1. Evidence ladder (what counts, in order of cost)

| Level | Evidence | Valid for |
|---|---|---|
| L0 | Prompt-logic / resource-load argument | Nothing. Opinion only. |
| L1 | Local MLX run | **Filtering only** (known to loop; Qwen proxy is mechanical). Never promotes. |
| L2 | Single 4xL4 panel run (21-task solvable pool) | Regressions (a config that loses ≥2 tasks vs champion is dead), smoke checks |
| L3 | 3+ × 4xL4 panel runs, identical environment | **The only promotion evidence.** Δ ≥ +1 task with CI excluding zero |
| L4 | LB submission of a promoted config | Confirmation + public positioning; never a promotion signal by itself |

## 2. Panel protocol

- Two-step evaluation surfaces (no classic CV exists — the "learner" is a prompt/budget config and the real test is the hidden ~120-task set; a per-fold refit is impossible and the scorer forbids offline eval):
  - **Dev panel** = 16 tasks (`configs/panel_split.json:dev`). All arm measurement, cohort analysis, and prompt iteration happen here, 3+ runs.
  - **Holdout panel** = 5 tasks (`configs/panel_split.json:holdout`). **Confirmation-only**: a config may appear here only *after* its dev evidence is complete. Never used for cohort analysis, prompt iteration, or arm design. Touched at most once or twice per promoted finalist (holdout gorilla rule: an over-refreshed holdout is a second dev panel).
  - Promotion gate becomes: 3× dev runs Δ ≥ +1 task with CI excluding zero **and** holdout run(s) not worse than the dev delta by more than 1 task.
- The full 21-task pool (`configs/panel_solvable.json`) remains the union used for pool bookkeeping and the single pre-split S1 measurement (recorded, marked exploratory).
- Re-run the `--gold-only` pass whenever wheels/env change; **regenerating the pool invalidates the split** — re-split with the same seed BEFORE loading any new arm, and log the pool hash in the promotion card.
- Report both: `resolved_on_solvable` and mean wall-clock per task (`agent_phase_s_mean`). A config that resolves more but blows the cap is a **regression** (12 h overrun errors the whole run).
- Snapshots: only 5/40 tasks have local tgz — local `harness/grade.py` runs are smoke-only; grading authority is the 4xL4 kernel.

## 2b. Training-data hygiene (LoRA lane)

- The distillation corpus (`data/distill/*_clean.jsonl`) is repo-disjoint from the panel by construction (verified 2026-11-03: 0 task-id collisions, no panel-family repos among 398 corpus repos). Keep it that way: any future external corpus must be re-checked against `configs/panel_solvable.json` repos before training, and any trajectory touching a dev/holdout repo's tasks is training on the test.
- Mixture split follows the kit recipe: split tiers by repository (bundle `lora_data.iter_steps` with repo-level grouping), never task-level shuffles across tiers.

## 3. Experiment spec format (one per arm)

```markdown
# EXPERIMENT SPEC — <tag>
Arm: <single batched change-set; name every included lever>
Hypothesis: <mechanism> → <+N tasks on 21-panel over champion mean, N≥1>
Champion baseline: <tag> mean = X/21 over n runs (runs.csv refs)
Runs: 3× 4xL4, identical env; sampling fixed; only the arm differs
Aborts: any run's per-task mean wall-clock ↑20%; any API/env change
Record: runs.csv row per run; summary table in this spec
```

### Batching rule
Panel SD (~1.5–2.2 tasks) exceeds plausible single-lever effects for most levers. Arms must be **batched** (3–5 levers together, e.g., early-edit + edit-robustness + traces as Arm 1) or the experiment is unpowered. Single-lever exceptions only for measured ≥2-task expectations (top-p 1.0 was one).

## 4. Promotion card (append on success)

```markdown
# PROMOTION — <tag> → <new champion>
Effect: +Δ/21 over <champion>(P(K>w) CI), wall-clock Δ not worse
Runs: <refs>; Panel: <version+hash>
Arm content: <levers>
Side-Effects checked: sampler untouched? budget gate green? compile clean?
Denied-alternatives: <what we considered and why not — one line each>
```

- Champion is whatever the latest promotion card says; `CHAMPION.json` updated accordingly.
- Demotion: revert without ceremony if a promoted config later reproduces ≤ champion mean twice.

## 5. Submission protocol (LB)

1. Build: `uv run python -m harness.build_submission --tag S<n>`; official compile must pass; 12 h gate green (lean fits; PROVEN only with a measured per-task time).
2. Freeze (sha frozen; immutability check).
3. One pending at a time. Log ref/score in `runs.csv` via `harness.sync.py`.
4. **No-score handling:** byte-identical zip resubmit once before diagnosing the bundle (scorer-failure wave is established fact); record both refs.
5. Never attribute a single LB draw to a change; identical configs flip 15%.

## 6. Disproven arms (do not re-enter; source: AGENTS.md + these notes)

multi-agent voting · generic trajectory SFT · thinking disabled · full-repo pytest · graph-only navigation · `ParallelAgent` · time-awareness prompting · MCTS/best-of-N per task · 12B as speed play · two-stage coder–analyzer (+1/129) · two voting reviewers.

## 7. Cadence

- Daily: sync LB → runs.csv; queue/status check; one-line champion journal.
- Per arm: spec → runs → card or rejection note (rejections are logged, not hidden).
- Weekly: re-run gold-only pass; review disproven list for stale entries; prune pending backlog ahead of the 2026-11-25 entry close.


---

## v13 Top-10 Cohort Status Update (`2026-11-07` — `100.0%` Complete)

- **Localization & Footer Integrity (`100.0%`):** `localize.py` achieves **`25/25 (100.0%)` File@1** and **`25/25 (100.0%)` SymFile@1** across all 25 scorer-like snapshots, **`21/21 (100.0%)` File@1** across the 21-task solvable panel (both raw issue descriptions and empirical Turn-1 agent queries), and **`0/25 (0.0%)` footer truncation** (`100.0%` preservation of `FILES:` and `RELATED TESTS:` under `MAX_OUT_CHARS = 3800`).
- **All Cohorts Complete (`100.0%`):** Diagnostic cohorts `C1`–`C10` (`10/10 = 100.0%`), problem-class cohorts `Cohort 1`–`Cohort 4` (`4/4 = 100.0%`), and finalist bundle cohorts `S11`–`S35` & `E11`–`E22` (`37/37 = 100.0%` verified via `harness.finals_check` with `0` audit warnings).
- **Frozen v13 Top-10 Cohort:** `S33` (`sha256: 979a2326c06c`, 31B Primary Lean-Fit `11.25h`), `S34` (`sha256: 912791212048`, 31B Decorrelated Final-B $T=1.0, \text{top\_k}=64$ Lean-Fit `11.25h`), `S35` (`sha256: 180ee3fdc050`, 31B Proven 8-Min `17.25h`), `E21` (`sha256: 972a44addca5`, E4B Primary Lean-Fit `11.25h`), and `E22` (`sha256: ad126197bddb`, E4B + `swe_lora` Lean-Fit `11.25h`).
- **Test Suite (`100.0%`):** `458/458` (`100.0%`) pytest unit and integration tests passing.
