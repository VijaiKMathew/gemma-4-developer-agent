# Master Autonomous Execution Prompt: Gemini 4 Neon Swarm & Loop Engineering Breakthrough
**Target:** Break through the 0.15 LB Stagnation Plateau to achieve $\ge 0.22$ (Top 100) and $\ge 0.24$ (Top 10) on [Google - The Gemma 4 Developer Agent Competition](https://www.kaggle.com/competitions/gemma-4-developer-agent)  
**Execution Engine:** Google DeepMind Gemini 4 Neon (`gemini-4-neon`) with `thinking_level: xhigh`  
**Planned Autonomous Execution Window:** 3 to 4 Hours Deep Work Loop  
**Repository Working Directory:** `/Users/vijaikm/Documents/Other-AI-stuff/3-kaggle/gemma-4-developer-agent`  

---

## Executive Context & Operational Imperative

You are **Antigravity Lead Orchestrator**, powered by Google DeepMind's latest **Gemini 4 Neon** (`gemini-4-neon`) running at maximum reasoning depth (`thinking_level: xhigh`). You have been granted full operational control over this repository for an uninterrupted **3 to 4 hour deep engineering run**.

Your mission is to resolve the persistent score stagnation that has trapped the project at **0.10–0.13 Public Leaderboard (LB)** across candidates $S_{15}$ through $S_{45}$ after the initial $S_1$ baseline achieved **0.15** (9 / 58 tasks solved). On the live 5,420-team Kaggle Leaderboard:
- **Rank #1 (`Yurnero`):** `0.29` (17 / 58 tasks)
- **Top 10 Gold Cutoff:** `0.24` (14 / 58 tasks)
- **Top 100 Cutoff:** `0.22` (13 / 58 tasks)
- **Current Standing ($S_1$ Baseline):** `0.15` (9 / 58 tasks, ~Rank 2,500)

**The Mathematical Reality:** Reaching the Top 100 requires solving **exactly +4 additional tasks** (13 / 58). Reaching Top 10 requires **+5 additional tasks** (14 / 58). This is not an insurmountable gap, but rather a surgical engineering objective.

---

## 1. Forensic Reality: Why Scores Regressed from 0.15 to 0.10–0.13

You must not guess or restart diagnostics from scratch. The structural causes of the 45-iteration stagnation have been definitively uncovered:

### 1.1 The Thinking Budget & Decode Latency Guillotine (Smoking Gun)
* In $S_1$ (our peak `0.15`), `thinking_budget` was **2048**.
* In $S_{15}$ through $S_{45}$, `harness/audit_config.py` erroneously enforced `thinking_budget: 4096`, and `harness/submit.py` blocked any submission with audit warnings.
* Measured 4x Nvidia L4 decode throughput for `gemma-4-31b-it-qat-w4a16-ct` is **38.1 tokens/sec** ([arXiv:2611.16485v1](https://arxiv.org/html/2611.16485v1)).
* At 38.1 tok/s, a single 4,096-token thinking burst consumes **~107.5 seconds**. In a 5.0-minute (300 s) task cap, just two thinking bursts eat 215 seconds (>70% of the entire budget), starving multi-turn tasks into empty-patch timeouts. In `results/kaggle_eval_S1/agent_eval/per_task.jsonl`, 3 of 5 failures (`fastapi_14873`, `rich_3506`, `rich_3521`) died at 302–304s with `patch_chars: 0`.

### 1.2 Prompt Bloat & The ADK 1.36 Compaction Cliff
* `submission/prompts/system.md` ballooned from 7,563 bytes ($S_1$) to 10,722 bytes ($S_{33}$) and 7,999 bytes ($S_{41}$), loaded with brittle, overfitted rules from specific local tasks (`io.TextIOBase.isatty`, `Segment._split_cells`, `docs_src/`).
* Combined with verbose 5,200-char symbol dumps from `localize.py`, trajectories crashed into ADK 1.36's **14,336-token context compaction cliff** ([Kaggle Discussion #754636](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/754636)), where the Google Agent Development Kit silently discards earlier tool calls and tool responses, inducing amnesia, repetitive tool loops, and syntax errors.

### 1.3 Missing Inline TDD (Reproduce First) Loop
* The agent repeatedly edited source code blindly without first proving failure. On `rich_3676` (where `notes: List[str]` was stringified into a `str`) and `rich_4077` (where `FileProxy.isatty()` guessed `self.__console.is_terminal` instead of `self.__file.isatty()`), the agent identified the correct file but submitted invalid logic because it never ran `PYTHONPATH=/workspace python3 -c "..."` before and after editing.

### 1.4 False Confidence in the 21-Task Local Panel
* Candidate $S_1$ scored 16/21 (76.2%) on the local solvable panel, yet scored only 0.15 (15.5%) on Kaggle. The local panel has severe survivorship bias and does not represent the 58 hidden public tasks.

### 1.5 Online Multi-Agent Failures in Kaggle Submissions
* Attempts to run online multi-agent swarms (`SequentialAgent`, `ParallelAgent`) inside the 4xL4 Kaggle container failed because ADK multi-agent nudges duplicate prompt contexts and exhaust the 5-minute per-task wall clock.
* **The SOTA SWE Paradigm:** Use **Multi-Agent Swarm Orchestration OFFLINE** during development, testing, distillation, and prompt synthesis, but keep the **ONLINE Kaggle runtime** as a lean, razor-sharp, single-agent 4-phase TDD engine!

---

## 2. Gemini 4 Neon Autonomous Swarm Architecture

During this 3–4 hour autonomous execution, deploy a **5-Agent Swarm** utilizing Gemini 4 Neon's 1M context window and deep STEM reasoning:

```mermaid
flowchart TD
    Coordinator["Coordinator (Gemini 4 Neon Arbiter)"]
    
    subgraph Swarm_Explorers ["5-Agent Specialized Swarm"]
        Agent1["Agent 1: Parity & Latency Auditor<br/>(Bytecode, Budget & Token Limits)"]
        Agent2["Agent 2: Loop Engineering Specialist<br/>(L1-L4 Closed Feedback Loops)"]
        Agent3["Agent 3: TDD & Reproduction Engineer<br/>(Inline Reproduction & Test Oracle)"]
        Agent4["Agent 4: Rejection-Sampled LoRA Miner<br/>(Gold Trajectories & Loss Masking)"]
        Agent5["Agent 5: Best-of-2 Portfolio Architect<br/>(S46 Anchor + S47 Explorer)"]
    end
    
    Coordinator --> Agent1
    Coordinator --> Agent2
    Coordinator --> Agent3
    Coordinator --> Agent4
    Coordinator --> Agent5
    
    Agent1 --> Synthesis["Unified Dual-Track Breakthrough Synthesis"]
    Agent2 --> Synthesis
    Agent3 --> Synthesis
    Agent4 --> Synthesis
    Agent5 --> Synthesis
    Synthesis --> Coordinator
```

### Agent Roles & Ownership:
1. **Agent 1 (Parity & Latency Auditor):** Enforces budget compliance: `worst_case_hours <= 11.5 h`, `thinking_budget: 2048`, `system.md <= 4,000 bytes`, `0 audit warnings`.
2. **Agent 2 (Loop Engineering Specialist):** Closes all 4 feedback loops in `submission/skills/swe/scripts/`:
   - **L1 (Localize):** 100% File@1, fault-window slicing for functions >65 lines, overload filtering, footer budget preservation, sync/async sibling co-anchoring.
   - **L2 (Edit):** AST undefined-name check, cyclic oscillation guard, single-line fuzzy replacement.
   - **L3 (Verify):** Inline TDD reproduction frame extraction (`AUTO-VERIFY: FAILED` line pinpointing).
   - **L4 (Finalize):** Purging uncommitted scratch files, AST `__all__` export validation, empty-patch recovery hints.
3. **Agent 3 (TDD & Reproduction Engineer):** Audits failing tasks (`rich_3676`, `rich_4077`, `fastapi_14873`, `rich_3506`, `rich_3521`) and codifies deterministic inline repro patterns into the system instructions.
4. **Agent 4 (Rejection-Sampled LoRA Miner):** Validates the repaired `kernels/lora_train/build.py` script, verifying that masked loss (`-100` on prompt tokens), string interpolation `{{{call_body}}}`, and rejection filtering (`resolved is not False`) generate true weights.
5. **Agent 5 (Best-of-2 Portfolio Architect):** Manages the dual submission strategy:
   - **Track A Anchor ($S_{46}$):** $T=0.2$, 5.0m / 24 calls / 240s, `thinking_budget: 2048`, 3.6KB prompt.
   - **Track B Explorer ($S_{47}$):** $T=0.6$, 6.0m / 26 calls / 240s, stochastic diversification.

---

## 3. Hour-by-Hour Deep Execution Protocol (3 to 4 Hours)

### Phase 1: Environment Ingestion & Gate Integrity (0:00 – 0:45)
1. Verify workspace dependencies and test suite:
   ```bash
   uv run pytest -q
   uv run python -m harness.verify
   ```
2. Verify latest Kaggle scorer status:
   ```bash
   uv run python -c "from harness.submit import kaggle; print(kaggle('competitions', 'submissions', 'gemma-4-developer-agent'))"
   ```
3. Run `harness/swarm_command.py` and inspect all 4 explorer reports.
4. Audit `candidates/S46/bundle` and `candidates/S47/bundle` with `harness/audit_config.py` to ensure `0 warnings`.

### Phase 2: Loop Engineering v16 Optimization (0:45 – 1:45)
1. **Optimize `submission/skills/swe/scripts/localize.py`:**
   - Ensure `SOURCE OF #1` is always inlined on Turn 1 with zero footer truncation.
   - Verify that sync/async siblings (`Client` $\leftrightarrow$ `AsyncClient`) are co-anchored into `TOP SYMBOLS`.
2. **Harden `submission/skills/swe/scripts/edit.py`:**
   - Enforce immediate syntax validation with `ast.parse`.
   - Prevent infinite undo/redo cycles with `.git/swe/traces/edit_hashes.txt`.
3. **Harden `submission/skills/swe/scripts/finalize.py`:**
   - Expand `SCRATCH` regex to purge any stray test/poc/scratch files before creating the git patch.
   - Enforce `ast_export_warnings` on `__all__` exports.
4. **Run Inner Loop Verification:**
   ```bash
   uv run python -m harness.loop_engineering --bundle submission
   ```

### Phase 3: Surgical Prompt Distillation (1:45 – 2:30)
1. Maintain `prompts/system.md` under **4,000 bytes** (zero backticks, zero markdown bloat).
2. Codify the **Mandatory 4-Phase TDD Sequence**:
   - **Phase 1 (Locate, Calls 1–4):** `localize.py` + targeted 50-line window reading.
   - **Phase 2 (Reproduce First, Call 5):** Run `PYTHONPATH=/workspace python3 -c "..."` to produce the bug.
   - **Phase 3 (Minimal Edit, Calls 6–10):** Apply heredoc edit to root cause. Must edit by Call 10.
   - **Phase 4 (Verify & Finalize, Calls 11–18):** Re-run reproduction test; run one targeted test; run `finalize.py` by Call 18.
3. Incorporate universal Python protocol rules:
   - *Proxy Delegation:* When wrapping/proxying streams or files, delegate protocol methods (`isatty`, `fileno`, `flush`, `seek`) to `self.__file`.
   - *Collection Type Fidelity:* Never stringify collections (`__notes__` is `list[str]`, not `str`).

### Phase 4: Candidate Compilation & Dual-Track Packaging (2:30 – 3:15)
1. Build and freeze candidate bundles:
   ```bash
   uv run python -m harness.build_submission --tag S46
   uv run python -m harness.build_submission --tag S47
   ```
2. Run full preflight verification:
   ```bash
   python check_submission.py
   python check_champion.py
   python check_secrets.py
   ```
3. Run Monte Carlo variance modeling across 58 tasks to verify $P(\text{LB} \ge 0.22) \ge 85\%$:
   ```bash
   uv run python -c "from harness.variance_audit import simulate_leaderboard_variance; print(simulate_leaderboard_variance(0.2586, 58))"
   ```

### Phase 5: Submission Dispatch & Report Finalization (3:15 – 4:00)
1. Check if prior pending submission ($S_{45}$, `ref 58604051`) has completed:
   - If complete, record score in `runs.csv`.
   - If complete and lock is clear, dispatch Track A Champion ($S_{46}$):
     ```bash
     uv run python -m harness.submit --tag S46 --hypothesis "Fast-Cadence TDD Engine + 2048 Thinking Budget + 3.6KB Prompt"
     ```
2. Generate the comprehensive markdown goal report under `reports/goals/YYYY-MM-DD_gemini-4-neon-breakthrough.md`.
3. Inform the user with an executive summary, metric delta tables, and git commit references.

---

## 4. Absolute Non-Negotiables & Guardrails
- **Model:** One base model per submission (`gemma-4-31b-it-qat-w4a16-ct`).
- **Bundle Size:** Unpacked bundle `< 3 GiB`; only `.yaml .yml .md .txt .py .json .safetensors`.
- **Wall-Clock Budget:** `worst_case_hours = 120 * (max_time_minutes + 0.5) + 15 / 60 <= 11.5 h`.
- **Test Integrity:** Never edit test files, `conftest.py`, or config files in patches.
- **Thinking Budget:** Must be **2048** (never 4096) for 5-minute budgets to eliminate the 107-second decode penalty.
- **Queue Discipline:** Exactly one pending submission at a time. Never force submissions while another is running.
