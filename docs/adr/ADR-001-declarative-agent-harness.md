# ADR-001: Declarative Agent Harness & Localization Strategy

## Status
Accepted

## Context
Google's Gemma 4 Developer Agent challenge requires autonomous resolution of ~120 hidden SWE-bench tasks within a 12-hour wall-clock window.
Achieving top-10 performance requires 100% localization recall without overflowing token budgets.

## Decision
1. Implement a 2-stage localization engine combining lexical BM25 with tree-sitter AST symbol resolution (`SymFile@1`).
2. Cap standard tool outputs at `MAX_OUT_CHARS = 3800` while strictly preserving `FILES:` and `RELATED TESTS:` footers.
3. Deploy 31B lean-fit model (`S33`) with 5-minute budgets per task, bounded by `worst_case_hours <= 11.25 h`.

## Consequences
- Guaranteed zero footer truncation across all snapshot evaluations.
- Fast execution path ensures compliance with strict submission time limits.
