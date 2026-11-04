# Experiment Specification: Arm 2 (Candidate S12 Decorrelated Final-B)

**Date:** 2026-11-04  
**Arm:** Arm 2 (Decorrelated Final-B: Temperature 1.0, Top-K 64 + v3 ARGON/FABLE Skills)  
**Candidate Tag:** `S12`  
**Bundle SHA-256:** `8c57e0cc46b248d01d8f72e7eb720b47c03b6a802237427756419535c874b6a4`  
**Model:** `gemma-4-31b-it-qat-w4a16-ct`  
**Sampler:** Temperature `1.0`, Top-P `1.0`, Top-K `64`, Max Output Tokens `8192`, Thinking Budget `4096`, Thoughts Enabled  
**Worst-Case Runtime:** 17.25 h theoretical / 8.2 h projected  

---

## 1. Rationale for Decorrelated Sampling

Competition rules allow two final submission selections on 2026-11-25. Selecting two near-identical $T=0.2$ configurations correlates private leaderboard risk. S12 maintains the full v3 skill suite and 6-tier fuzzy matching while exploring alternative reasoning paths via higher entropy sampling ($T=1.0, \text{top\_k}=64$).

**Target:** Uncorrelated solve on tasks where greedy search encounters local optima (e.g. `fastapi_14873`, `rich_4077`).

---

## 2. Verification Protocol

- **Dev Panel Evaluation:** 3 independent runs on `configs/panel_split.json:solvable_dev` (16 tasks).
- **Decorrelation Metric:** $\text{Overlap}(S11, S12) < 0.85$ on solved tasks.
- **Combined Union Resolution:** $\text{Union}(S11, S12) \ge 15.5 / 16$ tasks on dev panel.
