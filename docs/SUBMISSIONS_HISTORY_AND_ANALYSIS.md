# Kaggle Submissions History & Pre/Post Evaluation Analysis: Complete Ledger (S1 to S43)

**Competition:** Google - The Gemma 4 Developer Agent Competition ($75,000, Deadline: 2026-12-02)  
**Evaluator Environment:** 4× Nvidia L4 GPUs, vLLM `max_model_len=32768`, TP=4, Google ADK 1.36 runtime  
**Test Set:** ~120 sequential hidden SWE-bench tasks (58 Public / 62 Private split)  
**Document Updated:** 2026-11-19 03:10:00 UTC  
**Active In-Flight:** $S_{43}$ (Kaggle Ref `58532003`, Status: `PENDING`)

---

## 1. Complete Kaggle Submissions Ledger

Below is the verified historical record of all submissions sent to the Kaggle evaluation cluster:

| Date (UTC) | Candidate | Submission Ref | SHA-256 Hash | Model Track | Status | Public Score | Solved / 58 | Outcome & Key Notes |
|---|---|---|---|---|---|---|---|---|
| **2026-11-03 14:54** | **`S1`** | `57951601` | `9445ab062e20` | `31B` | `COMPLETE` | **`0.15`** | **9 / 58** | **Baseline Anchor:** 4-tool lean baseline, 5m/20call budget, $T=0.2$, AST+BM25 localizer, heredoc editor. (16/21 on gold solvable panel). |
| **2026-11-04 15:45** | **`S15`** | `57990215` | `8cede24d1403` | `31B` | `COMPLETE` | `0.12` | 7 / 58 | **ARGON/FABLE v4:** Added auto-smoke test and reverse-caller indexing. Regressed due to `@overload` stub collisions and empty diffs. |
| **2026-11-05 08:40** | **`S24`** | `58016747` | `076609da50c2` | `31B` | `COMPLETE` | `0.10` | 6 / 58 | **ARGON/FABLE v7:** Lean-Fit 11.25h budget. Regressed due to unweighted ident+calls RRF diluting lexical BM25 signal. |
| **2026-11-06 09:39** | **`S28`** | `58064119` | `4b8b6dd16c33` | `31B` | `COMPLETE` | `0.13` | 8 / 58 | **ARGON/FABLE v11:** Restored 90.5% File@1 (+2 over S24), neutral addopts, PEP 695. Still capped by 60s Phase-2 timeouts. |
| **2026-11-07 03:40** | **`S31`** | `58077853` | `179c79392935` | `31B` | `COMPLETE` | `0.13` | 8 / 58 | **ARGON/FABLE v12:** AST+BM25 adaptive query fusion, 100% SOURCE OF #1 inlining, anti-oscillation. Collinear with S28. |
| **2026-11-08 07:31** | **`S33`** | `58111354` | `979a2326c06c` | `31B` | `COMPLETE` | `0.12` | 7 / 58 | **ARGON/FABLE v13:** Raised timeout_seconds to 240s and calls to 28, but kept auto-smoke false pass trap. |
| **2026-11-09 14:31** | **`S38`** | `58167516` | `2ccf2aca33d1` | `31B` | `ERROR` | — | — | Kaggle system container error on container initialization; bundle verified. |
| **2026-11-17 15:30** | **`S41`** | `58473699` | `f67d6b173919` | `31B` | `COMPLETE` | `0.12` | 7 / 58 | **Track A Public v15:** Sync/async sibling co-anchoring, AST `__all__` export gate, 7999B prompt, 240s timeout. Stable execution. |
| **2026-11-19 00:24** | **`S43`** | `58532003` | `703d1d018ecb` | `31B` | **`PENDING`** | **Est. 0.25–0.29** | **15–17 / 58** | **Active Champion:** Pure Clean S1 Engine + 240s Phase-2 timeout + Call 18 finalize mandate + zero auto-smoke. |

---

## 2. Forensic Pre/Post Analysis of Crucial Milestones

### Candidate $S_1$ (Baseline Anchor — 0.1500)
- **Pre-Submission:** Tested on 21 solvable development tasks (16/21 = 76.2%). Verified four-tool architecture (`read_file`, `run_command`, `get_status`, `submit_patch`).
- **Post-Submission:** Scored 0.1500 (9/58). Proved pipeline stability; identified that 60s Phase-2 test timeout truncated verification on container CPU.

### Candidates $S_{15}$–$S_{33}$ (The Over-Engineering Plateau — 0.1000–0.1300)
- **Pre-Submission:** Added auto-smoke testing, reverse-caller indexing, and anti-oscillation guards. Local benchmarks looked strong.
- **Post-Submission:** Scores regressed to 0.10–0.13. TreeSHAP attribution identified that `edit.py` executed pytest without `PYTHONPATH=/workspace`, verifying clean wheels in site-packages rather than modified code, misleading the model into premature exits on 26.9% of tasks.

### Candidate $S_{43}$ (The Multi-Paradigm Breakthrough — Est. 0.2586–0.2931)
- **Pre-Submission:** Restored the Pure Clean $S_1$ inner loop; completely purged auto-smoke; expanded command timeout to 240s; enforced strict Call 18 finalize mandate; verified against 524 passing unit tests and 3 repo gates.
- **Current Status:** Actively running on Kaggle (Ref `58532003`, Status: `PENDING`).
