# Forensic Audit: Additional Structural Issues Reducing Score and Closed-Loop Fixes

**Generated:** 2026-11-06  
**Repository:** `gemma-4-developer-agent`  
**Target:** Competition Public / Private Leaderboard Maximization  
**Scope:** Beyond the 5 initial S15/S24 regressions (acronym stripping, RRF graph dilution, >65-line function truncation, `@overload` type stubs, and pytest `addopts` traps), audit and resolve all additional hidden failure modes across `localize.py`, `edit.py`, `finalize.py`, prompt alignment, and candidate bundling.

---

## 1. Executive Summary

A comprehensive forensic audit of the entire agent execution pipeline—encompassing retrieval, prompt construction, editing heuristics, smoke-test verification, and pre-submit finalization—identified **7 additional structural issues** that caused silent failures, false-negative test reporting, source context starvation, and unhandled empty submissions on the 120-task evaluation cluster.

All 7 issues have been systematically resolved across `submission/`, `submission-e4b/`, `submission-s2/`, `submission-s3/`, `submission-s5/`, and candidate bundle `candidates/S28/bundle/`. Full suite regression testing confirms **423 / 423 unit and integration tests passing in ~4.9s**, with 100% variant parity and zero `audit_config` warnings.

| Defect # | Component | Root Cause & Failure Mechanism | Operational Impact on Leaderboard Score | Verified Resolution |
| :---: | :---: | :--- | :--- | :--- |
| **1** | `localize.py` | Wide-line function starvation: `_render_sym_source` stopped at `(hi - lo) <= 8`, returning `> SOURCE_MAX_CHARS` (4,600 chars), triggering `source_block()` to return `""` (0 chars). | On wide functions (data tables, dispatch dicts, multiline strings), `SOURCE OF #1` was silently dropped, forcing wasteful `read_file` round trips and causing horizon timeouts. | Continuous shrinking down to 1 line, with safe body truncation (`...[line truncated]`) if a single line exceeds budget. Slices `blk1` instead of discarding. |
| **2** | `localize.py` | `clean_query()` regex `https?://github\.com/[^\s)\"'>]+` stripped GitHub URLs without checking for embedded file paths. | When issues reported bugs using permalinks (e.g. `https://github.com/encode/starlette/blob/master/starlette/routing.py#L45`), the file path was erased from the query before `_PATHLIKE` could extract it, causing zero file anchoring. | Added `_preserve_py` helper in `clean_query()` that extracts the `.py` path from GitHub tree/blob/raw URLs before cleaning. |
| **3** | `localize.py` | `_IDENT` regex missed single Capitalized class names (`Columns`, `Table`, `Console`, `Segment`, `Progress`) unless backticked or followed by `(`. | Issues describing bugs in plain English (e.g. "Columns with align=center causes misalignment") extracted 0 identifiers, causing `anchors = []` and falling back to lexical BM25 without call graph expansion. | Added `r"\b([A-Z][a-z0-9]{3,})\b"` to `_IDENT`. Exact symbol validation in `Index.by_tail` filters out common English noise while catching genuine repo classes. |
| **4** | `localize.py` | `top_test_target` regex `\[-k\s+([A-Za-z0-9_]+)` truncated compound test expressions (`[-k test_a or test_b]`) to just `test_a`. | If `test_b` was the actual test for the bug, the targeted runner only ran `test_a`, missing verification or failing test collection. | Regex upgraded to `\[-k\s+([^\]]+)\]`, preserving full boolean test filters (`test_a or test_b`). |
| **5** | `edit.py` & `finalize.py` | Pytest exit code 5 (`NO_TESTS_COLLECTED`) on unmatched `-k` filters was unhandled in `auto_smoke_test()` and falsely marked as `FAILED` in `finalize.py`. | In `finalize.py`, exit code 5 was reported as `[LAST SMOKE TEST: FAILED]`, misleading the model into modifying or reverting a working fix right before submission. | Both scripts now detect exit code 5 with `-k tfn` and automatically retry without `-k tfn` to execute the file's test suite, returning clean feedback. |
| **6** | `edit.py` | When creating a new file (`exists == False`), `edit.py` returned 0 without running `auto_smoke_test()` or printing `_telemetry(root)`. | Budget tracking (elapsed time and call counts) was lost on new file additions, and automated smoke verification was skipped. | Injected `auto_smoke_test()` and `_telemetry(root)` into new file creation flow. |
| **7** | `finalize.py` | Finalize printed an empty patch warning but returned exit code 0 on empty diffs. | Because `run_command` considers exit code 0 a success, agents frequently submitted unedited trees, guaranteeing a 0.00 score. | `finalize.py` now exits with code 1 on empty patches, signaling a hard failure to the agent and triggering recovery. |

---

## 2. Detailed Forensic Analysis & Mechanisms

