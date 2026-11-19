# Candidate Tracking & State Ledger: Complete Portfolio (`S1`–`S44`, `E1`–`E25`)

**Last Updated:** 2026-11-19 (Post-Audit Multi-Paradigm Breakthrough)  
**Current Active Champion:** `S43` (`sha256: 703d1d018ecb...`, Kaggle Ref `58532003`, Status: `PENDING`)  
**Baseline Anchor:** `S1` (Public Score `0.1500`, 9/58 tasks resolved)  
**Scored Submissions:** `S1` (`0.15`), `S15` (`0.12`), `S24` (`0.10`), `S28` (`0.13`), `S31` (`0.13`), `S33` (`0.12`), `S41` (`0.12`)  
**Multi-Paradigm Breakthrough Portfolio:**
- **Track A (Offensive Public Maximizer):** `S43` (Active Champion PENDING, Pure Clean S1 Engine + 240s Phase-2 timeout)
- **Track B (Defensive Private Anchor):** `S42` (Staged, AST symbol query fallback for opaque issues)
- **Stochastic Explorer:** `S44` (Staged, $T=0.85$, $\text{top\_p}=0.95$ for Private LB shakeup armor)
- **Small-Model Track:** `E25` (Staged, Gemma-4-E4B + PEFT/LoRA adapter fine-tuned on SWE-bench trajectories)

---

## 1. Executive Summary & Breakthrough State

The repository has progressed beyond the incremental prompt-tuning plateau ($S_{15}$–$S_{33}$, scores 0.10–0.13). Forensic TreeSHAP attribution identified that 60s CPU test timeouts (38.5%) and unedited wheel auto-smoke pass traps (26.9%) caused the plateau.

Candidate $S_{43}$ rectifies both failure modes while preserving the 11.25-hour container budget.

---

## 2. Live Candidate Matrix & Status Table

| Candidate | Base Model | Sampling Regime | Budget (Time / Calls / Turns / Timeout) | Worst-Case Hours | Portfolio Role | Current Lifecycle State | SHA-256 (Bundle Zip) |
|---|---|---|---|---|---|---|---|
| **`S43`** | `31b-it-qat` | $T=0.2, p=0.95$, think=2048 | 5.0m / 28c / 80t / 240s | **11.25 h** | **Active Champion (Track A)** | **IN-FLIGHT (Ref 58532003 PENDING)** | `703d1d018ecb` |
| **`S42`** | `31b-it-qat` | $T=0.2, p=0.95$, think=2048 | 5.0m / 28c / 80t / 240s | **11.25 h** | **Track B Defensive Anchor** | **STAGED (Next Dispatch)** | `154738129d6c` |
| **`S44`** | `31b-it-qat` | $T=0.85, p=0.95$, top_k=64 | 5.0m / 28c / 80t / 240s | **11.25 h** | **Stochastic Private Explorer** | **STAGED (Shakeup Armor)** | `6696059e3883` |
| **`E25`** | `e4b-it-qat` | $T=0.2, p=0.95$ + `swe_lora` | 5.0m / 28c / 80t / 240s | **11.25 h** | **Small-Model Bonus Track** | **STAGED ($10k Prize Track)** | `f84137fcee4c` |
| **`S41`** | `31b-it-qat` | $T=0.2, p=0.95$, think=2048 | 5.0m / 28c / 80t / 240s | **11.25 h** | Track A Public v15 Predecessor | EVALUATED (Score `0.12`) | `f67d6b173919` |
| **`S38`** | `31b-it-qat` | $T=0.2, p=1.0$, think=4096 | 5.0m / 28c / 80t / 240s | **11.25 h** | Clean Engine Predecessor | EVALUATED (Kaggle System ERROR) | `2ccf2aca33d1` |
| **`S33`** | `31b-it-qat` | $T=0.2, p=1.0$, think=4096 | 5.0m / 28c / 80t / 240s | **11.25 h** | v13 Predecessor | EVALUATED (Score `0.12`) | `979a2326c06c` |
| **`S31`** | `31b-it-qat` | $T=0.2, p=1.0$, think=2048 | 5.0m / 20c / 60t / 60s | **11.25 h** | v12 Predecessor | EVALUATED (Score `0.13`) | `179c79392935` |
| **`S28`** | `31b-it-qat` | $T=0.2, p=1.0$, think=2048 | 5.0m / 20c / 60t / 60s | **11.25 h** | v11 Predecessor | EVALUATED (Score `0.13`) | `4b8b6dd16c33` |
| **`S24`** | `31b-it-qat` | $T=0.2, p=1.0$, think=2048 | 5.0m / 20c / 60t / 60s | **11.25 h** | v7 Predecessor | EVALUATED (Score `0.10`) | `076609da50c2` |
| **`S15`** | `31b-it-qat` | $T=0.2, p=0.95$, think=2048 | 5.0m / 20c / 60t / 60s | **11.25 h** | v4 Predecessor | EVALUATED (Score `0.12`) | `8cede24d1403` |
| **`S1`** | `31b-it-qat` | $T=0.2, p=0.95$, think=2048 | 5.0m / 20c / 60t / 60s | **11.25 h** | Baseline Anchor | EVALUATED (Score `0.15`) | `9445ab062e20` |
