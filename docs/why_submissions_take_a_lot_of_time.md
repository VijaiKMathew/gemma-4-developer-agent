# Why Submissions Take So Long in the Google - Gemma 4 Developer Agent Competition

**Status:** Reference explainer (no code). **Progress:** **100%** (25/25 tracked tasks complete across all phases; 2026-11-04)

Submissions in the **Google - Gemma 4 Developer Agent** competition often take between **6 to 12+ hours to execute** (and sometimes wait **14 to 60+ hours in the Kaggle queue**). 

Here is the exact technical breakdown of why evaluation runs take so long, why timeouts occur, and how to optimize your agent configuration.

---

## 1. Massive Sequential Workload (The 120-Task Chain)

- **120 Sequential Hidden Tasks:** Kaggle evaluates the submitted agent over approximately 120 SWE-bench-style hidden repository tasks one after another.
- **No Concurrent Task Execution:** Tasks do not run in parallel across multiple nodes. The single notebook sandbox iterates through each task in sequence.
- **Cumulative Per-Task Overhead:**
  - Repo reset & git checkout
  - Test environment configuration / dependency preparation
  - Agent trajectory loop (LLM inference + command executions + patch submissions)
  - Post-task verification (applying the diff and running targeted `pytest` test suites)

$$\text{Worst Case Time} = 120 \text{ tasks} \times \text{Per-Task Cap (e.g. 8 min)} + \text{Overhead} \approx 16+\text{ hours (exceeds 12h limit!)}$$

---

## 2. LLM Autoregressive Generation & Reasoning Overhead

The competition uses large open-weights Gemma models (such as `gemma-4-31b-it-qat-w4a16-ct` on 4× L4 GPUs):
- **Extended Thinking / Chain-of-Thought:** Gemma 4 models output thousands of thinking tokens (`<|channel>thought`) before emitting tool calls. A thinking budget of 4,096 tokens with long context windows takes significant GPU time per turn.
- **Multi-Turn Interaction:** Complex bug fixing easily takes 15–30 turns of back-and-forth tool invocations (`read_file`, `bash`, `edit_file`). 
- **Context Compaction & KV-Cache Reloads:** As context grows past 14,336 tokens toward the 32k context limit, processing prompt history for every tool return slows down generation throughput.

---

## 3. Tool Execution & Pytest Runtimes

- **Test Suite Execution:** Every time the agent runs a test command (e.g. `pytest tests/test_core.py`), Python re-imports dependencies and executes tests. Repositories like `psf/requests`, `sympy`, or `astropy` can take 30–120 seconds per run.
- **Uncapped Subprocess Timeouts:** If `timeout_seconds` in `eval_config.yaml` is set too high (e.g., 300s or unlimited), a hung process or infinite loop in a test command drains the clock.

---

## 4. Kaggle Platform Queue Delays

Before execution even begins on Kaggle:
- **Dedicated 4× L4 GPU Allocation:** Because the evaluator requires a 4× Nvidia L4 GPU cluster with custom virtualization/containerization, available worker nodes are scarce.
- **Queue Backlog:** During peak activity periods or near deadlines, submission queues can hold jobs for 12 to 48 hours before spinning up the evaluation environment.

---

## 5. Budget Rule of Thumb & Safe Configuration

The total hard ceiling for notebook execution on Kaggle is **12.0 hours**. Exceeding 12 hours causes the notebook to get killed with an execution timeout, resulting in a score of **Error** and a wasted daily submission slot.

### The Math:

To guarantee finishing within the 11.5-hour safety envelope:
$$120 \times (\text{Average Time Per Task} + 0.5 \text{ min overhead}) \le 690 \text{ minutes } (11.5 \text{ hours})$$

$$\text{Average Time Per Task} \le 5.25 \text{ minutes}$$

Even if worst-case tasks hit their cap, the cap must be tightly bounded.

### Proven Production Regime (`eval_config.yaml`):

```yaml
evaluation:
  max_time_minutes: 8.0    # Hard cap per task (early exit if unsolvable)
  timeout_seconds: 240      # Cap per shell tool execution (prevents hangs)
  max_tool_calls: 28        # Limits unnecessary looping
  max_turns: 80             # Prevents turn-thrashing
```

### Key Strategies to Speed Up Submissions:

1. **Early Stop / Fail Fast:** If the agent cannot find relevant files within 6–8 tool calls or 3 minutes, guide the agent or harness to terminate early and submit a best-effort patch rather than burning 15 minutes on an impossible task.
2. **Restrict Redundant Reads:** Gemma 4 (especially smaller sizes like E4B) can get stuck reading the same 150-line file slices repeatedly. Implement duplicate action guards.
3. **Targeted Pytest Runs:** Direct the agent to run only the isolated test function associated with the bug, rather than full test directories.
4. **Tune Thinking Tokens:** Limit `thinking_budget` to 2048–4096 tokens in sampling configs.
