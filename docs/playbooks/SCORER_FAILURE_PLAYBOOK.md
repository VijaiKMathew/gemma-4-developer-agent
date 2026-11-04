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