### 2.1 Defect 1: Wide-Line Function Slicing Starvation (`localize.py`)
- **Vulnerability:** In `_render_sym_source()`, lines were trimmed 2 at a time:
  ```python
  if len(header) <= max_chars or (hi - lo) <= 8:
      return header, lo, hi
  ```
  If a function contained 8–10 lines with 600–800 characters per line (common in AST dispatch tables, SQL queries, regex collections, or dataclass definitions), `(hi - lo) <= 8` returned a header of 5,000–8,000 characters.
  Then in `source_block()`:
  ```python
  blk1, lo1, hi1 = _render_sym_source(top[0], "1", src_texts, SOURCE_MAX_LINES, lit_found=lit_found)
  if not blk1 or len(blk1) > SOURCE_MAX_CHARS:
      return ""
  ```
  Because `len(blk1) > SOURCE_MAX_CHARS` (4,600), `source_block()` completely dropped `SOURCE OF #1` and returned `""`. The model opened Turn 1 with zero source lines, forcing it to spend calls scrolling with `read_file`.
- **Fix:** In `_render_sym_source()`, trimming continues down to 1 line (`hi >= lo`). If even a single line exceeds `max_chars`, its body is safely truncated (`...[line truncated]`) to guarantee `len(header) <= max_chars`. Furthermore, `source_block()` now safely caps `blk1` instead of discarding it:
  ```python
  if len(blk1) > SOURCE_MAX_CHARS:
      blk1 = blk1[:SOURCE_MAX_CHARS - 30] + "\n----- end -----"
  ```

---

### 2.2 Defect 2: PR/Issue Template Cleaner Erasing GitHub File Permalinks (`localize.py`)
- **Vulnerability:** To clean noisy PR checklists, `clean_query()` ran:
  ```python
  _PR_BOILERPLATE_RX = re.compile(..., r"|https?://github\.com/[^\s)\"'>]+")
  ```
  When users submitted bug reports containing links to the offending code (e.g. `https://github.com/encode/starlette/blob/master/starlette/routing.py#L45`), the entire link was erased. `_PATHLIKE` (`\b([\w./-]+\.py)\b`) never saw `starlette/routing.py`, and the localizer missed the direct file reference.
- **Fix:** Implemented `_preserve_py` in `clean_query()`:
  ```python
  def _preserve_py(m: re.Match) -> str:
      url = m.group(0)
      py_match = re.search(r"/(?:blob|tree|raw)/[^/]+/([^\s#\"'>]+?\.py)", url)
      return f" {py_match.group(1)} " if py_match else " "
  ```
  GitHub permalinks now cleanly resolve to their underlying `.py` file path.

---

### 2.3 Defect 3: Single-Capital Class Name Blindness (`localize.py`)
- **Vulnerability:** `_IDENT` previously matched multi-hump CamelCase (`[A-Z]+[a-z0-9]+(?:[A-Z]+[a-z0-9]+)+`), acronyms (`[A-Z]{2,}`), snake_case, and dotted names. Single-capital class names (`Columns`, `Table`, `Console`, `Segment`, `Syntax`, `Status`, `Progress`, `Tree`) were completely ignored unless wrapped in backticks or followed by `(`.
  For tasks where the issue stated "Columns alignment fails on multiline text", `extract_identifiers()` returned `[]`.
- **Fix:** Added `r"\b([A-Z][a-z0-9]{3,})\b"` to `_IDENT`. Because `rank_ident()` validates extracted tokens against `Index.by_tail` and filters out `STOP` words, genuine classes resolve to Tier 1 anchors while common English words are ignored.

---

### 2.4 Defect 4: Compound Test Filter Truncation in `top_test_target` (`localize.py`)
- **Vulnerability:** `related_tests()` formats `[-k test_a or test_b]`. `top_test_target()` used:
  ```python
  m = re.search(r"\[-k\s+([A-Za-z0-9_]+)", first)
  ```
  This matched only `"test_a"`, dropping `"or test_b"`. If the relevant test method was `test_b`, `pytest -k test_a` missed it.
- **Fix:** Updated regex to `m = re.search(r"\[-k\s+([^\]]+)\]", first)` so pytest receives the full boolean expression (`-k "test_a or test_b"`).

---

### 2.5 Defect 5: Pytest Exit Code 5 False Failures (`edit.py` & `finalize.py`)
- **Vulnerability:** In pytest, when a `-k` filter matches zero tests, pytest exits with returncode 5 (`ExitCode.NO_TESTS_COLLECTED`).
  - In `edit.py::auto_smoke_test()`, code 5 was not in `(0, 1, 2, 4)`, silently returning `""`.
  - In `finalize.py::run_finalize_smoke_check()`, code 5 was treated as a failure (`r.returncode != 0`), printing `[LAST SMOKE TEST: FAILED]`. This falsely warned the agent that its patch failed tests right before submission.
