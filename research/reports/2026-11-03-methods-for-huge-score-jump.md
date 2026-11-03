# Research Report: Methods to Achieve a Huge Jump in Score
**Competition:** Kaggle — Google: The Gemma 4 Developer Agent Competition  
**Evaluation Target:** SWE-bench-style Resolution Rate across ~120 sequential tasks (58 Public / 58 Private) within a 12-hour total ceiling.

---

## Executive Summary: Where the Score Plateau Comes From

On the public leaderboard, scores cluster tightly around **0.17 to 0.24** (10 to 14 solved tasks out of 58), with only top entries reaching **0.29** (17/58). Because each solved task represents a $\approx 0.017$ (1.7%) jump, gaining just **3 to 5 additional resolved tasks produces a massive leap on the leaderboard**.

A cross-analysis of top-tier literature (Agentless, SWE-agent, AutoCodeRover, Warp, Droid, SWE-Protégé, Terminal-Bench 2.1) alongside local empirical evaluations (129-task sweeps and 163-run timing traces) reveals that **model intelligence is NOT the primary bottleneck**. Teachers (like DeepSeek V4 Pro or Qwen 27B) in the exact same harness resolve only 4–5 more tasks than Gemma 4 31B.

The actual ceiling stems from **agentic friction, execution budget traps, and fragile edit mechanics**:
1. **Late first-edits:** Failed trajectories average ~183 seconds before attempting their first edit (wandering in search loops), whereas solved trajectories edit around ~106 seconds.
2. **Edit formatting & parsing failures:** Gemma 4's tool parser frequently mangles triple-quotes (`"""`) or multi-line strings, entering 20+ turn infinite retries.
3. **Lossy context compaction in ADK 1.36:** At 14,336 tokens, ADK compaction discards prior tool calls and returns, blinding the agent.
4. **Time & turn exhaustion:** Aimless exploration burns the 8-minute / 28-tool-call task budget before a patch can be submitted.

Below are the **5 high-leverage architectural and harness methods** proven across benchmarks to deliver a significant score breakthrough.

---

## Method 1: Structural "Early Best-Guess Edit" Stage (Expected Gain: +2 to +4 Tasks)

### The Academic & Empirical Basis
- In a 163-run timing study on Gemma 4, **the gold file was opened by call 2 or 3 in 84% of runs**, yet solved runs placed their first edit at **~106 seconds** compared to **~183 seconds** for failed runs. Post-edit iteration time was identical (~80 s) in both cohorts.
- Prompting instructions like *"please edit early"* are consistently ignored by LLMs once they enter ReAct tool loops.

### The Mechanism
Implement a **forced stage transition** at the harness/prompt layer:
- **Phase 1: Scout & Localize (Calls 1–4):** Restrict tools to fast lexical/BM25 retrieval. Identify the target file and function span.
- **Phase 2: Mandatory First Edit Checkpoint (Call 5–8):** If no edit has been executed by Call 6, inject a system-level steering contract: *“You have identified candidate lines. Generate your best-guess patch now. You can verify and refine it afterward.”*
- **Why this produces a jump:** Over 85% of solvable SWE tasks are **single-file, local bug fixes**. Forcing an early concrete diff converts passive search into active hypothesis testing while preserving 60% of the turn budget for verification.

---

## 2. Warp-Style Robust Edit Fallback Chain & Loop Guard (Expected Gain: +2 to +3 Tasks)

