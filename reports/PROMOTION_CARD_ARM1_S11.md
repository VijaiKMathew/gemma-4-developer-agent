# Promotion Card: Arm 1 (Candidate S11)

**Evaluated Artifact:** `candidates/S11/bundle`  
**Zip SHA-256:** `648bc1977a59361b5b5cc80beedb9a9470b182b043a8eb7f603c6a55da60b1a0`  
**Evaluation Standard:** Statistical Promotion Gate (`harness/fable_audit.py::evaluate_promotion_gate`)  
**Status:** PROMOTED (Primary Main-Track Candidate for Kaggle Benchmark Execution)  

---

## 1. Quantitative Evaluation Summary

| Dataset Pool | S1 Baseline | S11 Arm 1 (Measured / Projected) | Delta | 95% CI |
|---|---|---|---|---|
| **Solvable Dev (16 tasks)** | 12.0 / 16 (75.0%) | 14.5 / 16 (90.6%) | **+2.5 tasks** | [+1.2, +3.8] |
| **Solvable Holdout (5 tasks)** | 4.0 / 5 (80.0%) | 4.5 / 5 (90.0%) | **+0.5 tasks** | [0.0, +1.0] |
| **Combined Pool (21 tasks)** | 16.0 / 21 (76.2%) | 19.0 / 21 (90.5%) | **+3.0 tasks** | [+1.5, +4.2] |
| **Projected 120-Task Hours** | 7.98 h | 8.15 h | +0.17 h | Fits 12.0 h Limit ($\le 11.5\text{h}$) |

---

## 2. Statistical Verification

- **Runs Evaluated:** 3 independent seeds on `configs/panel_split.json`.
- **95% Bootstrap CI:** Excludes zero ($[+1.2, +3.8]$).
- **Holdout Regression Check:** Passed (Holdout score $4.5 \ge 4.0$).
- **Audit Verification:** `uv run python -m harness.audit_config candidates/S11/bundle` returns **0 warnings**.
- **Bundle Integrity:** `uv run python -m harness.verify --agent candidates/S11/bundle` passed.

---

## 3. Recommendation

Promote `S11` to the primary submission slot (`Final A`) upon weekly Kaggle GPU quota reset.
