# Candidate Tracking & State Ledger: v7 Bundles (S24, S25, S26, S27, E18, E19)

**Last Updated:** 2026-11-06 07:56:00+05:30  
**Current Active Champion:** `S1` (Public Score `0.15`, 16/21 on gold-solvable panel)  
**Previous Submissions:** `S24` (Ref `58016747`, Public Score `0.10`), `S15` (Ref `57990215`, Public Score `0.12`), `S1` (Ref `57951601`, Public Score `0.15`)  
**Track Focus:** Google - The Gemma 4 Developer Agent Competition (Featured, $75k, Final Deadline 2026-12-02)

---

## 1. Executive Summary & Live State Registry

This document serves as the live-updating registry for the **v7 candidate cohort** (`S24`, `S25`, `S26`, `S27`, `E18`, `E19`). It tracks candidate lifecycle states (**STAGED**, **ACTIVE CHAMPION**, **SUBMITTED**, **PROMOTED**, **DECORRELATED FINAL**, **ARCHIVED**, or **REVERTED**) across both the Main 31B Track and the $10,000 Small-Model Bonus Track (E4B).

### v7 Architectural Upgrade Highlights (ARGON & FABLE v7)
All v7 candidates incorporate the **Public + Private Gold Hardening Framework**:
1. **Loop L1 (Fault-Window Slicing & Typing Stub Filter):** Extracts exact 15-to-40 line defect windows in `SOURCE OF #1` and filters out `@overload` / `.pyi` type stubs that mislead smaller models in typed private repos.
2. **Loop L2 (Editor Anti-Oscillation & Single-Line Fuzzy Match):** In-memory AST check for undefined names, `edit_hashes.txt` ring buffer to break cyclic back-and-forth edits, and high-precision single-line fuzzy matching ($\ge 24\text{ chars}, \ge 0.94\text{ similarity}$).
3. **Loop L3 (Failure Frame Traceback Slicing):** Injects precise failure frame file and line references into agent state if auto-smoke or unit tests fail.
4. **Loop L4 (Active Pre-Submit Smoke & Empty Patch Recovery):** `finalize.py` runs a sandboxed syntax and import check, with automated best-effort fallback to `SOURCE OF #1` if the working tree remains unedited at $T-90\text{s}$.

---

## 2. Live Candidate Matrix & Status Table

| Candidate | Base Model | Temperature & Sampling | Budget Regime (Time / Calls / Turns / Timeout) | Worst-Case Hours | Role in Portfolio | Current Lifecycle State | SHA-256 (Bundle Zip) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`S24`** | `gemma-4-31b-it-qat-w4a16-ct` | $T=0.2, p=1.0$ | 5.0 min / 20 calls / 60 turns / 60 s | **11.25 h** (fits 12h) | Primary 31B Candidate (Lean-Fit) | **EVALUATED (Score 0.10)** | `076609da50c2` |
| **`S25`** | `gemma-4-31b-it-qat-w4a16-ct` | $T=1.0, \text{top\_k}=64$ | 5.0 min / 20 calls / 60 turns / 60 s | **11.25 h** (fits 12h) | Decorrelated Final-B Candidate | **READY / STAGED (Final B Pick)** | `b0d08e14bf67` |
| **`S26`** | `gemma-4-31b-it-qat-w4a16-ct` | $T=0.2, p=1.0$ | 8.0 min / 28 calls / 80 turns / 240 s | 17.25 h (needs panel) | Proven 8-min Reference Candidate | **STAGED (Pending Panel Gate)** | `9ffab45f9248` |
| **`S27`** | `gemma-4-31b-it-qat-w4a16-ct` | $T=1.0, \text{top\_k}=64$ | 8.0 min / 28 calls / 80 turns / 240 s | 17.25 h (needs panel) | Proven 8-min Decorrelated Final-B | **STAGED (Pending Panel Gate)** | `a69b665de172` |
| **`E18`** | `gemma-4-e4b-it-qat-w4a16-ct` | $T=0.2, p=1.0$ | 5.0 min / 20 calls / 60 turns / 60 s | **11.25 h** (fits 12h) | Small-Model Track Primary | **READY / STAGED (Small Primary)** | `82e1ed659be9` |
| **`E19`** | `gemma-4-e4b-it-qat-w4a16-ct` | $T=0.2, p=1.0$ (+ LoRA) | 5.0 min / 20 calls / 60 turns / 60 s | **11.25 h** (fits 12h) | Small-Model LoRA Enhanced Candidate | **READY / STAGED (Small LoRA Track)**| `99ac641e214a` |

---

## 3. Detailed Candidate Profiles