### The Academic & Empirical Basis
- **SWE-agent** demonstrated that adding edit-guardrails (syntax validation + auto-rollback) increased resolution rates by **+3.0 percentage points**. Trajectory survival dropped from 90.5% to 57.2% after a single failed edit.
- **Warp (71% SWE-bench Verified, #1 Terminal-Bench):** Uses a single-agent architecture with a **3-tier match fallback chain** and returns machine-readable error reasons rather than raw tracebacks.
- In Kaggle's Gemma 4 harness, vLLM tool-call parser errors on multiline python docstrings (`"""`) cause the agent to repeat the exact same malformed edit up to 27 times, burning the entire clock.

### The Mechanism
Upgrade the custom `edit_file` / `patch` tool:
1. **Fallback Matching Chain:**
   - Level 1: Strict exact string match.
   - Level 2: Whitespace- and indentation-agnostic match (normalizing tab/space discrepancies).
   - Level 3: Fuzzy sequence matching (Jaro-Winkler / Levenshtein similarity $\ge 0.92$).
2. **Duplicate-Call Rejection:** If the agent emits an identical payload that failed on the preceding turn, intercept it immediately and return:  
   *`"Error: Duplicate failed action detected. The target string was not found in <path>. Run read_file around line N to refresh the exact content."`*
3. **Syntax / Lint Pre-Commit Gate:** Run `ast.parse()` on the modified file in-memory before writing to disk. If invalid, reject the edit with line-level syntax feedback.

---

## 3. Targeted Two-Step Verification (FAIL $\to$ PASS) (Expected Gain: +1 to +3 Tasks)

### The Academic & Empirical Basis
- **Agentless (38.8% Verified):** Multi-candidate generation combined with automated verifier selection increased resolve rates from 25.7% to 32.0%. 
- Running full test suites (`pytest .`) is catastrophic under Kaggle's 8-minute limit (suites in repos like `sympy` or `requests` take 100+ seconds).
- However, submitting blindly without running tests results in regressions or empty patches.

### The Mechanism
Enforce a disciplined, targeted test workflow in the system prompt:
1. **Extract/Reproduce:** Instruct the agent to locate or write a minimal reproduction test or invoke only the specific test method mentioned in the issue description (e.g., `pytest tests/test_core.py::test_case_bug`).
2. **Pre-Edit Failure Check:** Confirm the test **FAILS** before modifying code. (Agentless found that generated reproduction tests have high false-positive rates if not verified on the unpatched repo first).
3. **Post-Edit Pass:** Apply the patch and confirm the test **PASSES**.
4. **Hard Submit Trigger:** Once the test passes, the agent must invoke `submit_patch` immediately rather than wandering into code cleanup.

---

## 4. Mitigating ADK 1.36 Compaction via a Local Trace Buffer (Expected Gain: +1 to +2 Tasks)

### The Academic & Empirical Basis
- In Google ADK 1.36, once the session crosses the compaction threshold (`14,336 tokens`), the context compaction routine summarises dialogue history and **drops older tool calls and raw outputs**.
- The model loses track of code snippets it read 6 turns earlier, triggering degenerative loops (reading lines 1–150 of the same file again).
- **Terminal-Bench top harness design (GLM custom harness / Droid):** Writes all raw tool outputs to a persistent scratch disk (`.traces/`), keeping the active prompt context compact.

### The Mechanism
1. **Trace Mirroring:** Whenever `run_command` or `read_file` executes, write the full output to `.traces/call_<id>.log` and only return the most concise slice (first 100 lines + summary) to the active agent prompt.
2. **Active Context Refresh:** Maintain a rolling 5-line status in scratch memory (`.agent_todo.md`) with:
   - Target File & Function
   - Working Hypothesis
   - Applied Diffs
3. When compaction occurs, the agent reads its `.agent_todo.md` and immediately recovers its trajectory without starting over.

---

## 5. Budget Allocation & Hard Time-Gated Submission (Avoid Zeroes)

### The Competition Reality
- ~120 sequential tasks in 12 hours = **maximum 6.0 minutes per task on average**.
- If 15 hard tasks each consume a full 10-minute timeout, the 120th task will never run, or the entire notebook will trigger a 12.0h timeout (resulting in a score of `0.0` or `Error`).
- In SWE-bench and the Konwinski Prize, task solve times are **heavy-tailed**: most solvable tasks are fixed in $< 3.5$ minutes; tasks that take $> 8$ minutes are rarely solved regardless of time given.

### Optimal `eval_config.yaml` Parameters:
```yaml
evaluation:
  max_time_minutes: 7.5      # Cut off early to protect global 12h notebook quota
  timeout_seconds: 120        # Cap individual shell commands (prevent hanging test runners)
  max_tool_calls: 26          # Prevent exploratory thrashing
  max_turns: 70
```

### The $T - 90\text{s}$ Emergency Flush:
If remaining task time drops below 90 seconds and an edit has already been made to the repo:
- The harness or system prompt instructs the agent: *“Time budget nearly exhausted. Disregard further test expansion. Execute `git diff` review and invoke `submit_patch` immediately.”*
- A best-guess patch has a non-zero probability of passing hidden tests; an incomplete turn due to a timeout yields a guaranteed zero.

---

## Summary Table: Action Plan for Next Candidate (S6 / S7)

| Lever | Innovation | Root Bottleneck Solved | Expected Score Impact |
|---|---|---|---|
| **1. Structural Early Edit** | Force best-guess edit call by Turn 6–8 | Solves 183s vs 106s edit lag; avoids time-outs | **+2 to +4 tasks** |
| **2. Robust Fuzzy Editor** | 3-stage fallback (Exact $\to$ Space-agnostic $\to$ Fuzzy) + parser error guard | Prevents 27-call infinite retry loops on `"""` | **+2 to +3 tasks** |
| **3. FAIL $\to$ PASS Test Flow** | Targeted single-test execution (no full pytest) | Eliminates regression bugs without spending minutes on test suites | **+1 to +2 tasks** |
| **4. Trace File Buffer** | Mirror tool returns to `.traces/` to survive ADK compaction | Solves context amnesia past 14k tokens | **+1 to +2 tasks** |
| **5. Strict Budget & Emergency Exit** | 7.5 min / 120s timeout + $T-90$s submit flush | Prevents global 12h notebook run failure | **Protects 2–5 tasks** |

Implementing Levers 1, 2, and 5 together provides the most reliable pathway to move from the 10–14 task cluster (~0.20) into the 16–18+ task tier (**0.28 – 0.31+**), placing within top prize contention.
