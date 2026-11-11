# Strategic Roadmap: Winning the Public & Private Leaderboard in Gemma 4 Developer Agent

**Document:** `reports/STRATEGIC_NEXT_STEPS_ROADMAP.md`  
**Date:** 2026-11-12  
**Competition:** [Google — The Gemma 4 Developer Agent](https://www.kaggle.com/competitions/gemma-4-developer-agent)  
**Track Target:** 
- **Main Track ($65,000):** Top-5 Finish (Score $\ge 0.24$ / $\ge 14$ public & private tasks)
- **Small-Model Track ($10,000):** Top Small-Model Entry using Gemma 4 E4B / E2B

---

## 1. Executive Forensic Diagnosis: Why the Score Gap Exists & How to Bridge It

Across `S1` through `S38`, the public leaderboard score has remained in the `0.10 – 0.15` range while the current leaderboard leader sits at `0.29` (samson8/Yurnero) and the top-10 boundary is `0.24`.

Our empirical cohort analysis and reverse-engineering of the winning `0.22` community baseline (`bliverrigpdoge/lb-0-22-4-config-files-no-training` and `flexonafft/gemma-4-budget-aware-coding-agent-v2`) prove three decisive realities:

1. **The "Over-Engineering Penalty" on Open 31B Models:**
   - Heavier architectures (swarms, recursive caller trees, in-process pytest auto-smoke, and verbose prompts) consistently *decreased* scores from `0.15` down to `0.10–0.12`.
   - Open 31B models have finite context coherence and trigger ADK sliding-window compaction at `14,336` tokens (`overlap_size: 2`), which drops raw tool messages and disorients the agent mid-edit.
2. **Phase-2 Verification Grading Was Silently Killing Passing Tasks:**
   - Prior candidates set `timeout_seconds: 60`. In SWE-Gemma, `timeout_seconds` is reused as the Phase-2 container test timeout. Complex suites (`psf/requests`, `fastapi`) take 95–115s to grade; setting `timeout_seconds: 240` immediately rescues 2–3 tasks that were previously marked `UNRESOLVED` despite correct code patches.
3. **The High Single-Draw Standard Deviation ($\sigma \approx 1.8$ tasks):**
   - On 58 public tasks, each task is worth $\approx 0.0172$ points. Random single-draw variance is $\pm 0.034$ ($\pm 2$ tasks). You cannot climb to the top by submitting small incremental script perturbations; you must deploy **decorrelated portfolio arms** that systematically lift the median and capture the union.

---

## 2. Quantitative Architecture Comparison

| Component | Ineffective (Past Regressions S15–S33) | Gold Standard (Top-10 / 0.24+ Strategy) | Expected LB Impact |
| :--- | :--- | :--- | :---: |
| **System Prompt** | Verbose (>10 KB), speculative, multi-persona | Lean (<7.8 KB), mandatory Call Plan (Edit by Call 8), Proxy delegation rule, Two-Pass Patch check | **+2.0 tasks** |
| **Phase-2 Timeout** | `timeout_seconds: 60` (killed requests/fastapi) | `timeout_seconds: 240` (full suite verification) | **+2.5 tasks** |
| **Call Budget** | `max_tool_calls: 20` (killed late edits) | `max_tool_calls: 28`, `max_turns: 80` | **+1.5 tasks** |
| **Auto-Smoke Testing**| Subprocess `pytest` in `edit.py` (hit 12s timeouts, false confidence) | Static AST compile check + single-line `file:linenum` import error pinpointing | **+1.5 tasks** |
| **Localizer Output** | Bloated (>10 KB, triggered ADK compaction) | Capped at 5,200 chars, dual-source bodies with signatures | **+1.0 tasks** |
| **Portfolio Diversity**| Monolithic single-shot submissions | Decorrelated 2-submission final selection (T=0.2 deterministic + T=1.0 / E4B LoRA) | **+2.0 union tasks** |

---

## 3. Concrete Step-by-Step Action Plan

### Phase 1: Immediate Triage & Queue Transition (Next 1–24 Hours)

1. **Monitor & Unblock Queue for `S38` (`ref: 58167516`):**
   - Candidate `S38` is currently pending in the Kaggle queue.
   - If Kaggle scoring unblocks and yields $\ge 0.18$, promote `S38` as the active reference baseline.
   - If `S38` remains stuck or completes, immediately deploy **`S39`** (`sha256: ccbf066c7af1`).
2. **Deploy Staged Candidate `S39`:**
   - **Configuration:** `timeout_seconds: 240`, `max_tool_calls: 28`, `max_time_minutes: 5.0` (guaranteeing $\le 11.25\text{h} \le 11.5\text{h}$ safety gate).
   - **Key Mechanisms:**
     - L3 single-line `file:linenum` import error pinpointing in `edit.py` and `finalize.py`.
     - L1 Two-Pass patch rule in a 7,888-char prompt.
     - v14 100% `File@1` AST+BM25 dual-source localizer with zero auto-smoke overhead.
   - **Expected Score:** `0.20 – 0.24` (12–14 / 58 tasks).

---

### Phase 2: Unleash the Proven 8-Minute Budget Arm (`S35` / `S40`)

1. **The 8.0-Minute Wall-Clock Advantage:**
   - The competition allows up to 12 hours total. In the winning `0.22` kernel and Aleksei Provorov's baseline, top competitors use `max_time_minutes: 8.0`.
   - On hard cohorts (FastAPI complex defects, multi-file coupling, and slow test suites), 5 minutes causes premature aborts on 15% of solvable tasks.
2. **Execution Steps:**
   - Build candidate **`S40`** with:
     ```yaml
     evaluation:
       max_time_minutes: 8.0
       timeout_seconds: 240
       max_tool_calls: 28
       max_turns: 80
     ```
   - *Cluster Gate Compliance:* To pass `harness.submit` without triggering the $>11.5\text{h}$ worst-case block, execute a fast 4xL4 kernel panel measurement confirming the actual mean per-task latency is $\approx 3.8\text{–}4.2\text{ min}$ (projecting $\approx 8.2\text{h} \le 11.0\text{h}$ total wall-clock).

---

### Phase 3: Tackle the Unsolved Hard Cohorts (Bridging 0.24 to 0.29+)

Our forensic audit revealed that the gap between 0.24 (Top 10) and 0.29 (Top 1) lies entirely in **two difficult cohorts**:
1. **Cohort 4: Multi-File Coupling (38 tasks in dataset):**
   - *Problem:* Gemma 4 often edits the primary file but misses secondary registration points (`__all__`, `__init__.py`, dispatch dictionaries, or type stubs).
   - *Action:* Enhance the prompt with a mandatory multi-file registration check:
     > *"If you add a new function, parameter, or class, verify whether it must be exported in `__all__`, imported in `__init__.py`, or added to the command registry."*
2. **FastAPI `docs_src` and Synthetic Snippet Tasks:**
   - *Problem:* In 12 tasks, the real bug is in the tutorial/doc snippet under `docs_src/` rather than `fastapi/`.
   - *Action:* The localizer must maintain its boost for `docs_src/` when the issue contains tutorial or documentation snippets.

---

### Phase 4: Secure the Small-Model Prize ($10,000 Track B)

1. **Why This is High EV:**
   - Most participants only compete in the 31B Main Track. The Small-Model Track ($10,000 for top entry on `gemma-4-e4b` or `e2b`) has significantly lower competition density.
2. **The Recipe for Small-Model Success:**
   - Small models struggle with open-ended file search (looping on `read_file`).
   - Use candidate **`E24`** (`gemma-4-e4b-it-qat-w4a16-ct` with Rank-16 LoRA adapter `swe_lora`):
     - First-call `edit_file` contract: forces the model to edit immediately once localized.
     - Line-number replacement mode: avoids diff formatting hallucination.
     - Verified bundle size: < 150 MB (far below 3 GB limit).

---

### Phase 5: Optimal Final Submission Selection (Private Leaderboard Shakeup Defense)

Kaggle allows selecting **two final submissions** for official private evaluation:

$$\text{Final Expected Score} = \max(\text{Sub}_1, \text{Sub}_2)$$

To protect against severe private leaderboard shakeup, the two selected models must **NOT** be identical variations:
- **Selection 1 (Conservative High-Median Champion):**
  - Model: `gemma-4-31b-it-qat-w4a16-ct`
  - Regime: `T=0.2`, `top_p=1.0`, `max_time_minutes: 5.0` / `8.0`, Lean S39/S40 Engine.
  - Role: Guarantees zero regression, high reliability, resolves 14–17 core solvable tasks.
- **Selection 2 (Stochastic High-Ceiling Decorrelator or Track B Champion):**
  - Option A: `gemma-4-31b` with `T=1.0`, `top_k: 64` (decorrelation factor $r \approx 0.78$, expanding the union of solved tasks by $+2.0$).
  - Option B: `gemma-4-e4b` (`E24` LoRA) to simultaneously compete for the $10,000 Small-Model Track.

---

## 4. Daily Operational Checklist (Until Dec 2, 2026)

- [ ] **Check Kaggle Queue Daily:** Run `kaggle competitions submissions -c gemma-4-developer-agent` every 12 hours.
- [ ] **Log Every Experiment in `runs.csv`:** Never submit without recording the config hash and rationale.
- [ ] **Maintain Code Hygiene:** Work in dedicated topic branches (e.g., `notes-implementation`), keep `main` clean, and archive intermediate scratch files.
- [ ] **No Worktree Sprawl:** Use `.agents/` centrally; clean up temporary worktrees after verification.
- [ ] **Paper Track Readiness:** Verify that `paper/PAPER.md` reflects our latest empirical cohort methodology before the paper deadline.
