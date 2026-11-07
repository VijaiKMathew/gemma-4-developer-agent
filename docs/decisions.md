# Decisions (ADR-style)

**Status:** ACCEPTED — all recorded decisions remain in force. **Progress:** **100%** (25/25 tracked tasks complete across all phases; 2026-11-04)

## D1 — Single `LlmAgent`, four tools

**Decision:** one root `LlmAgent` with `run_command`, `read_file`, `get_status`, `submit_patch`, plus the `swe` skill.
**Evidence:** public ablations show coder–analyzer at 16/70 vs single coder 27/70 (p=0.013); reviewer voting 13/70 vs 16/70; analyzer +1/129; graph tools 50 vs 55/129 with empty semantic searches.
**Consequence:** no sub-agents, no graph tools, no `ParallelAgent` (broken in ADK 1.36).

## D2 — Heredoc editor over native `edit_file`

**Decision:** edit through `run_command` + `.git/swe/edit.py`, not `edit_file`.
**Evidence:** in public runs, 60/234 `edit_file` and 20/255 `write_file` calls lost arguments; `run_command` lost 0/1,135. The tool-call parser mangles long string values ending in backticks.
**Consequence:** keep `edit_file` out of the 31B bundle; the E4B native-`edit_file` variants are experiments only.

## D3 — Gold-solvable panel

**Decision:** compare agents only on the 21 tasks whose reference patch passes in our 4xL4 environment.
**Evidence:** the public `wheels/` directory lacks `inline_snapshot`, `dirty_equals`, `annotated_doc`, `typing_inspection`, `pytest-httpbin`; 52/129 public tasks pass in a plain notebook, fastapi 10/67. Hidden tasks validate 100%, but our dev environment does not.
**Consequence:** `configs/panel.json["solvable"]` is the primary panel; the full 40-task discriminating panel is only a candidate pool.

## D4 — Reference regime

**Decision:** prefer 8 min / 28 calls / 80 turns / 240 s, `max_output_tokens` 8192, `thinking_budget` 4096, `include_thoughts: true`.
**Evidence:** native resolved trajectories were collected under this regime; public cohort 31B scores 0.18–0.20 vs E4B 0.05–0.06; thought summaries on 51/129 vs off 35/129.
**Consequence:** S2 is the primary candidate; S1 is a lean probe; S4 is an off-regime experiment.

## D5 — Two decorrelated finals

**Decision:** choose two submissions that differ on temperature/top_k, budget, and prompt.
**Evidence:** public scores are best-of-many draws with SD ~1.5–2.2 tasks; the private score regresses to the configuration mean and a single run is noisy.
**Consequence:** S2 (T=0.2) + S3 (T=1.0, top_k=64) is the default pair; E4B replaces one only if it solves at least one task on the 4xL4 control.

## D6 — E4B is a lottery ticket

**Decision:** do not sacrifice a 31B final for E4B unless the small-model control solves something.
**Evidence:** E4B repeats identical `read_file` calls for 20+ turns and never edits, locally and in public reports; the bonus leader is 0.10 (6/58), so a single lucky solve can place.
**Consequence:** keep E1–E3 frozen; test one on the 4xL4 solvable panel before selection.

## D7 — Submit-time budget gate

**Decision:** a bundle with `worst_case_hours > 11.5` may be built and evaluated, but `harness.submit` refuses it unless a measured 4xL4 panel summary projects ≤ 11.0 h.
**Evidence:** the 8-min family has a 17.25 h worst case; public scorer runs have produced whole-submission timeouts and no-score slots.
**Consequence:** S1 (11.25 h) is shippable on the worst-case check alone; S2/S3/S4/S5 require a measured panel before submission.

## D8 — top_p = 1.0 arm

**Decision:** freeze S5 as S2 with only `top_p` changed from 0.95 to 1.0.
**Evidence:** public sweep 3/10 at 0.5, 4/10 at 0.8, 6/10 at 1.0.
**Consequence:** evaluate S2 and S5 on the same 21-task panel; promote only if the delta clears the 3-run gate.


---

## v13 Top-10 Cohort Status Update (`2026-11-07` — `100.0%` Complete)

- **Localization & Footer Integrity (`100.0%`):** `localize.py` achieves **`25/25 (100.0%)` File@1** and **`25/25 (100.0%)` SymFile@1** across all 25 scorer-like snapshots, **`21/21 (100.0%)` File@1** across the 21-task solvable panel (both raw issue descriptions and empirical Turn-1 agent queries), and **`0/25 (0.0%)` footer truncation** (`100.0%` preservation of `FILES:` and `RELATED TESTS:` under `MAX_OUT_CHARS = 3800`).
- **All Cohorts Complete (`100.0%`):** Diagnostic cohorts `C1`–`C10` (`10/10 = 100.0%`), problem-class cohorts `Cohort 1`–`Cohort 4` (`4/4 = 100.0%`), and finalist bundle cohorts `S11`–`S35` & `E11`–`E22` (`37/37 = 100.0%` verified via `harness.finals_check` with `0` audit warnings).
- **Frozen v13 Top-10 Cohort:** `S33` (`sha256: 979a2326c06c`, 31B Primary Lean-Fit `11.25h`), `S34` (`sha256: 912791212048`, 31B Decorrelated Final-B $T=1.0, \text{top\_k}=64$ Lean-Fit `11.25h`), `S35` (`sha256: 180ee3fdc050`, 31B Proven 8-Min `17.25h`), `E21` (`sha256: 972a44addca5`, E4B Primary Lean-Fit `11.25h`), and `E22` (`sha256: ad126197bddb`, E4B + `swe_lora` Lean-Fit `11.25h`).
- **Test Suite (`100.0%`):** `458/458` (`100.0%`) pytest unit and integration tests passing.
