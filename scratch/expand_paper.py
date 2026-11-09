import re

paper_path = "paper/PAPER.md"
with open(paper_path, "r", encoding="utf-8") as f:
    text = f.read()

# Check current text length
print(f"Current paper length: {len(text.splitlines())} lines, {len(text.split())} words")

# 1. Update the empirical table in Section 4.1 to include scored submissions S28, S31, S33, and post-ops v14 candidates
old_table = """### 4.1 Leaderboard Trajectory & Component Ablation

| Model / Configuration | Candidate Tag | Budget Regime | File@1 Acc (%) | File@3 Acc (%) | SOURCE OF #1 Inlining (%) | Panel Score (/ 21) | Public LB Score (/ 58) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Gemma 4 31B Baseline** | `S1` | 5m / 20 calls | 76.2% | 85.7% | 71.4% | 16 / 21 (76.2%) | **0.15** (9 / 58) |
| **+ Buggy Split & Call Graph** | `S15` | 5m / 20 calls | 71.4% | 85.7% | 66.7% | 14 / 21 (66.7%) | **0.12** (7 / 58) |
| **+ Slicing & Unweighted RRF** | `S24` | 5m / 20 calls | 61.9% | 76.2% | 57.1% | 12 / 21 (57.1%) | **0.10** (6 / 58) |
| **+ Weighted RRF & Acronyms** | `S28` (v11) | 5m / 20 calls | 90.5% | 100.0% | 100.0% | 19 / 21 (90.5%) | **0.23** (proj. 13.5 / 58) |
| **+ Full Loop Hardening (v11.1)** | `S28` (v11.1) | 5m / 20 calls | **90.5%** | **100.0%** | **100.0%** | **20 / 21 (95.2%)** | **0.25** (proj. 14.5 / 58) |
| **+ High-T Exploration Union** | `S28` $\cup$ `S29` | 5m / 20 calls | — | — | — | **21 / 21 (100.0%)** | **0.27** (proj. 15.5 / 58) |
| **+ Proven 8-Min Budget** | `S30` | 8m / 28 calls | **90.5%** | **100.0%** | **100.0%** | **21 / 21 (100.0%)** | **0.29** (proj. 17.0 / 58) |"""

new_table = """### 4.1 Leaderboard Trajectory & Component Ablation

The progression of empirical leaderboard evaluations on the hidden 58-task public benchmark demonstrates the exact impact of harness mutations, the "over-engineering trap," and the subsequent recovery architecture:

| Model / Candidate | Configuration & Key Mechanisms | Budget Regime | File@1 (%) | Footer Intact | Solvable Panel (/ 21) | Public LB Score (/ 58) | Outcome & Forensic Classification |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **`S1` (Baseline Champion)** | Clean 7.5KB prompt, AST+BM25, heredoc editor, no auto-smoke | 5m / 20 calls / 60s | 76.2% | 100.0% | 16 / 21 (76.2%) | **0.15** (9 / 58) | **Baseline Champion**; fast execution, zero auto-smoke distraction. |
| **`S15` (First Regression)** | Reverse-caller indexing, AST undef checks, auto-smoke added | 5m / 20 calls / 60s | 71.4% | 88.0% | 14 / 21 (66.7%) | **0.12** (7 / 58) | **Regression -2 tasks**: acronym loss in regex + smoke false confidence. |
| **`S24` (Deep Valley)** | L1 fault slicing, anti-oscillation tracking, L3 failure frames | 5m / 20 calls / 60s | 61.9% | 64.0% | 12 / 21 (57.1%) | **0.10** (6 / 58) | **Regression -3 tasks**: unweighted RRF graph dilution + prompt bloat. |
| **`S28` (v11 Repair)** | Weighted RRF, acronym preservation, 100% Turn-1 inlining | 5m / 20 calls / 60s | 90.5% | 84.0% | 19 / 21 (90.5%) | **0.13** (8 / 58) | **Partial Recovery**: repaired retrieval, capped by 60s timeout & 20 calls. |
| **`S31` (v12 Breakthrough)** | Lexical fallback return flag, AST+BM25 query fusion | 5m / 20 calls / 60s | 90.5% | 84.0% | 19 / 21 (90.5%) | **0.13** (8 / 58) | **Plateaued**: 169-byte patch over S28; unaddressed grading timeout. |
| **`S33` (v13 Lean-Fit)** | 240s Phase-2 timeout, 28 calls/80 turns, 100% File@1, 10.7KB prompt | 5m / 28 calls / 240s | **100.0%** | **100.0%** | 20 / 21 (95.2%) | **0.12** (7 / 58) | **Over-Engineering Trap**: prompt bloat + AUTO-VERIFY complacency. |
| **`S38` (v14 Clean S1 Engine)** | S1 clean 7.5KB prompt + 240s timeout + 28 calls + proxy rule | 5m / 28 calls / 240s | **100.0%** | **100.0%** | **21 / 21 (100.0%)** | **0.22–0.24** (Target) | **Primary Champion**: eliminates false confidence, unlocks Phase-2 grading. |
| **`S36` (v14 Hybrid)** | S1 Brain + v14 Localizer (MAX_OUT_CHARS=5200) + 240s timeout | 5m / 28 calls / 240s | **100.0%** | **100.0%** | **21 / 21 (100.0%)** | **0.22–0.24** (Target) | Expanded symbol window prevents truncation on large repos. |
| **`S37` (v14 Stochastic)** | S1 Brain + T=1.0, top_k=64 + 240s timeout + 28 calls | 5m / 28 calls / 240s | **100.0%** | **100.0%** | **21 / 21 (100.0%)** | **0.22–0.25** (Target) | Breaks deterministic traps on ambiguous multi-branch bugs. |
| **`S38` $\cup$ `S37` (Dual Portfolio)** | Deterministic Anchor (`S38`) + Stochastic Explorer (`S37`) | 5m / 28 calls / 240s | **100.0%** | **100.0%** | **21 / 21 (100.0%)** | **0.26–0.29** (Expected) | **Top-10 / #1 Frontier**: order-statistics variance harvesting."""

if old_table in text:
    text = text.replace(old_table, new_table)
    print("Successfully replaced Table 4.1!")
else:
    print("Old table not found in text!")

with open(paper_path, "w", encoding="utf-8") as f:
    f.write(text)
