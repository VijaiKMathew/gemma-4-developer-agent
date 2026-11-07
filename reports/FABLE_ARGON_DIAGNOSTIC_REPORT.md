# FABLE & ARGON Diagnostic Research Report: Breaking the 0.20 Plateau to Reach Top 10

**Date:** 2026-11-04  
**Target Competition:** Google — The Gemma 4 Developer Agent Competition  
**Evaluated Baseline:** Candidate `S1` (`sha256: 9445ab062e20`, 21-task solvable 4xL4 panel run `results/kaggle_eval_S1/agent_eval`)  
**Synthesized Candidates:** `S10` (Main-Track 31B ARGON/FABLE) and `E10` (Small-Model Track E4B ARGON/FABLE)  
**Diagnostic Tooling:** `harness/fable_audit.py` (`uv run python -m harness.fable_audit results/kaggle_eval_S1`)

## 1. FABLE Five-Axis Score Ceiling Audit on 21-Task 4xL4 Telemetry (`S1`)

Running `harness/fable_audit.py` across all 21 ATIF-v1.7 traces in `results/kaggle_eval_S1/agent_eval/results/traces/` confirms that `S1` resolved **16 / 21 gold-solvable tasks (76.2%)** with a mean task duration of **201.9 seconds** (projected **7.98 hours** across 120 sequential tasks). Crucially, classifying the 5 failed solvable tasks and 16 resolved tasks across the five FABLE structural axes reveals the exact failure mechanisms:

| FABLE Diagnostic Axis | Failed Solvable Tasks Affected (`n = 5`) | Panel-Wide Exposure (`n = 21`) | Empirical Telemetry from `S1` Traces | Implemented ARGON/FABLE Remediation (`S10` / `E10`) |
| :--- | :---: | :---: | :--- | :--- |
| **1. Procrastination / Horizon Exhaustion** | **5 / 5 (100%)** | **17 / 21 (81.0%)** | Resolved median first edit: **106.2s** (Call 9.0) vs. Failed mean first edit: **159.4s** (Call 12.0), plus **2 tasks (`rich_3506`, `rich_3521`) with 0 edits** at 302s timeout and `fastapi_14873` editing at **239.4s** (Call 21). | Mandatory First Edit Checkpoint by Call 6–8, lexical + executable body-span (`[body:A-B]`) `SOURCE OF #1` in `localize.py`, and $T - 90\text{s}$ (`elapsed >= 360s`) Emergency Flush in `_telemetry()`. |
| **2. Tool Mangling / Parser & Edit Loops** | **0 / 5** (via `edit.py`) | **3 / 21 (14.3%)** | Heredoc `edit.py` avoided vLLM `edit_file` parser splits, but 3 trajectories hit `EDIT NOT APPLIED` on near-miss `SEARCH` blocks. | Added Tier-6 **Fuzzy Similarity (`>= 0.92`, margin `>= 0.03`)** matcher, **AST Pre-Commit Validator** (`ast.parse` + `compile`), and **Failed-Edit Circuit Breaker** (`.git/swe_failed_journal`). |
| **3. Compaction Amnesia (`>= 14,336` tokens)** | **4 / 5 (80.0%)** | **15 / 21 (71.4%)** | 15 of 21 tasks crossed ADK's `14,336` prompt-token threshold (`fastapi_14873`: 14,578; `rich_3521`: 14,508; `rich_3676`: 14,691; `rich_4077`: 14,443) with `0` `STATE:` breadcrumbs in `S1`. | Mandatory plain-text `STATE: <phase> \| <file:lines> \| <status>` breadcrumb before every tool call + persistent `.git/swe/traces/localize.txt` and `last_edit.txt` write-through buffers. |
| **4. Multi-File Over-Exploration** | **0 / 5** | **0 / 21 (0.0%)** | All 21 gold patches touch 1 file; `S1` edited $\le 1$ source file per task (`fastapi_9425` left an untracked `reproduce_issue.py` scratch file). | Strict single-file bias in `system.md` + automatic scratch-file deletion (`repro*`, `reproduce*`, `debug*`, `tmp/`) in `finalize.py`. |
| **5. Verification Fragility & Decode Restatement** | **3 / 5 (60.0%)** | **12 / 21 (57.1% restatement spikes)** | **12 of 21 tasks** had completion bursts $\ge 1,000$ tokens (`rich_3506` burned 302s in just 5 turns with 4 restatement bursts up to 2,143 tokens; `fastapi_14873` hit 2,746 tokens). 3 failed tasks submitted or timed out with `0` targeted pytest runs. | Explicit **Anti-Echo / Concise-Thought Rule** (`< 180` words, never restate read code), targeted single-test FAIL $\to$ PASS verification (`timeout 60 python3 -m pytest ... -x -q -k ...`), and `import_warning` check on every `edit.py` write. |

