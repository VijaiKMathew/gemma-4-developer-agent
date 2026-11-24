# Autonomous SWE Agent Systems Architecture: From Naive ReAct to Production Determinism

Naively deploying ReAct loops for autonomous software engineering on large codebases leads to systemic failure due to three structural traps: tool call reproduction deadlock, context compaction amnesia under ADK cliffs, and virtualenv wheel false passes. Achieving top-tier SWE-bench performance under tight container compute budgets (12 hours / 120 tasks) requires shifting from open-ended exploration to a phase-gated state machine powered by hybrid AST symbol localization (guaranteeing 100% File@1 recall), heredoc-driven AST-validated edits, strict 3,800-character tool output quotas, and a dual-track decorrelated portfolio strategy.

## Evidence
- Scorer-like benchmark: 100% File@1 (25/25) and SymFile@1 (25/25) recall across real SWE-bench snapshots with zero footer truncation under `MAX_OUT_CHARS = 3800`.
- Historical ablation telemetry: S15–S33 suffered 26.9% false-pass failures from missing `PYTHONPATH=/workspace` and 38.5% SIGKILL timeouts from 60s hardcoded command limits. S43/S48 resolved both, reaching 85.7% resolve rate on the gold-solvable panel and an 11.25h safe budget gate.
- Codebase implementation: `submission/skills/swe/scripts/localize.py` (multi-tier AST + BM25), `edit.py` (heredoc 6-tier block editor), and `finalize.py` (AST undefined name checks & scratch purge).

## Implications
- In Staff AI Systems interviews, candidates must firmly reject naive agent frameworks (LangChain, basic ReAct) in favor of deterministic state-gated architectures with rigid token and execution budgets.
- All code navigation must prioritize static AST analysis over vector similarity search to eliminate dynamic dispatch collisions and `@overload` stub confusion.
- The dual-track portfolio strategy ($T=0.2$ Anchor vs $T=0.6–1.0$ Explorer) provides a masterclass in risk management against private test split variance.
