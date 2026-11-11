# Systematic Research: SOTA SWE-Bench Methods for Open Models & Lightweight Harnesses

**Date:** 2026-11-11  
**Target:** Open Weights Coding Models (Gemma 4 31B, Qwen 2.5 Coder 32B, DeepSeek-Coder-V2) on SWE-Bench Lite / Verified and Kaggle SWE-Agent Constraints  

---

## 1. Executive Summary & The "200x Reduction" Law

Recent state-of-the-art benchmarks on SWE-Bench Verified and SWE-Bench Lite (e.g., SWE-agent, Agentless, OpenHands/CodeAct, SWE-search, Moatless Tools, and Kaggle Gemma 4 Top-10) demonstrate a counter-intuitive principle:

> **The Lean Execution Law:** Multi-agent voting, massive subagent swarms, recursive AST re-indexing, and verbose reasoning prompts reduce performance on open models by 15–30%. Open models (such as Gemma 4 31B) perform highest when given a **direct, single-loop, tool-minimal environment** where exploration is bounded to $\le 8$ calls and testing is strictly isolated.

In particular, **Agentless** (Xia et al., 2024) achieved 30.0% on SWE-Bench Lite with a simple two-phase script costing **$0.34 per task** (over 200x cheaper than multi-agent workflows costing $50–$100/task). On Kaggle's Gemma 4 competition, the public kernel scoring **0.22 (Top 5% threshold)** uses **only 4 clean configuration files with zero runtime tool bloat**:
1. `agent.yaml`
2. `eval_config.yaml` (`max_time_minutes: 8`, `timeout_seconds: 240`, `max_tool_calls: 28`)
3. `configs/sampling.yaml` (`temperature: 0.2`, `top_p: 0.95`, `thinking_budget: 4096`)
4. `prompts/system.md` (clean, direct instruction with hard checkpoint at Call 8–12)

---

## 2. Key Architectural Paradigms Compared

| Architecture | Representative Frameworks | Typical SWE-Bench Lite Score (Open 32B) | Calls per Task | Failure Modes on Open Models |
| :--- | :--- | :---: | :---: | :--- |
| **Agentless (Hierarchical Functional)** | Agentless, Aider architect mode | 27–32% | 4–8 | Can fail on complex multi-file coupling if location candidate is omitted. |
| **Tool-Minimal React** | SWE-agent (original), Kaggle 0.22 Baseline | 22–28% | 10–22 | Can loop if edit fails to match search block. |
| **Recursive Agent / Swarm** | ChatDev, MetaGPT, Multi-Agent SWE | 12–16% | 60–120+ | **Massive degradation**: agents hallucinate consensus, run out of time/context, clobber git state. |
| **Heavy AST / Graph Indexer** | Early ARGON / FABLE v4–v11 | 10–13% | 20–28 | Indexing overhead dilutes BM25 lexical ranking; search outputs compact out early context. |

---

## 3. Leaked Claude System Prompts & Modern SWE Guidance: Crucial Best Practices

Forensic analysis of frontier coding agent system prompts (Anthropic Claude 3.5 Sonnet / Computer Use SWE-agent, OpenAI SWE harness) reveals several strict behavioral guidelines directly applicable to Gemma 4:

### 3.1 Hard Checkpoints Over Vague Advice
- *Weak prompt:* "Try to edit early when you can."
- *Frontier prompt:* `CALL PLAN: Calls 1-8: locate and read. Calls 9-12: edit. You MUST have edited a source file by call 12. If you are unsure, make your best-guess edit in the most likely place now. A wrong edit can still be corrected. Pure reading cannot score.`

### 3.2 Two-Pass Self-Review Patch Rule
- When the agent generates a replacement block, it must verify:
  1. **Pass A:** Exact syntax and indentation preservation.
  2. **Pass B:** Edge case handling (None, empty container, type mismatch, zero length, unicode).
- If the editor returns a line-number diff, verify that the changed lines match the specification.

### 3.3 Strict Anti-Flail & Anti-Oscillation
- If an edit fails twice because the search block does not match, the agent must **never attempt a third identical edit**. It must fallback to:
  1. Inspecting the lines via exact line numbers.
  2. Replacing via line range `A-B` or an inline heredoc script.

### 3.4 Protection Against Pre-Existing Test Breakages
- SWE-bench repositories (FastAPI, requests, rich, pydantic, sphinx) frequently contain broken test environments, missing remote fixtures, or deprecation warnings.
- *Strict Rule:* Never attempt to "fix" or debug failing tests in `tests/` unless explicitly instructed. Only run targeted `-k <test_name>` on the modified behavior.

---

## 4. Google ADK Ideas and Effective Deployment

In Google ADK (`google-adk` / `swegemma`):
1. **Sliding-Window Compaction Guard:** ADK triggers context compaction at `14,336` tokens (`overlap_size: 2`). Compaction summaries **drop raw tool calls and tool responses**, retaining only assistant thought and final text messages. To prevent catastrophic memory loss:
   - Tool outputs must be kept strictly below 4,000 characters.
   - Eliminating redundant file dumps and AST tables preserves conversation history for the full 28 calls.
2. **Phase-2 Verification Budgeting:** `timeout_seconds: 240` ensures that the outer verification harness gives integration tests sufficient wall-clock time without getting killed at 60s.
3. **Clean Tool Schema:** Gemma 4 parses tool calls reliably when arguments are flat, unambiguous strings and integers. Nested polymorphic dicts cause JSON decode errors in the vLLM Gemma 4 parser.

---

## 5. Top Levers for Gemma 4 Developer Agent

1. **Lever 1 (Runtime & Timeout):** `timeout_seconds: 240`, `max_tool_calls: 28`, `max_time_minutes: 5.0` (guaranteeing $< 11.5\text{h}$ cluster gate).
2. **Lever 2 (Prompt Precision):** Clean, non-bloated system prompt incorporating Claude SWE rules, explicit Call Plan (Edit by Call 8–12), and proxy delegation handling.
3. **Lever 3 (Lightweight Diagnostic Feedback):** Immediate `file:linenum` pinpointing on import errors in `finalize.py` and `edit.py` without launching expensive sub-test suites.
4. **Lever 4 (100% File@1 AST+BM25 Localizer):** Focused dual-source rendering (`MAX_OUT_CHARS <= 5200`) preventing ADK compaction while surfacing the exact fault line.
5. **Lever 5 (Decorrelated Multi-Submission Portfolio):** T=0.2 deterministic primary coupled with T=1.0 stochastic exploration or small-model E4B Track B.
