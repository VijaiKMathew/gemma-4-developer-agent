# Submission Ledger & Operational Submissions History

**Competition:** `gemma-4-developer-agent` (Featured, $75,000, deadline 2026-12-02)  
**Last Updated:** 2026-11-19 02:50:00 UTC  
**Policy Invariant:** Strictly one in-flight submission at a time (`harness.submit.pending()` enforced).

---

## 1. Active In-Flight Submission

| Property | Value | Notes |
|---|---|---|
| **Experiment ID** | **$S_{43}$** | Top-10 Breakthrough Pure Clean S1 Engine |
| **Kaggle Ref** | `58532003` | Dispatched 2026-11-19 00:24:34 UTC |
| **Config Hash (sha256)** | `703d1d018ecbdc6438b75b1df5c6247c581b77545d92107b30209efdf23216e8` | Byte-reproducible zip (28,710 B) |
| **Status** | `SubmissionStatus.PENDING` | Actively evaluating across 120 sequential tasks |
| **Base Model** | `gemma-4-31b-it-qat-w4a16-ct` | 31B 4-bit Quantized Aware Trained |
| **Parameters** | `max_time: 5.0m`, `timeout: 240s`, `calls: 28`, `turns: 80` | Worst-case: 11.25 hours (fits 12h envelope) |
| **Architectural Features** | Pure S1 Engine + 240s Phase-2 timeout + Call 18 finalize mandate + zero auto-smoke | Solves 60s CPU timeout & wheel testing traps |

---

## 2. Complete Historical Submissions Table

| Date (UTC) | Tag | Config sha256 (prefix) | Kaggle Ref | Public Score | Status | Description & Key Architectural Features |
|---|---|---|---|---|---|---|
| 2026-11-03 14:54 | **$S_1$** | `9445ab062e20` | `57951601` | **0.15** | COMPLETE | **Baseline Anchor:** 4-tool lean baseline, 5min/20call budget, AST+BM25 localizer, heredoc editor, finalize |
| 2026-11-04 15:45 | **$S_{15}$** | `8cede24d1403` | `57993041` | 0.12 | COMPLETE | ARGON/FABLE v4: auto-smoke test introduced, reverse-caller indexing, AST undefined-name check |
| 2026-11-05 08:40 | **$S_{24}$** | `076609da50c2` | `58031120` | 0.10 | COMPLETE | ARGON/FABLE v7: L1 fault slicing, L2 anti-oscillation, L3 failure frame, L4 smoke recovery |
| 2026-11-06 09:39 | **$S_{28}$** | `4b8b6dd16c33` | `58064119` | 0.13 | COMPLETE | ARGON/FABLE v11: 90.5% File@1, 100% SOURCE OF #1 inlining, neutral addopts, PEP 695 |
| 2026-11-07 03:40 | **$S_{31}$** | `179c79392935` | `58077853` | 0.13 | COMPLETE | ARGON/FABLE v12: AST+BM25 adaptive query fusion, 100% SOURCE OF #1 inlining, anti-oscillation |
| 2026-11-08 07:31 | **$S_{33}$** | `979a2326c06c` | `58111354` | 0.12 | COMPLETE | ARGON/FABLE v13: timeout_seconds=240, max_tool_calls=28, zero footer truncation, 100% File@1 |
| 2026-11-09 14:31 | **$S_{38}$** | `2ccf2aca33d1` | `58167516` | — | ERROR | Kaggle system container error on launch; bundle valid |
| 2026-11-10 — | **$S_{39}$** | `ccbf066c7af1` | — | — | STAGED | L3 failed-import report in finalize.py/edit.py + L1 two-pass patch rule + v14 localizer |
| 2026-11-17 15:30 | **$S_{41}$** | `f67d6b173919` | `58473699` | 0.12 | COMPLETE | Track A Public v15: sync/async sibling co-anchoring, AST `__all__` export gate, 7999B prompt, 240s timeout |
| 2026-11-19 00:24 | **$S_{43}$** | `703d1d018ecb` | `58532003` | — | **PENDING** | **Active Champion:** Pure Clean S1 Engine + 240s Phase-2 timeout + Call 18 finalize mandate + zero auto-smoke |

---

## 3. Pre-Flight Verified Candidate Portfolio (Ready for Immediate Dispatch)

1. **Track B Defensive Anchor ($S_{42}$)**
   - Hash: `154738129d6c`
   - Purpose: Shakeup-resistant private anchor with orthogonal AST fallback and single-file surgical blast radius.
   - Ready in `candidates/S42/bundle`.

2. **Stochastic Private Explorer ($S_{44}$)**
   - Hash: `6696059e3883`
   - Purpose: High-entropy exploration at $T=0.85$, $\text{top\_p}=0.95$ to discover non-obvious patch trajectories.
   - Ready in `candidates/S44/bundle`.

3. **Small-Model Track Champion ($E_{25}$)**
   - Hash: `f84137fcee4c`
   - Purpose: Eligible for $10,000 Small Model Track (Gemma-4-E4B + PEFT/LoRA adapter).
   - Ready in `candidates/E25/bundle`.
