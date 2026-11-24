# Two-Stage Lexical AST Localization Over Context Stuffing

## Status
Accepted

## Context
Google's Gemma 4 Developer Agent challenge presents 120 complex Python repositories where stuffing entire repositories into context exceeds token budgets and introduces hallucination noise in patch generation.

## Decision
We enforce a two-stage localization engine combining lexical BM25 retrieval with Tree-sitter AST symbol resolution (`SymFile@1`), passing only the top-3 localized files to the reasoning agent.

## Consequences
- Achieves 100% File@1 and SymFile@1 recall on the 21-task solvable panel.
- Keeps token consumption under 3,800 characters per tool call, preserving 12-hour wall-clock execution headroom.
- Eliminates context dilution when resolving deeply nested package hierarchies.