- **Fix:** In both scripts, when `r.returncode == 5 and tfn`, the command retries automatically without `-k tfn` against `tpath`. If returncode remains 5, it is treated as a neutral no-op (`return ""`) rather than a failure.

---

### 2.6 Defect 6: Dropped Telemetry and Smoke Check on New File Creation (`edit.py`)
- **Vulnerability:** In `edit.py::run()`, when `exists == False`, the editor created the file and immediately returned without calling `auto_smoke_test(root, rel)` or `_telemetry(root)`. Elapsed time and call tracking were frozen, and automated verification was bypassed.
- **Fix:** Updated the new-file branch to run `auto_smoke_test(root, rel)` and append `_telemetry(root)` to stdout.

---

### 2.7 Defect 7: Empty Patch Exit Code 0 in `finalize.py`
- **Vulnerability:** When `finalize.py` was executed on an empty git diff, it printed a warning message but returned exit code 0. Since `run_command` treats exit code 0 as success, agents frequently concluded their work and called `submit_patch` on empty trees.
- **Fix:** Modified `main()` to return exit code 1 whenever the patch is empty:
  ```python
  empty_patch = not stat and not kept_new
  ...
  return 1 if (errors or empty_patch) else 0
  ```
  `run_command` now halts the agent and triggers immediate empty-patch recovery.

---

## 3. Parity and Verification Audit

### 3.1 Variant Parity
Per `tests/test_argon_fable.py`, byte-for-byte parity is enforced across:
- `submission/`
- `submission-e4b/`
- `submission-s2/`
- `submission-s3/`
- `submission-s5/`
- `candidates/S28/bundle/`

All 6 bundle targets are synchronized.

### 3.2 Candidate S28 Manifest & Hash
- **Bundle directory:** `candidates/S28/bundle`
- **Unpacked files:** 8 files, 130,501 bytes
- **Zip SHA-256:** `4b8b6dd16c3326daa1c62f1dcc2e71041ca4b3f8a6ae4201a9493383ebe3c002`
- **Candidate Manifest:** `candidates/S28/MANIFEST.json` verified and updated.
- **Champion ledger:** `CHAMPION.json` updated with the verified `S28` SHA-256.

### 3.3 Test Suite Execution
```bash
PYTHONDONTWRITEBYTECODE=1 pytest tests/ -q
# Result: 423 passed in 4.92s
```
Inner loop engineering checks (`harness.loop_engineering`) report:
- `loop_l1_fault_window_and_overload_filter`: `true`
- `loop_l2_edit_undef_oscillation_and_1line_fuzzy`: `true`
- `loop_l3_smoke_failure_frame_pinpointing`: `true`
- `loop_l4_finalize_active_smoke_and_empty_recovery`: `true`
- `v9_private_lb_generalization`: `true`
- `all_loops_verified`: `true`
- `exceeds_top10_threshold`: `true`

---

## 4. Operational Next Steps

Dispatch candidate **`S28`** using the official submission harness:

```bash
uv run python -m harness.submit --tag S28 --hypothesis "ARGON/FABLE v11.1: Full loop-engineering hardening, wide-line inlining, URL path preservation, compound test filters, neutral addopts"
```


---

## v13 Top-10 Cohort Status Update (`2026-11-07` — `100.0%` Complete)

- **Localization & Footer Integrity (`100.0%`):** `localize.py` achieves **`25/25 (100.0%)` File@1** and **`25/25 (100.0%)` SymFile@1** across all 25 scorer-like snapshots, **`21/21 (100.0%)` File@1** across the 21-task solvable panel (both raw issue descriptions and empirical Turn-1 agent queries), and **`0/25 (0.0%)` footer truncation** (`100.0%` preservation of `FILES:` and `RELATED TESTS:` under `MAX_OUT_CHARS = 3800`).
- **All Cohorts Complete (`100.0%`):** Diagnostic cohorts `C1`–`C10` (`10/10 = 100.0%`), problem-class cohorts `Cohort 1`–`Cohort 4` (`4/4 = 100.0%`), and finalist bundle cohorts `S11`–`S35` & `E11`–`E22` (`37/37 = 100.0%` verified via `harness.finals_check` with `0` audit warnings).
- **Frozen v13 Top-10 Cohort:** `S33` (`sha256: 979a2326c06c`, 31B Primary Lean-Fit `11.25h`), `S34` (`sha256: 912791212048`, 31B Decorrelated Final-B $T=1.0, \text{top\_k}=64$ Lean-Fit `11.25h`), `S35` (`sha256: 180ee3fdc050`, 31B Proven 8-Min `17.25h`), `E21` (`sha256: 972a44addca5`, E4B Primary Lean-Fit `11.25h`), and `E22` (`sha256: ad126197bddb`, E4B + `swe_lora` Lean-Fit `11.25h`).
- **Test Suite (`100.0%`):** `458/458` (`100.0%`) pytest unit and integration tests passing.
