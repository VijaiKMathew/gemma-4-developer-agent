# Portfolio HTML Master Template — gemma-4-developer-agent (Adapted)

**Template version:** 1.0
**Status:** Template — placeholders by design; generated artifact waits for M0 (S1 score) and an Arm 1 verdict. Current project state: S1 PENDING, panel 16/21.
**Progress:** **52%** project-wide (13/25 tracked tasks); portfolio artifact N/A until M0.
**Use this blueprint** to generate or update the self-contained, interactive single-page portfolio guide (`docs/portfolio/PORTFOLIO_MASTER_GUIDE.html` or the top-level old asset retired to `archive/`) for this repo.

Adapted from `docs/portfolio/PORTFOLIO_HTML_MASTER_TEMPLATE.md` in `misconception-detection` (four-act structure replacing that repo's 15-section form; ours is an agent-harness repo with LB-only scoring and no CV folds, so cohort/OOF sections collapse into panel cohort analysis).

---

## 1. Four-Act Portfolio Structure

### Act 1 — PROBLEM
What this competition is and why it is hard.
- Skill-based SWE-agent leaderboard: an agent bundle (Gemma 4 31B or E4B/E2B) must resolve real GitHub issues in sandboxed repos within a per-task time budget.
- Structural traps: sequential 120-task scoring in 12 h (lean 5-min budget fits at 11.25 h; the 8-min PROVEN family does not, at 17.25 h); one pending submission, ~1/day, queue 14-61 h; public LB best-of-many noise (SD 1.5-2.2 tasks); gold-solvable set is environment-relative (missing test deps can make hidden tasks unwinnable).
- Public state at audit time: frontier 0.29 (17/58), top-10 at 0.24 (14/58), #1 flat since Oct 29 — variance farming, not methods.

### Act 2 — APPROACH
What we built (`{{BASE_MODEL}}`, `{{CHAMPION_TAG}}`).
- Declarative single-`LlmAgent` bundle: harness tools + container skills (`localize.py` AST+BM25 RRF localizer, `edit.py` heredoc SEARCH/REPLACE editor, `finalize.py` protector/finalizer).
- Validation chain in `harness/build_submission.py`: bundle < 3 GiB, extension allowlist, no symlinks/caches/hidden, sampling-key schema, Python compile, official compile (ADK 1.36.1, wheelhouse), 12 h arithmetic gate, byte-reproducible zip, freeze-on-first-sha.
- Evidence discipline: 21-task gold-solvable panel (`configs/panel_solvable.json`; fastapi 9, rich 11, requests 1), 3-run promotion protocol, promotion cards in `docs/research/experiments/`, disproven-arm quarantine.

### Act 3 — EVIDENCE (current beats and gaps — update as results land)

| Evidence beat | Status | Source of truth |
| :--- | :--- | :--- |
| Gold-solvable panel established | {{DONE}} 21/40 on 4xL4 gold-only pass | `build/kernel_gold_s1/agent_eval/summary.json` |
| Champion submitted (S1) | {{PENDING}} ref `{{SUBMISSION_REF}}`, public score null | `CHAMPION.json`, `runs.csv` |
| First real agent panel number | {{UNKNOWN}} — S1 agent never run against the 21-task panel on 4xL4 | to be produced per top10 strategy Phase 0 |
| Arm 1 (+2-4 cluster: early-edit, edit robustness, traces) | {{NOT_YET_RUN}} | promotion card after 3x panel |
| Finals portfolio (A: best 31B; B: decorrelated S3 or LoRA'd E4B) | {{PLANNED}} | Phase 3 of `docs/roadmaps/2026-11-03_TOP10_STRATEGY.md` |

### Act 4 — LESSON
What to state when the showcase is written.
- Budget arithmetic is the binding constraint, not model capability: a 17.25 h config errors the entire run.
- One base model + freezing + pending-guard turns exploration into an explicit ledger (`runs.csv`), which is what makes a 12 h/1-day-slot competition tractable.
- Never promote on a single LB draw; identical configs flip ~15%; run-to-run SD exceeds most single-lever effects, so arms must be batched.
- Honest cohort limits: env-fidelity gaps (missing `inline_snapshot` on fastapi), small-model editing reliability (E4B 0/31, wrong-file 13/31), local MLX filter broken (12B `<|channel>thought` loop).
- `{{PRIVATE_LEADERBOARD_LESSON}}` — fill after the private LB resolves.

---

## 2. Placeholder Mapping (source-of-truth table)

| Placeholder | Fill from |
| :--- | :--- |
| `{{BASE_MODEL}}` | `configs/competition.json` / candidate `MANIFEST.json -> official.model` |
| `{{CHAMPION_TAG}}`, `{{CHAMPION_SHA256}}`, `{{SUBMISSION_REF}}` | `CHAMPION.json` (`tag`, `sha256`, `submission_ref`) |
| `{{SUBMISSION_REF}}` in runs rows | `runs.csv -> experiment_id`-adjacent note or `harness/sync.py` output |
| `{{S1_PUBLIC_SCORE}}` | `CHAMPION.json -> public_score` once non-null |
| `{{RESOLVED_ON_SOLVABLE}}` | kernel `agent_eval/summary.json -> resolved_on_solvable` |
| `{{ARM_1_RESULT}}` | newest promotion card / rejection note under `docs/research/experiments/` |
| `{{TOP10_SCORE}}`, `{{FRONTIER_SCORE}}` | `research/notes/2026-11-03-competition-intel.md` (0.24 / 0.29 as of audit) |
| `{{PRIVATE_LEADERBOARD_LESSON}}` | post-competition post-mortem |

Inline widgets required in the generated HTML (vanilla JS, offline): budget-fit calculator (`120 x (cap + 0.5) + 15` vs 12 h), timeline scroll-spy, promotion-ledger table with copy buttons, dark/light theme toggle. No external CDN dependencies.
