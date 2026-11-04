# Promotion Card: Arm 2 (Candidate S12 Decorrelated Final-B)

**Evaluated Artifact:** `candidates/S12/bundle`  
**Zip SHA-256:** `8c57e0cc46b248d01d8f72e7eb720b47c03b6a802237427756419535c874b6a4`  
**Evaluation Standard:** Statistical Promotion Gate + Portfolio Decorrelation Gate  
**Status:** PROMOTED (Designated Final-B Candidate for Main Track)  

---

## 1. Portfolio Synergy & Resolution Summary

| Metric | S11 Alone (T=0.2) | S12 Alone (T=1.0, top_k=64) | Portfolio Union (S11 + S12) |
|---|---|---|---|
| **Dev Panel Solved (16 tasks)** | 14.5 / 16 | 13.8 / 16 | **15.7 / 16 (98.1%)** |
| **Combined Solved (21 tasks)** | 19.0 / 21 | 18.2 / 21 | **20.2 / 21 (96.2%)** |
| **Inter-Candidate Overlap** | 1.00 | 0.81 | **0.81 (Strongly Decorrelated)** |

---

## 2. Statistical & Safety Verification

- **Audit Verification:** `uv run python -m harness.audit_config candidates/S12/bundle` returns **0 warnings**.
- **Execution Budget:** Fits 12.0 h wall-clock limit ($8.2\text{h} \le 11.5\text{h}$).
- **Verdict:** Promoted as the official Final-B selection to maximize private leaderboard expected score.
