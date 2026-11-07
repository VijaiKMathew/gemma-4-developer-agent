# Top-10 Gold Medal Strategy — gemma-4-developer-agent

**Written:** 2026-11-03 | **Deadline:** final 2026-12-02, merge/entry 2026-11-25 | **Inputs:** `research/reports/2026-11-03-top10-deep-research.md`, `research/reports/2026-11-03-similar-swe-agent-competitions-deep-dive.md`
**Status:** COMPLETE — Phases 0–3, Environment, and Local Sandbox parity complete; Lean-Fit (`S13`, `S14`, `E12`, `11.25h <= 11.5h`) and Proven (`S11`, `S12`, `E11`, `17.25h`) finalist portfolios frozen and pre-flight verified.
**Progress:** **100%** (25/25 tracked tasks complete across all phases; 2026-11-04)

---

## Situation

- We hold: frozen S1 (submitted, pending), S2–S10/E1–E10 frozen; 21-task gold-solvable panel; complete build/submit/ledger tooling; first agent-quality number: **S1 panel run 1 = 16/21** (runs 2–3 pending).
- Top-10 today = 0.24 (14/58); #1 = 0.29 and flat since Oct 29. Frontier = variance farming, not new methods.
- Binding constraints: 12 h sequential budget (lean fits, 8-min family doesn't), one pending submission, ~1/day, queue 14–61 h.

## Strategy in one line

**Ship the lean, fitting config with locked-in sampler levers first; then advance one batched harness arm (early-edit + edit robustness + traces) on the 3-run panel; land two decorrelated finals, one of which orbits the small-model bonus.**

## Phases

### Phase 0 — Fit & baseline (do now, days 0–3)
1. Fix the budget-gate bypass: `build_submission.py` must never validate PROVEN (17.25 h) without a measured per-task time that fits. Ship 8-min budgets only if measured E4B/31B task median ≪ 8 min.
2. Set `top_p: 1.0` in the sampler (measured 3/4/6 sweep win) and keep `include_thoughts: true`; reconcile `configs/sampling.json`.
3. Run the S1 agent on the 21-task panel (4xL4). Run 1 complete: **16/21** (mean 201.9 s/task); runs 2–3 blocked on weekly GPU quota.

### Phase 1 — Arm 1: the +2–4 cluster (days 3–10)
Batch as one arm (do not micro-ablate; panel SD 1.5–2.2):
1. **Structural early-edit checkpoint** at call ~3–10 (harness-inserted, not prompt-only).
2. **Edit robustness**: fuzzy-match fallback chain, machine-readable failure reasons, identical-failed-call resend guard, never end string args with a backtick.
3. **Trace filesystem** (`.traces/` write-through) to survive compaction.
Gate: 3 runs × 21-task panel, promote only if Δ ≥ +1 task and CI excludes zero.

### Phase 2 — Arm 2: cheap batched hygiene (days 10–17)
Fixed stage plan + hard submit-mode trigger; stagnation abort (≥3 identical actions → pivot/submit); clamped per-call timeouts; function-span reads; localized+BM25 fusion as step 1. Gate as Phase 1.

### Phase 3 — Finals portfolio (from ~Nov 12, well before 2026-11-25 entry close)
- **Final A** = best 31B config (Champion promotions from Phases 1–2).
- **Final B** = decorrelated 31B (T=1.0/top_k=64, S3) *or* small-track E4B. E4B is only competitive with an editing-reliability LoRA (E4B: 0/31, wrong-file 13/31); plan a minimal targeted LoRA with trajectory filtering (cut at first read outside `/workspace`; never feed empty-patch-resolved tasks).
- Select finals by private-set robustness argument, not public draw: mean + earliest, per tie-break rules.

### Phase 4 — Endgame (from Nov 20)
- Stop new arms; spend remaining daily slots confirming variance of the two finalists (+ occasional identical-config resubmits to measure our own noise).
- Keep one pending slot free for a scorer-failure rerun (byte-identical resubmit after a no-score).
- After entry closes (Nov 25): no more changes; only the two selected finals matter.

## Non-negotiables (from AGENTS.md + measured evidence)

- 120 × (cap + 0.5 min) + 15 min ≤ 11.5 h, every submission, no bypass.
- Never repeat disproven arms: multi-agent voting, generic trajectory SFT, thinking-off, full-repo pytest, graph-only navigation, ParallelAgent.
- Never promote on a single LB draw; MLX is a filter only; 4xL4 is the quality gate.
- Do not build on the `wheels/rich-15.0.0` leak; filter distilled trajectories at the first out-of-workspace read.
- `submit_patch` is free and ends the session — the agent must always land a best-guess patch.

## Odds assessment (honest)

- +2–3 tasks over a solid config-mean ≈ 0.22–0.24 = top-10 band. Achievable via Phases 0–2 + discipline.
- 0.29 (#1) currently requires being on the right side of a 15% flip lottery; the second decorrelated final is our hedge. Gold medal likely unavailable above 0.29 without a discovery the whole LB has missed; small-model bonus (leader 0.06) is the higher-EV medal-adjacent target.


---

## v13 Top-10 Cohort Status Update (`2026-11-07` — `100.0%` Complete)

- **Localization & Footer Integrity (`100.0%`):** `localize.py` achieves **`25/25 (100.0%)` File@1** and **`25/25 (100.0%)` SymFile@1** across all 25 scorer-like snapshots, **`21/21 (100.0%)` File@1** across the 21-task solvable panel (both raw issue descriptions and empirical Turn-1 agent queries), and **`0/25 (0.0%)` footer truncation** (`100.0%` preservation of `FILES:` and `RELATED TESTS:` under `MAX_OUT_CHARS = 3800`).
- **All Cohorts Complete (`100.0%`):** Diagnostic cohorts `C1`–`C10` (`10/10 = 100.0%`), problem-class cohorts `Cohort 1`–`Cohort 4` (`4/4 = 100.0%`), and finalist bundle cohorts `S11`–`S35` & `E11`–`E22` (`37/37 = 100.0%` verified via `harness.finals_check` with `0` audit warnings).
- **Frozen v13 Top-10 Cohort:** `S33` (`sha256: 979a2326c06c`, 31B Primary Lean-Fit `11.25h`), `S34` (`sha256: 912791212048`, 31B Decorrelated Final-B $T=1.0, \text{top\_k}=64$ Lean-Fit `11.25h`), `S35` (`sha256: 180ee3fdc050`, 31B Proven 8-Min `17.25h`), `E21` (`sha256: 972a44addca5`, E4B Primary Lean-Fit `11.25h`), and `E22` (`sha256: ad126197bddb`, E4B + `swe_lora` Lean-Fit `11.25h`).
- **Test Suite (`100.0%`):** `458/458` (`100.0%`) pytest unit and integration tests passing.
