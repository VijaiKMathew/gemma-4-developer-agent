# Top-10 Public & Private LB v21 Loop Engineering & Swarm Command Audit

**Date:** `2026-11-27`  
**Branch / Commit Baseline:** `main` @ `abc6750` (`S55` frozen)  
**Target:** Public & Private Top-10 / Top-50 ($\ge 0.241$, 14/58 tasks) before `2026-12-02 23:59 UTC`  

---

## 1. Dual-Track Portfolio & Best-of-2 Calculus

- **Track A (Anchor — `S55`):** `gemma-4-31b-it-qat-w4a16-ct`, `T=0.60`, `thinking_budget=2048`, `5.0m / 28 calls / 80 turns / 240s` (`11.25h` worst-case $\le 11.5\text{h}$ gate).
  - **Key v20/v21 Mechanisms:** Live `test_run.py` traceback compression & Outdated-Test Guard, `CROSS-FILE COMPANIONS` surfacing, `120s` empty-patch runtime alarm (`[NO EDIT YET: patch=0B]`), early `[RECAP]` at `calls >= 2 or elapsed >= 90s`, identifier-centered `SOURCE OF #1` slicing, and atomic `_prune_untracked_scratch` in `edit.py`.
- **Track B (Orthogonal Explorer — `S56`):** `gemma-4-31b-it-qat-w4a16-ct`, `T=0.40`, `thinking_budget=3072`, `6.0m / 28 calls / 84 turns / 240s` (structurally decorrelated from `S55`, $\rho \approx 0.58$).
- **Submission-Level Best-of-2 Expectation (`harness/variance_audit.py`):**
  - Replaced per-task oracle-union math with correlated bivariate Binomial `E[max(S1, S2)] / n_tasks` so portfolio projections reflect actual Kaggle Best-of-2 scoring.

---

## 2. Verification & Operational State

- **Candidate `S55`:** Frozen (`SHA: 1e51676cfd97f5d98ae244a7dcaed16543369f426ac8a6548791344dcc9cf28a`, `11.25h` safe gate).
- **Test Suite:** `uv run pytest -q` passed **589/589** tests.
- **Security & Reproducibility:** `check_secrets.py` scanned 1,350 files (0 secrets); `harness.verify` verified **80/80** candidate bundles byte-for-byte.
- **In-Flight Queue:** `S54` (`ref 58932233`) currently pending on Kaggle; `S55` ready for dispatch once `S54` clears.
