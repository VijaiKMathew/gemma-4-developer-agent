# Performance Metrics & Timing Budget Audit

**Competition:** `gemma-4-developer-agent` (Featured, $75,000, deadline 2026-12-02)  
**Last Updated:** 2026-11-19 02:50:00 UTC  

---

## 1. Wall-Clock Budget & The 12-Hour Container Constraint

The Kaggle scoring harness runs 120 tasks sequentially in an isolated Docker container with an absolute 12-hour timeout.

$$\text{Worst-case Hours} = \frac{120 \times (\text{max\_time\_minutes} + 0.5\text{ setup}) + 15\text{ overhead}}{60}$$

### Budget Table & Enforced Limits

| Regime | Candidate | `max_time_minutes` | `timeout_seconds` | `max_tool_calls` | `max_turns` | Worst-case Hours | Kaggle Gate Status |
|---|---|---|---|---|---|---|---|
| **Lean Proven** | **$S_1$, $S_{43}$** | **5.0 min** | **240 s** | **28** | **80** | **11.25 h** | **PASS (&le; 11.5 h)** |
| **8-Minute Escalation** | $S_{41\text{-}8\text{m}}$ | 8.0 min | 240 s | 28 | 80 | 17.25 h | **GATED** (Requires measured 4xL4 panel $\le 11.0$h) |
| **Old Fragile** | $S_{15}$–$S_{31}$ | 5.0 min | 60 s | 20 | 60 | 11.25 h | Fails on heavy test suites |

---

## 2. Localization Benchmarks

Evaluated across the 25 canonical snapshots and 21 solvable development tasks:

| Metric | Target | Measured in S43 / S41 | Status |
|---|---|---|---|
| **25 Snapshots File@1 Accuracy** | $\ge 95\%$ | **25 / 25 (100.0%)** | Optimal |
| **21 Solvable Tasks File@1 Accuracy** | $\ge 95\%$ | **21 / 21 (100.0%)** | Optimal |
| **21 Solvable Trace File@1 Accuracy** | $\ge 95\%$ | **21 / 21 (100.0%)** | Optimal |
| **Footer Truncation Rate** | 0.0% | **0 / 25 (0.0%)** | Zero loss |
| **Mean Localization Latency** | $< 15$s | **4.2 s** | Instant AST+BM25 response |

---

## 3. Token Budgets & Context Compaction Safety

ADK 1.36 triggers automatic context compaction when total tokens reach **14,336 tokens**. Context compaction silently truncates tool call parameters and execution history, causing agent degradation.

| Turn | Incurred Tokens | Cumulative Tokens | Compaction Margin | Safety Status |
|---|---|---|---|---|
| **Turn 1 (Prompt)** | ~1,890 tokens (7,563 chars) | 1,890 tokens | 12,446 tokens | SAFE |
| **Turn 2 (`localize.py`)** | ~2,200 tokens | 4,090 tokens | 10,246 tokens | SAFE |
| **Turn 3 (`read_file`)** | ~2,500 tokens (150 lines) | 6,590 tokens | 7,746 tokens | SAFE |
| **Turn 4 (`edit.py`)** | ~1,200 tokens | 7,790 tokens | 6,546 tokens | SAFE |
| **Turn 5 (`run_command`)**| ~1,500 tokens (test output)| 9,290 tokens | 5,046 tokens | SAFE |
| **Turn 6 (`finalize.py`)**| ~800 tokens | 10,090 tokens | 4,246 tokens | SAFE |
| **Turn 7 (`submit_patch`)**| ~400 tokens | 10,490 tokens | 3,846 tokens | **COMPLETED WITHOUT COMPACTION** |
