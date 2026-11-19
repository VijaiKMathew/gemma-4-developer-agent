# Competition Learnings & Disproven Arms Catalog

**Competition:** `gemma-4-developer-agent` (Featured, $75,000, deadline 2026-12-02)  
**Last Updated:** 2026-11-19 02:50:00 UTC  

---

## 1. Disproven Arms Catalog (Do Not Repeat)

Through empirical evaluation on 4xL4 panels and Kaggle submissions, the following hypotheses were conclusively disproven:

| Disproven Arm | Hypothesized Benefit | Empirical Reality / Failure Mode |
|---|---|---|
| **Multi-Agent Voting** | Multiple agents generate patches; majority vote selects winner. | Multi-agent setups exceed the 12-hour wall-clock container budget (120 tasks $\times$ 3 agents $\times$ 5 min = 30 hours). Instantly killed by timeout. |
| **Generic Trajectory SFT** | Fine-tuning Gemma 4 on random SWE-bench trajectories. | Distorts the model's instruction following; causes loops on `<\|channel\>thought` tokens and hallucinated tool calls. |
| **Disabling Thinking** | Setting `include_thoughts: false` to save output tokens. | Drastic drop in resolution accuracy (-4 tasks locally). Gemma 4 requires chain-of-thought scratchpad to deduce complex Python tracebacks. |
| **Full-Repo Pytest** | Running `pytest` on the entire repo after every edit. | Test suites take 5–15 minutes on single-core CPU, immediately burning the 5.0-minute task budget. Must run only targeted test files. |
| **Graph-Only Navigation** | Navigating purely using AST call graphs without lexical search. | Fails on dynamic dispatch, decorators, kwargs passing, and data-driven routing. Hybrid AST + BM25 is strictly superior. |
| **ADK `ParallelAgent`** | Running parallel tool calls via ADK `ParallelAgent`. | ADK 1.36 has concurrency serialization bugs on subprocess pipes; tool responses get clobbered or dropped. |
| **Auto-Smoke Testing** | Running pytest inside `edit.py` to auto-verify changes. | Runs without `PYTHONPATH=/workspace`, verifying clean installed wheels instead of edits; misled model on 26.9% of tasks. |

---

## 2. Hard Non-Negotiables (Competition Rules & Infrastructure Constraints)

1. **One Base Model Per Submission:** Must be selected from `configs/competition.json` (e.g. `gemma-4-31b-it-qat-w4a16-ct` or `gemma-4-e4b-it-qat-w4a16-ct`).
2. **Bundle Size & Format:** Unpacked bundle $< 3\text{ GiB}$; only `.yaml`, `.yml`, `.md`, `.txt`, `.py`, `.json`, `.safetensors`. Zero symlinks, hidden files, or bytecode.
3. **`eval_config.yaml` Schema:** Accepts ONLY four keys:
   - `timeout_seconds`
   - `max_tool_calls`
   - `max_time_minutes`
   - `max_turns`
4. **12-Hour Container Budget Ceiling:**
   $$\text{Worst-case Hours} = \frac{120 \times (\text{max\_time\_minutes} + 0.5) + 15}{60} \le 11.5\text{ hours}$$
   At `max_time_minutes: 5.0`, worst-case is exactly **11.25 hours**.
5. **No Test Edits:** Never edit tests, `conftest.py`, `pytest.ini`, `pyproject.toml`, or `setup.cfg` in the generated patch. `finalize.py` must hard-revert them.
6. **Single-Pending Invariant:** Never dispatch a submission while a previous submission is active.

---

## 3. What Worked (Proven Architectural Mechanisms)

1. **Pure Clean $S_1$ Inner Loop:** Direct heredoc SEARCH/REPLACE editor with compile gate (`ast.parse`) without intrusive background subshells.
2. **240s Phase-2 Test Timeout:** Prevents SIGKILL on CPU-heavy test suites (`requests`, `fastapi`, `pydantic`).
3. **AST Symbol Indexing + BM25 Query Fusion:** Reciprocal Rank Fusion (RRF) achieving 100% File@1 localization across benchmark panels.
4. **Call 18 Finalize Mandate:** Prevents agent from exploring indefinitely and guarantees `submit_patch` is invoked with a non-empty patch before turn exhaustion.
5. **Context Compaction Buffer:** Strict prompt discipline keeping Turn 1 under 8,000 characters to prevent ADK 14k context compaction.
