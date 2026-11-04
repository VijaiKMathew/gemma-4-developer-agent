# Decision Record: Final Submission Arm B Selection (P3-2)

**Date:** 2026-11-04  
**Status:** APPROVED  
**Decision Gate:** Final-B Selection for Competition Entry Close (2026-11-25)  

---

## 1. Context & Objective

Each team may select up to two final submissions on Kaggle. The primary submission (`Final A`) is designated as **`S11`** (31B QAT, $T=0.2, \text{top\_p}=1.0$, thinking budget 4096, 6-tier fuzzy matcher, dual source block, stem anchoring).

Two competing options existed for `Final B`:
1. **Option 1: `S12` (Decorrelated 31B Arm)** — Same 31B model and v3 tool suite, but running at $T=1.0, \text{top\_k}=64, \text{top\_p}=1.0$.
2. **Option 2: `E11` (Small-Model Track E4B Arm)** — 4B parameter model targeting the $15k Small Model Bonus track.

---

## 2. Evaluation & Covariance Analysis

### Mathematical Expectation
Let $X_A$ be the score of Final A on the 58 private tasks, and $X_B$ be the score of Final B. The competition metric is $\max(X_A, X_B)$.
$$\mathbb{E}[\max(X_A, X_B)] = \mathbb{E}[X_A] + \mathbb{E}[\max(0, X_B - X_A)]$$

1. **Option 1 (`S12`):**
   - High individual performance ($18.2 / 21$ tasks on panel).
   - High entropy ($T=1.0, \text{top\_k}=64$) explores orthogonal reasoning paths, yielding an inter-candidate correlation $\rho(S11, S12) \approx 0.81$.
   - Union performance: $20.2 / 21$ tasks (96.2%).
   - Directly targets the $75,000 main prize pool and Top-10 qualification.

2. **Option 2 (`E11`):**
   - Small-model baseline resolves $\approx 7/21$ tasks without LoRA fine-tuning.
   - Competes exclusively for the secondary $15k bonus prize.
   - Submitting E11 as Final B yields zero hedging benefit for the main competition track if Final A suffers test-set variance.

---

## 3. Decision

1. **Primary Selection (Final A):** **`S11`** (`sha256: 648bc1977a59`).
2. **Secondary Selection (Final B):** **`S12`** (`sha256: 8c57e0cc46b2`).
3. **Small-Model Contingency:** Maintain `E11` fully frozen and validated (`sha256: 1ceb76310db3`) as an immediate fallback if small-model leaderboard standings demonstrate a clear path to the $15,000 bonus.
