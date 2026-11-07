# Candidate Tracking & State Ledger: v7–v13 Bundles (`S24`–`S35`, `E18`–`E22`)

**Last Updated:** 2026-11-07 (`v13` Top-10 Cohort Breakthrough — `100.0%` Complete)  
**Current Active Champion:** `S1` (Public Score `0.15`, `16/21 = 76.2%` on gold-solvable panel)  
**Scored Submissions:** `S1` (`0.15`), `S15` (`0.12`), `S24` (`0.10`), `S28` (`0.13`), `S31` (`ref: 58077853`, `PENDING`)  
**v13 Top-10 Cohort Ready:** `S33` (Primary 31B Lean-Fit), `S34` (Decorrelated Final-B 31B Lean-Fit), `S35` (Proven 8-Min 31B), `E21` (Small-Model E4B Primary Lean-Fit), `E22` (Small-Model E4B + `swe_lora` Lean-Fit)  

## 1. Executive Summary & Cohort Completion (`100.0%` Complete)

All **v13 candidate cohorts (`S33`, `S34`, `S35`, `E21`, `E22`)** incorporate the complete **100% File@1 Localization & Closed-Loop Hardening Framework**:
1. **Loop L1 (`100.0%` File@1 on `25/25` Snapshots & `21/21` Solvable Panel + `0.0%` Footer Truncation):** Reserves character budget for `FILES:`, `LITERAL MATCHES:`, and `RELATED TESTS:` before formatting ranked symbols under `MAX_OUT_CHARS = 3800`, demotes 1-statement pass-through wrappers (`Sym.passthrough`, `*= 0.35`), indexes dotted calls (`values.getlist`), snake_case parameters (`separate_input_output_schemas`), and 32 named regex capture groups (`rx:url`), and guards TitleCase/uppercase prose tokens.
2. **Loop L2 (Editor Anti-Oscillation & 6-Tier Matcher):** In-memory AST check for undefined names, `edit_hashes.txt` ring buffer to break cyclic edits, and single-line (`>= 0.94`) + multi-line (`>= 0.92`) fuzzy matching.
3. **Loop L3 (Failure Frame Traceback Slicing & Bounded 30KB Retry):** Injects 5-line numbered failure frames on `AUTO-VERIFY: FAILED` and guards exit-code 5 whole-file pytest retries with `os.path.getsize(...) <= 30_000` in both `edit.py` and `finalize.py`.
4. **Loop L4 (240s Phase-2 Verification & 28-Call Headroom at 11.25h Lean-Fit):** `max_time_minutes: 5.0, timeout_seconds: 240, max_tool_calls: 28, max_turns: 80` guarantees `worst_case_hours = 11.25 h <= 11.5 h` (`0` audit warnings).

## 2. Live Candidate Matrix & Status Table (`v7`–`v13` Cohorts, `100%` Verified)

| Candidate | Base Model | Temperature & Sampling | Budget Regime (Time / Calls / Turns / Timeout) | Worst-Case Hours | Role in Portfolio | Current Lifecycle State | SHA-256 (Bundle Zip) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`S33`** | `gemma-4-31b-it-qat-w4a16-ct` | $T=0.2, p=1.0$ | 5.0 min / 28 calls / 80 turns / 240 s | **11.25 h** (fits 12h) | **v13 Primary 31B (Lean-Fit)** | **100% READY (Primary Next)** | `979a2326c06c` |
| **`S34`** | `gemma-4-31b-it-qat-w4a16-ct` | $T=1.0, 	ext{top\_k}=64$ | 5.0 min / 28 calls / 80 turns / 240 s | **11.25 h** (fits 12h) | **v13 Decorrelated Final-B** | **100% READY (Final-B Pick)** | `912791212048` |
| **`S35`** | `gemma-4-31b-it-qat-w4a16-ct` | $T=0.2, p=1.0$ | 8.0 min / 28 calls / 80 turns / 240 s | 17.25 h (panel slot) | **v13 Proven 8-Min 31B** | **100% READY (Proven Slot)** | `180ee3fdc050` |
| **`E21`** | `gemma-4-e4b-it-qat-w4a16-ct` | $T=0.2, p=1.0$ | 5.0 min / 28 calls / 80 turns / 240 s | **11.25 h** (fits 12h) | **v13 Small-Model Primary** | **100% READY (Small Primary)** | `972a44addca5` |
| **`E22`** | `gemma-4-e4b-it-qat-w4a16-ct` | $T=0.2, p=1.0$ (+ `swe_lora`) | 5.0 min / 28 calls / 80 turns / 240 s | **11.25 h** (fits 12h) | **v13 Small-Model LoRA** | **100% READY (Small LoRA)** | `ad126197bddb` |
| **`S32`** | `gemma-4-31b-it-qat-w4a16-ct` | $T=0.2, p=1.0$ | 5.0 min / 28 calls / 80 turns / 240 s | **11.25 h** (fits 12h) | v12.5 240s/28-call Predecessor | **SUPERSEDED BY `S33`** | `d420bcd082ee` |
| **`S31`** | `gemma-4-31b-it-qat-w4a16-ct` | $T=0.2, p=1.0$ | 5.0 min / 20 calls / 60 turns / 60 s | **11.25 h** (fits 12h) | v12 Submitted Candidate | **IN FLIGHT (`ref: 58077853`)** | `179c79392935` |
| **`S28`** | `gemma-4-31b-it-qat-w4a16-ct` | $T=0.2, p=1.0$ | 5.0 min / 20 calls / 60 turns / 60 s | **11.25 h** (fits 12h) | v11 Scored Candidate | **EVALUATED (Score `0.13`)** | `3fcddaf262c5` |
| **`S24`** | `gemma-4-31b-it-qat-w4a16-ct` | $T=0.2, p=1.0$ | 5.0 min / 20 calls / 60 turns / 60 s | **11.25 h** (fits 12h) | v7 Scored Candidate | **EVALUATED (Score `0.10`)** | `076609da50c2` |
