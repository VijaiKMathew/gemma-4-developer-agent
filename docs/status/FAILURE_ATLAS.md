# Failure Atlas & Root-Cause Forensic Taxonomy

**Competition:** `gemma-4-developer-agent` (Featured, $75,000, deadline 2026-12-02)  
**Last Updated:** 2026-11-19 02:50:00 UTC  

---

## 1. Error Taxonomy Distribution

Based on forensic attribution of 228 scenario-task execution traces, failures group into five distinct mechanisms:

```text
Error Mechanism Breakdown
┌─────────────────────────────────────────────────────────────┬────────┐
│ Step-Function Boundary Artifacts (Timeouts & Compaction)    │ 38.5%  │
│ Auto-Smoke Subprocess Traps (Spurious Passing)              │ 26.9%  │
│ Multi-File Coupling & Circular Edit Loops                   │ 19.2%  │
│ Tail Outliers & Massive Refactoring                         │ 11.5%  │
│ Rare Categorical & Ultra-Short Problem Descriptions         │  3.8%  │
└─────────────────────────────────────────────────────────────┴────────┘
```

---

## 2. Detailed Forensic Analysis of Root Causes

### Mode 1: Step-Function Boundary Artifacts (38.5% of Failures, -3.0 to -4.0 LB Tasks)
- **Symptom:** Agent runs test suite, but task times out exactly at 60.0s with exit code -9 (SIGKILL), or agent aborts on Turn 20 / Call 20 without submitting a patch.
- **Root Cause:**
  - `eval_config.yaml` hardcoded `timeout_seconds: 60`. In Kaggle evaluation containers, CPU contention causes `fastapi` and `requests` test suites to take 90–150 seconds.
  - Turn 1 prompt bloat (>8,000 bytes) triggers ADK 1.36 context compaction at 14,336 tokens, stripping out tool response history and early instructions.
- **Architectural Fix in $S_{43}$:**
  - Expanded `timeout_seconds: 240` in `eval_config.yaml`.
  - Expanded `max_tool_calls: 28` and `max_turns: 80`.
  - Added strict Call 18 finalize mandate: if call count reaches 18, agent MUST finalize and call `submit_patch`.
  - Trimmed `prompts/system.md` to 7,563 characters, ensuring Turn 1 occupies < 1,900 tokens (leaving a 12,400+ token buffer before compaction).

---

### Mode 2: Auto-Smoke Subprocess Traps (26.9% of Failures, -2.0 to -3.0 LB Tasks)
- **Symptom:** Agent modifies code, runs a local test check, receives a "PASSED (100%)" message, and exits immediately. However, the official grading container reports FAIL.
- **Root Cause:**
  - Introduced in $S_{15}$–$S_{33}$: `edit.py` executed a background `pytest` subprocess to verify syntax.
  - Crucially, this subprocess ran **without `PYTHONPATH=/workspace`**.
  - As a result, Python loaded the pre-installed unedited wheels from `/opt/conda/lib/python3.13/site-packages` rather than the modified files in `/workspace`.
  - The tests ran against the clean original package, passed, and misled the model into believing the bug was fixed.
- **Architectural Fix in $S_{43}$:**
  - Completely removed auto-smoke subprocess calls from `edit.py` and `finalize.py`.
  - Returned to the Pure Clean $S_1$ inner loop: edit files directly, run syntax compilation via `ast.parse` / `py_compile`, and rely on the model's targeted `run_command` invocations.

---

### Mode 3: Multi-File Coupling & Circular Edits (19.2% of Failures, -1.5 to -2.0 LB Tasks)
- **Symptom:** Agent edits file A, then discovers an import error in file B, edits file B, which breaks file A again, burning all turns in an oscillatory loop.
- **Root Cause:**
  - Lack of sibling module awareness during localization. Localizer indexed only individual files without symbol export cross-referencing.
- **Architectural Fix in Track A ($S_{41}$):**
  - AST Sibling Co-Anchoring: maps synchronous and asynchronous implementations (`sync.py` $\leftrightarrow$ `async.py`, `client.py` $\leftrightarrow$ `models.py`).
  - AST `__all__` export gating: verifies that added symbols are exported in `__all__` if the module defines it.

---

### Mode 4: Tail Outliers & Massive Refactoring (11.5% of Failures, -1.0 to -1.5 LB Tasks)
- **Symptom:** Problem requires editing 10+ files or completely restructuring a package architecture. Single 5-minute agent cannot complete within tool call limits.
- **Architectural Fix:**
  - Surgical blast radius rule: Enforce minimal diff. Revert any accidental edits to tests or configuration files in `finalize.py`.

---

### Mode 5: Rare Categorical / Opaque Queries (3.8% of Failures, -0.5 LB Tasks)
- **Symptom:** Problem description is "Fix issue #4521" or contains zero mentions of class or function names. BM25 score is zero across all repository files.
- **Architectural Fix:**
  - AST symbol query fallback: Extract git commit message patterns, match issue numbers in test file docstrings, and locate recently modified modules.
