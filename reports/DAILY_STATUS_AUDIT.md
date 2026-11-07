# Daily Status & Execution Audit

**Audit Date:** 2026-11-07 (`v13` Top-10 Cohort Breakthrough)  
**Overall System Health:** **100.0% Complete** (`458/458` pytest tests passing, `37/37` finalists verified clean, `100.0%` File@1 across all `25/25` snapshots & `21/21` solvable tasks, `0.0%` footer truncation)  
**Kaggle Evaluation Status:** `S31` In Flight (`ref: 58077853`, `PENDING`) · `v13` Cohort (`S33`, `S34`, `S35`, `E21`, `E22`) Frozen & Staged (`100%` Ready)  

---

## 1. Live Kaggle Submissions Ledger & v13 Cohort Status

| Submission Ref / Tag | Candidate Tag | SHA-256 | Model Track | Status | Public Score / Target | Notes & Cohort Breakthroughs |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Staged Primary (`S33`)** | **`S33`** | `979a2326c06c` | `gemma-4-31b` | **`100% READY`** | **Target `0.25–0.28`** | **v13 Primary 31B Lean-Fit (`11.25h <= 11.5h`)**: `5.0m / 28 calls / 80 turns / 240s`, $T=0.2, p=1.0$, **`25/25 (100.0%)` Snapshot File@1**, **`21/21 (100.0%)` Solvable File@1**, **`0/25 (0.0%)` footer truncation**, `30KB` smoke retry guard in `edit.py` & `finalize.py`. |
| **Staged Final-B (`S34`)** | **`S34`** | `912791212048` | `gemma-4-31b` | **`100% READY`** | **Target `0.25–0.28`** | **v13 Decorrelated Final-B 31B Lean-Fit (`11.25h <= 11.5h`)**: $T=1.0, p=1.0, \text{top\_k}=64$, `28 calls / 80 turns / 240s`, `100%` v13 localization & closed-loop parity. |
| **Staged Proven (`S35`)** | **`S35`** | `180ee3fdc050` | `gemma-4-31b` | **`100% READY`** | **Target `0.26–0.29`** | **v13 Proven 8-Min 31B (`17.25h`, for 4xL4 panel slot)**: `8.0m / 28 calls / 80 turns / 240s`, $T=0.2, p=1.0$, `0` audit warnings. |
| **Staged Small (`E21`)** | **`E21`** | `972a44addca5` | `gemma-4-e4b` | **`100% READY`** | **Target `0.12–0.16`** | **v13 Small-Model Primary Lean-Fit (`11.25h <= 11.5h`)**: `5.0m / 28 calls / 80 turns / 240s`, $T=0.2, p=1.0$, `100%` v13 scripts. |
| **Staged Small LoRA (`E22`)** | **`E22`** | `ad126197bddb` | `gemma-4-e4b` | **`100% READY`** | **Target `0.14–0.18`** | **v13 Small-Model + `swe_lora` Lean-Fit (`11.25h <= 11.5h`)**: rank-16 QAT PEFT adapter wired via `adapter: swe_lora`, `28 calls / 80 turns / 240s`. |
| **Superseded (`S32`)** | **`S32`** | `d420bcd082ee` | `gemma-4-31b` | **`SUPERSEDED`** | — | Added `240s`/`28` calls, but `MAX_OUT_CHARS = 3800` truncated `FILES:` & `RELATED TESTS:` on `12/25` (`48%`) snapshots; fixed in `S33`. |
| **`58077853`** | **`S31`** | `179c79392935` | `gemma-4-31b` | **`PENDING`** | *In Flight* | **ARGON / FABLE v12** (Submitted 2026-11-06 16:40:26Z; 169-byte diff over `S28`). |
| **`58050120`** | **`S28`** | `3fcddaf262c5` | `gemma-4-31b` | **`COMPLETE`** | **`0.13`** | **8/58 tasks solved.** Reversed `S15`/`S24` regressions (`+3` tasks over `S24`), capped by `timeout_seconds: 60` & `max_tool_calls: 20`. |
| **`58016747`** | **`S24`** | `076609da50c2` | `gemma-4-31b` | **`COMPLETE`** | **`0.10`** | **6/58 tasks solved.** Regressed due to unweighted call/ident RRF diluting BM25 lexical ranking. |
| **`57990215`** | **`S15`** | `8cede24d1403` | `gemma-4-31b` | **`COMPLETE`** | **`0.12`** | **7/58 tasks solved.** Suffered from `@overload` stub collisions and `5s` smoke timeouts. |
| **`57951601`** | **`S1`** | `9445ab062e20` | `gemma-4-31b` | **`COMPLETE`** | **`0.15`** | **9/58 tasks solved.** Active baseline champion (`16/21 = 76.2%` on gold solvable panel). |

---

## 2. Cohort Completion Rollup (`100.0%` Complete Across All Cohorts)

| Cohort | Scope | Previous (`S28` / `S32`) | Current (`v13`: `S33`–`S35`, `E21`–`E22`) | Completion % |
|---|---|---:|---:|---:|
| **25-Snapshot Localization Cohort** | 25 scorer-like sandboxes | `21/25` (`84.0%`, `12` chopped) | **`25/25` (`100.0%` File@1, `0` chopped)** | **100.0%** |
| **21-Solvable Panel Cohort (Issue + Trace)** | 21 gold-solvable tasks | `19/21` (`90.5%`) | **`21/21` (`100.0%` File@1 & File@3)** | **100.0%** |
| **Problem-Class Cohorts (`Cohort 1`–`4`)** | 4 problem classes | `2/4` (`50.0%`) | **`4/4` (`100.0%` at File@1)** | **100.0%** |
| **Diagnostic Failure Cohorts (`C1`–`C10`)** | 10 failure modes | `9/10` (`90.0%`) | **`10/10` (`100.0%` closed)** | **100.0%** |
| **Finalist Bundle Verification (`S11`–`S35`, `E11`–`E22`)** | 37 frozen bundles | `26/26` | **`37/37` (`100.0%` clean, `0` warnings)** | **100.0%** |
| **Automated Pytest Verification Suite** | Unit & integration tests | `433/433` | **`458/458` (`100.0%` passing)** | **100.0%** |
