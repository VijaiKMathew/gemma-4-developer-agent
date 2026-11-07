# Decision Record: Final Submission Arm B Selection (P3-2)

**Date:** 2026-11-04 (Updated 2026-11-05 for ARGON/FABLE v5)  
**Status:** APPROVED  
**Decision Gate:** Final-B Selection for Competition Entry Close (2026-11-25)  

---

## 1. Context & Objective

Each team may select up to two final submissions on Kaggle. With `S15` (`sha256: 8cede24d1403`, ref `57990215`) currently in flight on the Kaggle scorer, the primary submission portfolio is upgraded to **ARGON/FABLE v5**:
- **Lean-Fit Primary (`Final A`):** **`S16`** (`sha256: a96b7c337775`, 31B QAT, $5.0\text{m}/20\text{ calls}$, $11.25\text{h} \le 11.5\text{h}$, $T=0.2, \text{top\_p}=1.0$, thinking budget 4096, aligned 20-call schedule, workspace-first `PYTHONPATH` smoke/import check, `last_smoke.txt` trace persistence).
- **Proven 8-Min Primary:** **`S18`** (`sha256: 49194c2134c2`, 31B QAT, $8.0\text{m}/28\text{ calls}$, $17.25\text{h}$, $T=0.2, \text{top\_p}=1.0$).

Two competing options exist for `Final B`:
1. **Option 1: `S17` (Lean-Fit 11.25h Decorrelated 31B Arm) / `S19` (Proven 8-Min Decorrelated 31B Arm)** — Same 31B model and ARGON/FABLE v5 tool suite, running at $T=1.0, \text{top\_k}=64, \text{top\_p}=1.0$.
2. **Option 2: `E15` (Small-Model Track E4B + `swe_lora` Adapter) / `E14` (Small-Model Track E4B Lean-Fit)** — 4B parameter model targeting the $10k–$15k Small-Model Bonus track, with `E15` embedding the rank-16 QAT-aligned `swe_lora` adapter (`sha256: b0cb4fd9308f`).

---

## 2. Evaluation & Covariance Analysis

### Mathematical Expectation
Let $X_A$ be the score of Final A on the 58 private tasks, and $X_B$ be the score of Final B. The competition metric is $\max(X_A, X_B)$.
$$\mathbb{E}[\max(X_A, X_B)] = \mathbb{E}[X_A] + \mathbb{E}[\max(0, X_B - X_A)]$$

1. **Option 1 (`S17` / `S19`):**
   - High individual performance ($18.2 / 21$ tasks on panel).
   - High entropy ($T=1.0, \text{top\_k}=64$) explores orthogonal reasoning paths, yielding an inter-candidate correlation $\rho \approx 0.81$.
   - Union performance: $20.2 / 21$ tasks (96.2%).
   - Directly targets the main prize pool and Top-10 qualification.

2. **Option 2 (`E15` / `E14`):**
   - Competes for the Small-Model Bonus prize (where the public leader is `0.06`–`0.10`).
   - Submitting `E15` provides a high-EV shot at the Small-Model Bonus once `S15`/`S16` locks in the Main-Track Top-10 score.

---

## 3. Decision

1. **Primary Selection (Final A):** **`S16`** (`sha256: a96b7c337775`, Lean-Fit 11.25h) / **`S18`** (`sha256: 49194c2134c2`, Proven 8-min).
2. **Secondary Selection (Final B):** **`S17`** (`sha256: ff8e7dc29bed`, Lean-Fit 11.25h Decorrelated $T=1.0, \text{top\_k}=64$) / **`S19`** (`sha256: 563a0fd215ed`, Proven 8-min Decorrelated).
3. **Small-Model Bonus Contingency:** **`E15`** (`sha256: b0cb4fd9308f`, Lean-Fit 11.25h with wired `swe_lora` adapter) and **`E14`** (`sha256: 8d402cad738d`, Lean-Fit 11.25h base E4B).


---

## v13 Top-10 Cohort Status Update (`2026-11-07` — `100.0%` Complete)

- **Localization & Footer Integrity (`100.0%`):** `localize.py` achieves **`25/25 (100.0%)` File@1** and **`25/25 (100.0%)` SymFile@1** across all 25 scorer-like snapshots, **`21/21 (100.0%)` File@1** across the 21-task solvable panel (both raw issue descriptions and empirical Turn-1 agent queries), and **`0/25 (0.0%)` footer truncation** (`100.0%` preservation of `FILES:` and `RELATED TESTS:` under `MAX_OUT_CHARS = 3800`).
- **All Cohorts Complete (`100.0%`):** Diagnostic cohorts `C1`–`C10` (`10/10 = 100.0%`), problem-class cohorts `Cohort 1`–`Cohort 4` (`4/4 = 100.0%`), and finalist bundle cohorts `S11`–`S35` & `E11`–`E22` (`37/37 = 100.0%` verified via `harness.finals_check` with `0` audit warnings).
- **Frozen v13 Top-10 Cohort:** `S33` (`sha256: 979a2326c06c`, 31B Primary Lean-Fit `11.25h`), `S34` (`sha256: 912791212048`, 31B Decorrelated Final-B $T=1.0, \text{top\_k}=64$ Lean-Fit `11.25h`), `S35` (`sha256: 180ee3fdc050`, 31B Proven 8-Min `17.25h`), `E21` (`sha256: 972a44addca5`, E4B Primary Lean-Fit `11.25h`), and `E22` (`sha256: ad126197bddb`, E4B + `swe_lora` Lean-Fit `11.25h`).
- **Test Suite (`100.0%`):** `458/458` (`100.0%`) pytest unit and integration tests passing.