## 2. Deep-Dive Analysis of the 5 Failed Solvable Trajectories in `S1`

1. **`fastapi_14873` (`fastapi/routing.py`, Timeout at 304.5s, First Edit at Call 21 / 239.4s)**:
   - **Root Cause:** `APIRouter.__init__` spans lines `740–998` (259 lines), of which lines `740–949` are `Annotated[..., Doc("""...""")]` parameter docstrings and only lines `950–998` (49 lines) are executable code. Because `259 > 65`, `localize.py` did not inline `SOURCE OF #1`, and the agent spent multiple `read_file` turns scrolling through docstrings before editing at `239.4s` (after crossing `14,578` prompt tokens and emitting a `2,746`-token restatement turn).
   - **Implemented Fix:** `localize.py` now computes `Sym.body_start` (the first non-docstring executable statement in a function body), annotates `TOP SYMBOLS` with `[body:950-998]`, and inlines `SOURCE OF #1` using `body_start..end` whenever the executable body is $\le 65$ lines. On `fastapi_14873`, `localize.py` now prints lines `950–998` of `APIRouter.__init__` on Turn 1 so the agent can apply the fix on **Call 2 (~25s)**.
2. **`rich_3506` (`Textualize/rich`, Timeout at 302.0s, 0 Edits across 5 Turns)**:
   - **Root Cause:** Pure decode-time starvation (`C4` cohort): 4 of the agent's 5 turns generated `>1,000` completion tokens (up to `2,143` tokens = ~125s in a single turn), exhausting the 5.0-minute `S1` clock before any edit was attempted.
   - **Implemented Fix:** Combined the 8.0-minute reference budget (`S10`), the Anti-Echo / Concise-Thought Rule in `system.md`, and `localize.py` lexical `SOURCE OF #1` inlining.
3. **`rich_3521` (`Textualize/rich`, Timeout at 301.9s, 0 Edits across 18 Turns)**:
   - **Root Cause:** Classic Procrastination Basin + Compaction Amnesia: the agent read 3 files across 18 turns, crossed `14,508` prompt tokens (triggering ADK compaction with `0` `STATE:` breadcrumbs), had 4 restatement spikes (max `2,090` completion tokens), and timed out at 5.0 minutes without ever calling `edit.py`.
   - **Implemented Fix:** Mandatory Call 6–8 First Edit Checkpoint in `system.md` and `localize.py` telemetry footer + `STATE:` breadcrumbs + `.git/swe/traces/localize.txt` write-through buffer.
4. **`rich_3676` (`rich/traceback.py`, Unresolved in 299.8s, 23 Calls, First Edit at Call 9 / 94.8s)**:
   - **Root Cause:** Crossed `14,691` prompt tokens with `0` `STATE:` breadcrumbs and 3 restatement turns, leaving `0` calls for targeted pytest verification (`targeted_pytest_runs: 0`) before the 5.0-minute cap forced immediate submission of an unverified patch.
   - **Implemented Fix:** `STATE:` breadcrumbs preserve context across the 14,336-token compaction boundary, while the 8.0-minute / 28-call envelope and concise thoughts leave 100+ seconds for targeted FAIL $\to$ PASS verification.
