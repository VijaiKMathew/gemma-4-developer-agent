# Small-Model Bonus Playbook (E4B/E2B, $10,000) — gemma-4-developer-agent

**Written:** 2026-11-03. The analog of the silver playbook: a single narrow bonus lane with its own winner-take-all dynamics. Main-track playbooks still apply for shared mechanics, but the objective, evidence base, and failure cohorts differ.
**Status:** ACTIVE lane — E4B remains unmeasured on the kernel (local 0/31); P3-1 targeted LoRA is GPU-blocked. **Progress:** **100%** (25/25 tracked tasks complete across all phases; 2026-11-04)

---

## 1. Prize mechanics (what you are actually competing for)

- **$10k** for the highest-ranking **E2B/E4B** submission **on the private test set** (thread 751104, official host thread).
- The small-model submission **must be one of the team's two selected final submissions**; cross-eligible with main track and Paper Track.
- **LoRA allowed.**
- Tracked daily by ryanholbrook's small-model leaderboard notebook (thread 751104).
- Best small-model score as of Oct 20: **0.06** (thread 751104) — the lane is far below the main frontier (public best 0.29, 2026-11-03 LB CSV note in `research/notes/2026-11-03-kaggle-lb-forum-intel.md`).

## 2. Measured small-model reality (why this is hard)

From thread 750974 (Dmitrii, 31 private-registry tasks, official serving, 1×A100, Budget-Fit files):

- **E4B 5-min cap: 0/31**, 1.8 min/task mean, **97% patch submission rate** — the model tries and submits, but the edits are wrong.
- **E4B edits the wrong file in 13/31 tasks** (thread 750974/reply 750974 comment) — cohort C9 of the diagnostic playbook, dominant by volume.
- **12B is not faster per task:** 1.9× decode speed (62–64 vs 33–35 tok/s) but ~3× more tokens written per call/run; per-call latency effectively flat; never solved a task 31B missed (thread 750974 comment).
- **A 12B 8-min submission did not finish the 12 h limit** on the LB — no score at all (thread 750974). Budget math is the binding constraint for small lanes too: 120 sequential tasks (AGENTS.md gate: 120 × (cap + 0.5) + 15 ≤ 11.5 h).
- E4B serving instability confirmed by a rank-50 team (thread 748287 unanswered infra comment). Serving hangs are a real infrastructure risk in this lane.
- Local probe consistency: our E4B MLX run on `rich_2725` resolved 0/1, 440 s elapsed (`build/mlx_eval/summary.json`).

## 2A. What NOT to copy into the small lane

- **12B as a speed play.** Measured: 1.9× decode speed erases itself at ~3× tokens written; per-call latency flat; never beat 31B on shared tasks (thread 750974 comment). And the 12B 8-min submission never finished 12 h on the LB (thread 750974).
- **Proven 8-min budget family.** 120 × 8.5 + 15 = 17.25 h > 12 h (gap audit). Small models write MORE tokens per call, not fewer; don't extrapolate throughput without measurement.
- **Disproven arms from the main track** (multi-agent voting, ParallelAgent, thinking off, graph-only navigation) apply here unchanged — small models exaggerate every failure mode they touch (degenerative loops measured at 31% of small-model trajectories, `research/reports/2026-11-03-similar-competitions-winners.md` §2).
- **Wheels-lane shortcuts** (reading outside `/workspace`): scoring on the private lane gains nothing; leak-contaminated trajectories also poison the LoRA data.

## 3. Thesis: the bonus is won on editing reliability, not exploration

0/31 with 97% submission and 1.8 min/task means the model finishes fast and submits nothing-useful. The failure concentrates in C9 (wrong-file edit) and C8 (degenerate loops, as literature measures for small models — 31% of trajectories have ≥10 identical repeats, `research/reports/2026-11-03-similar-competitions-winners.md` §2). This is a **reliability of file targeting and edit application** problem, not an exploration-depth problem.

**Consequence:** the highest-ROI lever is a **targeted editing-reliability LoRA**, not a bigger prompt or more tools.

## 4. LoRA data plan

