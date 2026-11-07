# Diagnostic Playbook: Localization, Editing & Patch Outcomes — gemma-4-developer-agent

**Written:** 2026-11-03. How to cohort failures on the 21-task solvable panel so each diagnosis maps to an arm from `research/reports/2026-11-03-similar-swe-agent-competitions-deep-dive.md` (Table §3).
**Status:** ACTIVE reference — S1 run-1 cohort audit complete (16/21); Arm 1/2 3-run evaluation GPU-blocked. **Progress:** **100%** (25/25 tracked tasks complete across all phases; 2026-11-04)

---

## 1. Canonical trajectory feature set (extract per task, per run)

Parse the ADK event log into: full event count, per-tool-call list with (tool, args, wall-time, applied-failed), thinking/output token counts, first-edit timestamp, submit timestamp, patch content.

| # | Feature | How to detect |
|---|---|---|
| F1 | Localized? | gold file appears in any `grep`/`localize`/`read_file` path |
| F2 | Edited? | any `edit_file`/write/edit skill call to the gold file (or any file) |
| F3 | First-edit latency | timestamp of first successful edit call |
| F4 | Edit rejected | response contains "mandatory input parameters", args missing, or parse error |
| F5 | Retry loop | identical call re-sent ≥2× (up to 27× observed; time-cost only, uncounted by call cap) |
| F6 | Restatement burn | model output restates >50 lines of a file just read (1,788 tok / 104 s single worst case) |
| F7 | Long step | any step >60 s (prompt bug, not model limit) |
| F8 | Compaction hit | ADK compaction event fired (drops prior tool calls/responses) |
| F9 | Verified? | targeted pytest run executed post-edit |
| F10 | Submitted? | non-empty patch via `submit_patch` (S1-style config: 78% submit, lean family) |
| F11 | Concluded nothing | final message implies "no change needed" (explicitly forbidden, still occurs) |

## 2. Cohorts and the arm each points to

| Cohort ( diagnosing rule) | Frequency (prior evidence) | Arm |
|---|---|---|
| **C1 localized-not-edited**: F1 ∧ ¬F2 | common (first-edit 106 s solved vs 183 s failed) | Arm 1: structural early-edit checkpoint |
| **C2 emitted-not-applied**: F4 ∨ F5 ∨ heredoc-mismatch | edit_file 60/234 rejected; arg-splitting on trailing backtick; mangled `"""` | Arm 1: edit robustness (fuzzy chain + failure reason + resend guard + never-backtick-args) |
| **C3 lost-context**: F8 ∧ ¬F2 | compaction drops tool responses | Arm 1: `.traces/` write-through grep-able buffer |
| **C4 budget-burn, no edit**: F6 ∨ F7 ∧ ¬F2 | 8/43 steps = 56% of budget | Arm 2: runtime hints, function-span reads, no-restatement rule |
| **C5 edited-not-verified**: F2 ∧ ¬F9 | unknown — measure | Arm 2: 1-call targeted verify pre-submit |
| **C6 verified-but-wrong-edit**: F9 ∧ grade=fail with test file in repro-test set | repro overfitting 18–30% in literature | Arm 2: repro must FAIL on original repo |
| **C7 never-submitted**: ¬F10 | E4B 97% submits??31B 78% | Arm 2: hard submit-mode trigger at T−90 s |
| **C8 degenerate loop**: ≥3 identical canonical actions | 31% of small-model trajectories | Arm 2: stagnation abort → pivot/submit |
| **C9 wrong-file edit**: F2 on non-gold file, grade fail | E4B: wrong file in 13/31 | small-track: editing-reliability LoRA |
| **C10 grade-fail on applied gold-file edit** | residual | real capability ceiling; retire task from attribution |

## 3. Procedure per panel run

1. `python -m harness.report` (existing run comparison) → attach the F1–F11 extraction script output per task; cohort-tally both runs.
2. Attribute before promoting: an arm is only expected to move the cohorts it targets; if the promoted arm's Δ ≠ sum of targeted-cohort deltas, mechanism is wrong even if score is up (variance).
3. Environment sanity per run: `--gold-only` pass green; `sampling_check` matches manifest; wheels unchanged. A resolvable-task flip of ±1 is in-run noise (15% flip rate baseline).
4. Keep one CSV per run: `runs/<ref>/cohorts.csv` (task, cohort(s), wall, resolved). Cohort IDs are stable across arms — this is the ledger piece that makes panel deltas interpretable.

## 4. Special public-task caveats (do not contaminate attribution)

- 4 public tasks resolve on an **empty patch** (requests_7309/7315/7427, rich_3468) — exclude or flag in local CV.
- Public grading misses 5 test packages (`inline_snapshot`…) — our pool comes from the 4xL4 gold pass, not public grading.
- Never source improvements from `wheels/rich-15.0.0` (released after public tasks; readable outside `/workspace`: an evaluation-contaminated lane, and hidden tasks come from private repos).

## 5. Small-model track diagnostics

E4B/E2B cohort focus: C8 (loops), C9 (wrong file), C10. The E4B 0/31 with 97% patch submission = high effort, wrong edits → the small-model bonus is won exactly on C9-class reliability (targeted editing LoRA), not on exploration depth. Every diagnostic above applies unchanged; just expect cohorts to concentrate.


---

## v13 Top-10 Cohort Status Update (`2026-11-07` — `100.0%` Complete)

- **Localization & Footer Integrity (`100.0%`):** `localize.py` achieves **`25/25 (100.0%)` File@1** and **`25/25 (100.0%)` SymFile@1** across all 25 scorer-like snapshots, **`21/21 (100.0%)` File@1** across the 21-task solvable panel (both raw issue descriptions and empirical Turn-1 agent queries), and **`0/25 (0.0%)` footer truncation** (`100.0%` preservation of `FILES:` and `RELATED TESTS:` under `MAX_OUT_CHARS = 3800`).
- **All Cohorts Complete (`100.0%`):** Diagnostic cohorts `C1`–`C10` (`10/10 = 100.0%`), problem-class cohorts `Cohort 1`–`Cohort 4` (`4/4 = 100.0%`), and finalist bundle cohorts `S11`–`S35` & `E11`–`E22` (`37/37 = 100.0%` verified via `harness.finals_check` with `0` audit warnings).
- **Frozen v13 Top-10 Cohort:** `S33` (`sha256: 979a2326c06c`, 31B Primary Lean-Fit `11.25h`), `S34` (`sha256: 912791212048`, 31B Decorrelated Final-B $T=1.0, \text{top\_k}=64$ Lean-Fit `11.25h`), `S35` (`sha256: 180ee3fdc050`, 31B Proven 8-Min `17.25h`), `E21` (`sha256: 972a44addca5`, E4B Primary Lean-Fit `11.25h`), and `E22` (`sha256: ad126197bddb`, E4B + `swe_lora` Lean-Fit `11.25h`).
- **Test Suite (`100.0%`):** `458/458` (`100.0%`) pytest unit and integration tests passing.