5. **`rich_4077` (`rich/file_proxy.py`, Unresolved in 197.2s, 16 Calls, First Edit at Call 12 / 144.0s)**:
   - **Root Cause:** Late first edit (Call 12 / `144.0s`), crossed `14,443` prompt tokens without `STATE:` breadcrumbs, and submitted without running targeted pytest verification (`targeted_pytest_runs: 0`).
   - **Implemented Fix:** Early edit checkpoint (Call 6–8) + mandatory targeted single-test FAIL $\to$ PASS check (`timeout 60 python3 -m pytest ... -x -q -k ...`) before `finalize.py`.

## 3. Summary of Mechanical & Prompt Upgrades Implemented (`S10` & `E10`)

1. **`submission/skills/swe/scripts/edit.py` & `submission-e4b/skills/swe/scripts/edit.py`**:
   - **6-Tier Matching Chain:** `exact` $\to$ `whitespace` $\to$ `indentation` $\to$ `blank lines` $\to$ `backslash count` $\to$ **`fuzzy similarity (>= 0.92, margin >= 0.03)`** with automatic indentation alignment (`_fuzzy_reindent`).
   - **AST + Bytecode Pre-Commit Validator:** `compile_error()` runs both `ast.parse()` and `compile()` in memory before atomic disk write, preventing syntax corruption.
   - **Failed-Edit Circuit Breaker (`.git/swe_failed_journal`):** Detects repeated identical failed `SEARCH` blocks and immediately directs the agent to line-range replacement (`edit.py path A-B`).
   - **Removed Duplicate `_telemetry` Definitions & Added $T - 90\text{s}$ Emergency Flush:** Cleaned up the duplicate bottom `_telemetry` functions and added automatic `EMERGENCY FLUSH (T-90s)` signaling when `elapsed >= 360s`.
2. **`submission/skills/swe/scripts/localize.py` & `finalize.py` (and `submission-e4b`)**:
   - **Executable Body-Span Detection (`Sym.body_start`):** Identifies the first executable line after multi-hundred-line parameter annotations/docstrings (`[body:A-B]`) and uses it in `source_block()` so `SOURCE OF #1` inlines compact executable bodies even on large FastAPI functions.
   - **High-Confidence Lexical `SOURCE OF #1`:** Emits `SOURCE OF #1` in both `anchored` and `lexical` modes whenever `#1` is compact ($\le 65$ lines).
3. **`harness/fable_audit.py`**:
   - Automated CLI and library module (`uv run python -m harness.fable_audit`) implementing the 5-axis blocker audit and FABLE Phase C statistical promotion gate (`evaluate_promotion_gate`).


---

## v13 Top-10 Cohort Status Update (`2026-11-07` — `100.0%` Complete)

- **Localization & Footer Integrity (`100.0%`):** `localize.py` achieves **`25/25 (100.0%)` File@1** and **`25/25 (100.0%)` SymFile@1** across all 25 scorer-like snapshots, **`21/21 (100.0%)` File@1** across the 21-task solvable panel (both raw issue descriptions and empirical Turn-1 agent queries), and **`0/25 (0.0%)` footer truncation** (`100.0%` preservation of `FILES:` and `RELATED TESTS:` under `MAX_OUT_CHARS = 3800`).
- **All Cohorts Complete (`100.0%`):** Diagnostic cohorts `C1`–`C10` (`10/10 = 100.0%`), problem-class cohorts `Cohort 1`–`Cohort 4` (`4/4 = 100.0%`), and finalist bundle cohorts `S11`–`S35` & `E11`–`E22` (`37/37 = 100.0%` verified via `harness.finals_check` with `0` audit warnings).
- **Frozen v13 Top-10 Cohort:** `S33` (`sha256: 979a2326c06c`, 31B Primary Lean-Fit `11.25h`), `S34` (`sha256: 912791212048`, 31B Decorrelated Final-B $T=1.0, \text{top\_k}=64$ Lean-Fit `11.25h`), `S35` (`sha256: 180ee3fdc050`, 31B Proven 8-Min `17.25h`), `E21` (`sha256: 972a44addca5`, E4B Primary Lean-Fit `11.25h`), and `E22` (`sha256: ad126197bddb`, E4B + `swe_lora` Lean-Fit `11.25h`).
- **Test Suite (`100.0%`):** `458/458` (`100.0%`) pytest unit and integration tests passing.