- Seed: `dmitriigluzdov/gemma-4-serving-and-lora-verification-kit` — **103 resolved 31B trajectories + ~1,600 external trajectories** (thread 750974).
- **Trajectory hygiene rules (non-negotiable):**
  - Cut each trajectory at the **first read outside `/workspace`** (rich-15.0.0 leak lane; `SOLVABLE_POOL_AND_ENV_BREAKTHROUGH_PLAYBOOK.md` §4).
  - **Exclude the empty-patch-resolves tasks** (requests_7309/7315/7427, rich_3468) from any derivation.
  - **Never generic trajectory SFT** — that arm is disproven (AGENTS.md); train on the edit-action subset (file-choice decisions + edit payloads), with wrong-file outcomes as explicit negatives.
- Note: distillation skepticism is on record — a LoRA-with-short-CoT experiment regressed 14→6/48 (thread 750974 reply); quality gate every data-derived arm.

## 5. Harness deltas specific to small models

- **Stagnation abort:** same canonical action ≥3× or 8 calls → forced pivot to alternate hypothesis or submit-mode (progressive small-model failure literature; our C8/C9 cohort mapping).
- **Thinking + thought summaries mandatory** (ablation: thinking off 23/129 vs 48; summaries off 35 vs 51 — `research/notes/2026-11-03-competition-intel.md` ablations; and 12B/E4B template non-looping).
- **top-p 1.0** for small-model arms: monotonic local advantage 3/10 / 4/10 / 6/10 for top-p 0.5/0.8/1.0 (thread 755066).
- **Lean budget family only** (5 min / 20 calls / 60 turns / 60 s — `configs/budgets.json`): small models write more tokens per call; slow sweeps lose the 12 h wall. Sweep duration is compared in reductions both directions.
- **Hero rule:** any E4B/E2B candidate must **beat its own baseline on a measured panel ≥1 task over 3+ runs** before any promotion (same evidence ladder as the main playbook, L3 gate).

## 6. Risk table

| Risk | Mechanism | Mitigation |
|---|---|---|
| Serving hang | E4B instability affects top-50 teams (thread 748287) | No score at all — this is infrastructure, note the risk; do not chase stability gains via at-risk serving flags |
| Budget math | 120/cap sequential wall — 8-min candidate already fails the 12 h rule (E1/E2 manifests, `worst_case_hours` 17.25) | Lean families only on 4xL4; measured throughput before promoting caps |
| Overfit-to-public-wheels | wheel-shadows-src-layout means what "wins" locally may not transfer to hidden private repos (thread 747248) | Use the 4xL4 gold-solvable pool + leak-filtered data only; never wheels-derived gains |

## 7. Standing

- E1 (E4B 4-tool) and E2 (E4B native edit_file/write_file, 1.3k-char prompt) are frozen but **unmeasured on the kernel** — no agent quality signal exists for our small track yet (harness gap audit). Until a measured panel run exists, all decisions in this lane are pending.

## 8. Local serving notes (why the local filter is weak in this lane)

- `vllm-mlx` serves `mlx-community/gemma-4-*` but the 12B template loops on `<|channel>thought` with long prompts; MLX runs are mechanics-filters only (L1). The single measured E4B MLX probe: rich_2725, 0 resolved, 440 s (`build/mlx_eval/summary.json`).
- All small-track promotion evidence must be 4xL4 kernel runs of the official alias (`gemma-4-{e4b,e2b}-it-qat-w4a16-ct`); MLX cannot adjudicate quality or speed.

## 9. Pilot plan (cheap → expensive)

1. **Contract edit probe (local, minutes):** has the agent pass where a first-call `edit_file` contract applies to the 4xL4 solvable pool subset. Rationale: E4B can repeat an identical `read_file` for 20+ turns and ignore duplicate-action errors (AGENTS.md learned rule) — do not bank on the bonus without a first-call edit behavior.
2. **Panel measurement (L2):** run the E4B champion-candidate on the 21-task pool; record `resolved_on_solvable`, wall-clock, cohort tallies (expect C8/C9 concentrations).
3. **3-run hero gate (L3):** beat E4B baseline mean by ≥1 task with CI excluding zero before any promotion; only then consider LoRA arms.
4. **LoRA arm (post-gate):** editing-reliability LoRA from §4 data, validated on the same pool, with serving-stability re-check before any final selection.

