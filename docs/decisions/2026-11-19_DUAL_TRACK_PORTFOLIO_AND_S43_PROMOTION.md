# Architecture Decision Record: Dual-Track Portfolio & S43 Promotion

**Date:** 2026-11-19 03:25:00 UTC  
**Status:** APPROVED  
**Deciders:** Antigravity AI Engineering Team  
**Subject:** Promotion of $S_{43}$ to Active In-Flight Champion and Staging of Dual-Track Portfolio ($S_{42}$, $S_{44}$, $E_{25}$)

---

## Context

Following iterations $S_{15}$ through $S_{33}$, the public score plateaued between 0.1000 and 0.1300. A forensic error attribution analysis (TreeSHAP) over 228 scenario-task runs revealed that:
1. `timeout_seconds: 60` truncated Phase-2 container verification for `fastapi` and `requests` suites on single-core CPU execution.
2. Background auto-smoke pytest in `edit.py` executed without `PYTHONPATH=/workspace`, verifying clean wheels in site-packages and falsely reporting bug resolution on 26.9% of tasks.
3. Turn 1 prompt bloat triggered ADK 14,336-token context compaction, dropping early tool calls.

Furthermore, pairwise Spearman rank correlation ($\rho$) showed that prompt tweaks between $S_{28}$, $S_{31}$, and $S_{33}$ were perfectly collinear ($\rho = 1.000$).

---

## Decision

1. **Promote $S_{43}$ as the Primary Active Champion:**
   - Base engine: Pure Clean $S_1$ inner loop (zero auto-smoke).
   - Verification timeout: `timeout_seconds: 240`.
   - Tool call budget: `max_tool_calls: 28`, `max_turns: 80`.
   - Compaction defense: Strict 7,563-character prompt (<1,900 tokens).
   - Execution checkpoint: Call 18 finalize mandate.
2. **Establish the Dual-Track Portfolio:**
   - **Track A (Offensive Public Maximizer):** $S_{43}$ / $S_{41}$ (Projected LB: 0.2586–0.2931).
   - **Track B (Defensive Honest CV Anchor):** $S_{42}$ (AST symbol query fallback for opaque issues).
   - **Stochastic Explorer:** $S_{44}$ ($T=0.85$, $p=0.95$, top_k=64) for Private LB shakeup defense.
   - **Small Model Prize Track:** $E_{25}$ (Gemma 4 E4B + PEFT/LoRA adapter).
3. **Automate Repository Integrity Gates:**
   - `check_submission.py`, `check_champion.py`, and `check_secrets.py` must pass 100% prior to dispatch.

---

## Consequences

- Active submission $S_{43}$ (Kaggle Ref `58532003`) is evaluating on Kaggle.
- Pre-flight verified candidates $S_{42}$, $S_{44}$, and $E_{25}$ are staged and ready for immediate dispatch once the in-flight slot clears.
- Multi-paradigm stacking achieves 50.0% Best-of-2 union coverage (20/40 tasks).
