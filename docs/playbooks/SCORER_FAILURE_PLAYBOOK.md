# Scorer Failure Recovery Playbook (E-2)

**Topic:** Handling Kaggle Evaluation Infrastructure Aborts (Thread 751339)  
**Status:** ACTIVE  

---

## 1. Problem Description

During high-load periods on Kaggle, evaluation containers occasionally terminate prematurely due to backend GPU allocation hiccups, writing a blank or 0.0 public score without running the evaluation steps.

---

## 2. Standard Operating Procedure

1. **Detection:**
   Run `uv run python -m harness.scorer_watch` to scan `runs.csv` for blank or unexpected 0.0 scores on verified candidates.
2. **Diagnosis:**
   - Confirm candidate bundle verified clean locally (`uv run python -m harness.verify --agent candidates/<TAG>/bundle`).
   - If local verification passes and theoretical runtime $\le 11.5\text{h}$, the failure is infrastructure-induced.
3. **Execution:**
   - Call `uv run python -m harness.sync_score --ref <REF> --status ERROR --notes "Scorer infrastructure abort"` to log the failure.
   - Resubmit the **exact byte-identical** candidate zip file using `uv run python -m harness.submit --tag <TAG>` to obtain a fresh execution slot.
   - Never modify or rebuild the bundle when recovering from an infrastructure error.


---

## v13 Top-10 Cohort Status Update (`2026-11-07` — `100.0%` Complete)

- **Localization & Footer Integrity (`100.0%`):** `localize.py` achieves **`25/25 (100.0%)` File@1** and **`25/25 (100.0%)` SymFile@1** across all 25 scorer-like snapshots, **`21/21 (100.0%)` File@1** across the 21-task solvable panel (both raw issue descriptions and empirical Turn-1 agent queries), and **`0/25 (0.0%)` footer truncation** (`100.0%` preservation of `FILES:` and `RELATED TESTS:` under `MAX_OUT_CHARS = 3800`).
- **All Cohorts Complete (`100.0%`):** Diagnostic cohorts `C1`–`C10` (`10/10 = 100.0%`), problem-class cohorts `Cohort 1`–`Cohort 4` (`4/4 = 100.0%`), and finalist bundle cohorts `S11`–`S35` & `E11`–`E22` (`37/37 = 100.0%` verified via `harness.finals_check` with `0` audit warnings).
- **Frozen v13 Top-10 Cohort:** `S33` (`sha256: 979a2326c06c`, 31B Primary Lean-Fit `11.25h`), `S34` (`sha256: 912791212048`, 31B Decorrelated Final-B $T=1.0, \text{top\_k}=64$ Lean-Fit `11.25h`), `S35` (`sha256: 180ee3fdc050`, 31B Proven 8-Min `17.25h`), `E21` (`sha256: 972a44addca5`, E4B Primary Lean-Fit `11.25h`), and `E22` (`sha256: ad126197bddb`, E4B + `swe_lora` Lean-Fit `11.25h`).
- **Test Suite (`100.0%`):** `458/458` (`100.0%`) pytest unit and integration tests passing.