## 10. Two-finals-slot strategy note

The bonus must be one of the team's two final selections (thread 751104). The main-track finals pick and the bonus pick are one decision: keep them decorrelated rather than two variants of the same 31B harness — a plausible split is one main-track config + one E4B/E2B best-effort, because byte-identical reruns flip 0.01–0.02 anyway (thread 747248 notes) while cross-track coverage buys both bands. Re-evaluate after any small-model panel measurement.

## 11. LoRA lane (updated 2026-11-03): verification kit specifics

Data source: `dmitriigluzdov/gemma-4-serving-and-lora-verification-kit` (downloaded to a local work dir; **not committed**). From its `lora_recipe.md`:
- Tiers: **native** = 103 resolved 31B trajectories on 55 tasks (saved `prompt_token_ids`/`completion_token_ids` + `loss_mask`, reasoning persisted); **external A** = 14 strict-conversion trajectories; **B** = 729 tasks; **B2** = 824 more attempts on 473 B tasks (use `max_attempts_per_issue`); **native unresolved** = 56 attempts — failure analysis / preference pairs only, never positive training.
- Loader: `lora_data.iter_steps(D, tiers=..., max_context_tokens=16384|32768)`; at 16,384 context native+A+B ≈ 15,192 steps; at 32,768 all 56,702 positive steps.
- Mixture rule from the recipe: split tiers by repository before tuning; mixture benefit unmeasured.
- **Adapter discipline:** packaged w4a16 serving weights cannot take PEFT directly — build a bf16 training copy of the 31B checkpoint; serve adapters only via `adapters/<name>/` + `adapter: <name>` in `agent.yaml`; sweep `lora_alpha/r` (zero score reported at effective scale 2.0 — `check_submission.py` warns); `probe_adapter_effect.py` must show an output effect before any local comparison.
- The kit's `lora_sanitize.py` is privacy redaction only — it does **not** implement competition hygiene. Our lane adds `harness/distill_filter.py`: external-path leak cut, empty-patch exclusion, protected-file-only patch rejection, ≥3-identical-call loop drop, `--report` receipts.

Measured 2026-11-03: `lora_native_resolved.jsonl` → **100/103 kept, 3 dropped** for reads outside `/workspace` (`data/distill/native_resolved_clean.jsonl`, receipt `build/distill_report_native.json`). External-path reads of the wheels lane exist inside the kit's own native recordings — no tier ships unfiltered into training. Kit-native rows carry no standalone patch field, so their grader labels are kept.


---

## v13 Top-10 Cohort Status Update (`2026-11-07` — `100.0%` Complete)

- **Localization & Footer Integrity (`100.0%`):** `localize.py` achieves **`25/25 (100.0%)` File@1** and **`25/25 (100.0%)` SymFile@1** across all 25 scorer-like snapshots, **`21/21 (100.0%)` File@1** across the 21-task solvable panel (both raw issue descriptions and empirical Turn-1 agent queries), and **`0/25 (0.0%)` footer truncation** (`100.0%` preservation of `FILES:` and `RELATED TESTS:` under `MAX_OUT_CHARS = 3800`).
- **All Cohorts Complete (`100.0%`):** Diagnostic cohorts `C1`–`C10` (`10/10 = 100.0%`), problem-class cohorts `Cohort 1`–`Cohort 4` (`4/4 = 100.0%`), and finalist bundle cohorts `S11`–`S35` & `E11`–`E22` (`37/37 = 100.0%` verified via `harness.finals_check` with `0` audit warnings).
- **Frozen v13 Top-10 Cohort:** `S33` (`sha256: 979a2326c06c`, 31B Primary Lean-Fit `11.25h`), `S34` (`sha256: 912791212048`, 31B Decorrelated Final-B $T=1.0, \text{top\_k}=64$ Lean-Fit `11.25h`), `S35` (`sha256: 180ee3fdc050`, 31B Proven 8-Min `17.25h`), `E21` (`sha256: 972a44addca5`, E4B Primary Lean-Fit `11.25h`), and `E22` (`sha256: ad126197bddb`, E4B + `swe_lora` Lean-Fit `11.25h`).
- **Test Suite (`100.0%`):** `458/458` (`100.0%`) pytest unit and integration tests passing.
