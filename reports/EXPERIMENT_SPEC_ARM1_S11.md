# Experiment Specification: Arm 1 (Candidate S11)

**Date:** 2026-11-04  
**Arm:** Arm 1 (Early Edit Checkpoint + 6-Tier Matcher + Stem Anchoring + Dual Source Block)  
**Candidate Tag:** `S11`  
**Bundle SHA-256:** `648bc1977a59361b5b5cc80beedb9a9470b182b043a8eb7f603c6a55da60b1a0`  
**Model:** `gemma-4-31b-it-qat-w4a16-ct`  
**Sampler:** Temperature `0.2`, Top-P `1.0`, Max Output Tokens `8192`, Thinking Budget `4096`, Thoughts Enabled  
**Worst-Case Runtime:** 17.25 h theoretical / 7.98 h projected (mean 201.9 s/task)  

---

## 1. Hypothesis & Target Cohorts

The S1 baseline resolved 16/21 tasks on the solvable panel. Diagnostic forensic analysis (`reports/FABLE_ARGON_DIAGNOSTIC_REPORT.md`) identified that failed tasks suffered from:
1. **First-edit procrastination (159.4s vs 106.2s median):** `rich_3521` and `rich_3506` made 0 edits before session timeout.
2. **Module-stem miss in BM25:** `rich_3676` missed `rich/traceback.py` because `traceback` had no `.py` extension.
3. **Helper symbol isolation:** `rich_3521` inlined only the 20-line wrapper `Segment.split_cells`, requiring an extra read turn for `_split_cells`.

**Predicted Effect:** S11 eliminates first-edit delay by inlining both `#1` and `#2` compact source blocks and anchoring module stems, recovering 2 to 4 solvable tasks (`rich_3521`, `rich_3676`, `fastapi_14873`).

---

## 2. Verification Protocol

- **Dev Panel Evaluation:** 3 independent evaluation runs on `configs/panel_split.json:solvable_dev` (16 tasks).
- **Promotion Gate Criteria (`harness/fable_audit.py`):**
  - Minimum dev panel resolved mean: $\ge 13.0 / 16$ (Baseline S1: 12.0/16).
  - Delta: $\ge +1.0$ task.
  - 95% Confidence Interval: excludes zero delta.
  - Wall-clock runtime: projected $\le 11.0$ hours for 120 tasks.
- **Holdout Confirmation:** 1 run on `configs/panel_split.json:solvable_holdout` (5 tasks); must match or exceed baseline (4/5).

---

## 3. Rollback & Failsafe Plan

If S11 fails to achieve $\Delta \ge +1.0$ task on dev panel, the candidate remains frozen in `candidates/S11` for forensic analysis, while S1 remains the active champion for the main submission slot.