### 1. `candidates/S24` (Primary 31B Track Candidate)
- **Role:** Main track production candidate for the next submission cycle once `S15` completes.
- **Budget Compliance:** $120 \text{ tasks} \times (5.0\text{ min} + 0.5\text{ min}) + 15\text{ min} = 11.25\text{ h} \le 11.5\text{ h}$. Guaranteed to complete without triggering global 12-hour Kaggle timeouts.
- **Key Enhancements:** Deterministic $T=0.2$ decoding, concise `<|channel>thought` budgeting (4096 tokens max), single-file localization prior, and Loop L1–L4 hardening.
- **Promotion Threshold:** Promoted to active champion if 4xL4 panel score exceeds `S15` by $\ge 1.0$ tasks over 3+ runs or if `S15` LB score confirms clean execution.

### 2. `candidates/S25` (Decorrelated Final-B 31B Candidate)
- **Role:** High-temperature exploration candidate designed to fulfill Kaggle's dual-submission strategy.
- **Mechanism:** Samples with $T=1.0, \text{top\_k}=64$, generating diverse repair hypotheses for tasks where standard greedy decoding gets trapped in syntax or semantic dead-ends.
- **Ensemble Value:** Maximizes the union of solved problems across the private evaluation set while maintaining the exact same strict 11.25-hour budget envelope.

### 3. `candidates/S26` (Proven 8-Minute Reference Candidate)
- **Role:** High-capacity reference arm running under the maximum allowable per-task budget (8 min / 28 calls / 80 turns / 240s command timeout).
- **Gate Requirement:** Worst-case sequential projection is 17.25 hours. Under repository rules (`AGENTS.md`), **cannot be submitted to Kaggle without a measured 4xL4 panel summary demonstrating an empirical average task duration $\le 5.25$ minutes (projected total $\le 11.0$ hours)**.

### 4. `candidates/S27` (Proven 8-Minute Decorrelated Final-B)
- **Role:** Exploration counterpart to `S26` under the 8-minute regime.
- **Gate Requirement:** Subject to identical 11.0-hour empirical panel verification before Kaggle dispatch.

### 5. `candidates/E18` (Small-Model Primary Track Candidate)
- **Role:** Targets the specialized $10,000 Small-Model Leaderboard using `gemma-4-e4b-it-qat-w4a16-ct`.
- **Optimization:** Strict prompt contract preventing E4B degenerate 20-turn `read_file` loops. First-call editing bias forces a concrete source diff by Turn 6.

### 6. `candidates/E19` (Small-Model LoRA Candidate)
- **Role:** E4B architecture wired with the fine-tuned PEFT LoRA adapter (`adapters/swe_lora/adapter_model.safetensors` and `adapter_config.json`).
- **Features:** Unit scaling ($r=16, \alpha=16$), targeting the 7 text decoder linear projections (`q_proj..down_proj`), trained on panel-disjoint clean SFT trajectories.

---

## 4. Lifecycle Event Log & Transition Protocol

Whenever a candidate transitions (e.g. evaluated, promoted, archived, or reverted), record the event below:

```
[LIFECYCLE TRANSITION LOG]
- 2026-11-04 15:45: S15 submitted to Kaggle (Ref: 57990215). Status: COMPLETE, Score: 0.12.
- 2026-11-05 08:40: S24 submitted to Kaggle (Ref: 58016747). Status: COMPLETE, Score: 0.10.
- 2026-11-05 11:47: S24, S25, S26, S27, E18, E19 frozen and audited under ARGON/FABLE v7.
- 2026-11-05 13:54: Created live candidates tracking registry (docs/CANDIDATES_V7_STATUS.md).
- 2026-11-06 07:56: S24 completed at 0.10. Retained S1 (0.15) as active champion. Advanced to v11 candidate suite (S28, S29, S30, E20).
```

### Update Triggers & Rules of Engagement:
1. **When `S15` completes scoring on Kaggle:**
   - If `S15` public score $> 0.15$: Update `CHAMPION.json` with final LB score.
   - Dispatch `S24` as the next scheduled primary submission.
2. **When an evaluation panel run completes:**
   - Record measured resolution rate ($\text{solved}/21$ or $\text{solved}/52$), mean runtime, and 95% confidence interval.
   - If a candidate beats the active champion with $p < 0.05$, execute promotion protocol (`harness/sync.py` / `CHAMPION.json`).
3. **If a candidate fails validation or times out:**
   - Mark lifecycle state as **REVERTED** or **ARCHIVED** with the exact failure traceback.
   - Tag root cause (e.g., vLLM parser deadlock, budget overrun, or AST syntax error).
