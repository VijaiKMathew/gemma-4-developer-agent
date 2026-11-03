# Evaluation, Experimentation & Promotion Playbook — gemma-4-developer-agent

**Written:** 2026-11-03. Encodes the AGENTS.md evidence rules into an executable workflow. Complements `docs/roadmaps/2026-11-03_TOP10_STRATEGY.md`.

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

- Panel = `configs/panel_solvable.json` (21 gold-solvable tasks: fastapi 9, rich 11, requests 1). Established by `build/kernel_gold_s1` gold-only pass.
- Re-run the `--gold-only` pass whenever wheels/env change; the pool is environment-relative, not fixed.
- Report both: `resolved_on_solvable` and mean wall-clock per task (`agent_phase_s_mean`). A config that resolves more but blows the cap is a **regression** (12 h overrun errors the whole run).
- Snapshots: only 5/40 tasks have local tgz — local `harness/grade.py` runs are smoke-only; grading authority is the 4xL4 kernel.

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
