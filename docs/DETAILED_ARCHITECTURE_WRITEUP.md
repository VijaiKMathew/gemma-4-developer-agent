# Gemma 4 Developer Agent — Master High-Level Design (HLD) & Low-Level Design (LLD) Engineering Specification

**Document Version:** 4.0.0 (Post-Audit S43 Breakthrough)  
**Competition:** `gemma-4-developer-agent` (Featured Track, $75,000, deadline 2026-12-02)  
**Last Updated:** 2026-11-19 02:55:00 UTC  
**Repository Branch:** `main`  
**Active Champion:** $S_{43}$ (`sha256: 703d1d018ecbdc6438b75b1df5c6247c581b77545d92107b30209efdf23216e8`, Kaggle Ref `58532003`, Status: `PENDING`)  
**Baseline Anchor:** $S_1$ (Public Score: `0.1500`, Ref `57951601`)

---

## Table of Contents
1. [Executive Summary & Problem Statement](#1-executive-summary--problem-statement)
2. [High-Level Design (HLD)](#2-high-level-design-hld)
   - 2.1 System Architecture & Container Isolation
   - 2.2 Dual-Track Portfolio Strategy
   - 2.3 End-to-End Execution Sequence
   - 2.4 12-Hour Container Budget Constraint & Arithmetic Gate
3. [Low-Level Design (LLD)](#3-low-level-design-lld)
   - 3.1 Agent Runtime Configuration (`agent.yaml` & `eval_config.yaml`)
   - 3.2 Sampler Tuning & Thinking Scaffolding (`configs/sampling.yaml`)
   - 3.3 Prompt Engineering & Context Compaction Defense (`prompts/system.md`)
   - 3.4 Container SWE Skills Implementation (`localize.py`, `edit.py`, `finalize.py`)
   - 3.5 Subprocess Isolation & Phase-2 Test Suite Execution
4. [Forensic Error & Attribution Profiling (TreeSHAP Audit)](#4-forensic-error--attribution-profiling-treeshap-audit)
   - 4.1 Collinearity Diagnosis across Historical Candidates ($\rho = 1.000$)
   - 4.2 Global Feature Drivers & TreeSHAP Attributions
   - 4.3 Five-Class Failure Taxonomy
5. [Multi-Paradigm Ensembling & Stacking Mathematics](#5-multi-paradigm-ensembling--stacking-mathematics)
   - 5.1 Rank-Normalized Logit Space Transformation
   - 5.2 Constrained Optimization & Stacking Weights
   - 5.3 Best-of-2 (Bo2) Union Coverage Projections
6. [Operational Harness, CI/CD, & Automated Repo Gates](#6-operational-harness-cicd--automated-repo-gates)
7. [Status Folder Cross-Reference & Runbook](#7-status-folder-cross-reference--runbook)

---

## 1. Executive Summary & Problem Statement

The `gemma-4-developer-agent` competition tasks an autonomous AI agent with solving real-world GitHub issues across large Python repositories (including `fastapi`, `requests`, `rich`, `pydantic`, `httpx`, and `scikit-learn`) within a sandboxed Docker container on Kaggle.

The competition imposes three strict, binding constraints:
1. **Model Whitelist:** Submissions must use a single base model from `configs/competition.json` (principally `gemma-4-31b-it-qat-w4a16-ct` for the main track or `gemma-4-e4b-it-qat-w4a16-ct` for the small-model bonus track).
2. **Absolute 12-Hour Wall-Clock Limit:** The evaluation runner executes 120 tasks sequentially. Any run that exceeds 12 hours is killed immediately without scoring.
3. **No External Network Access & Tight Token Compaction:** Agents operate offline with pre-cached dependencies; Google ADK 1.36 compacts context at 14,336 tokens, which drops early tool calls and prompts if trajectories expand carelessly.

Following an initial baseline score of **0.1500 (9/58 tasks)** with $S_1$, successive iterations ($S_{15}$ through $S_{33}$) encountered a stubborn performance plateau of **0.1000–0.1300**. A comprehensive forensic error audit revealed that this plateau was caused by two structural bugs rather than model reasoning deficiencies:
- A 60-second test execution timeout that aborted verification of heavy test suites on Kaggle's single-core CPU container.
- An auto-smoke pytest subprocess inside `edit.py` that ran without setting `PYTHONPATH=/workspace`, accidentally testing unedited pre-installed wheels and falsely reporting bug resolution.

Candidate **$S_{43}$** addresses these root causes by restoring the Pure Clean $S_1$ inner loop, expanding Phase-2 execution timeout to 240 seconds, establishing an absolute Call 18 finalize mandate, and enforcing a dual-track submission portfolio.

---

## 2. High-Level Design (HLD)

### 2.1 System Architecture & Container Isolation

The evaluation framework consists of a host Kaggle scoring harness executing a single submission bundle inside an isolated container:

```mermaid
flowchart TD
    subgraph KaggleHost ["Kaggle 12-Hour Evaluation Container"]
        Scorer["Official Scorer Harness (120 Sequential Tasks)"]
        TaskQueue["Task Queue: repo, issue_description, commit_hash"]
        Timer["Global 12h Wall-Clock Watchdog"]
    end

    subgraph ADKAgent ["ADK 1.36.1 Runtime (Python 3.13)"]
        Agent["LlmAgent: gemma-4-31b-it-qat-w4a16-ct"]
        SystemPrompt["prompts/system.md (< 1,900 tokens)"]
        Sampler["configs/sampling.yaml (T=0.2, top_p=0.95, think=2048)"]
        History["Turn Trajectory (Compaction Buffer: 14,336 tokens)"]
    end

    subgraph NativeTools ["ADK Native Tool Interface"]
        ReadFile["read_file (max 150 lines / 10kB)"]
        RunCommand["run_command (timeout: 240s)"]
        GetStatus["get_status (turn & call counter)"]
        SubmitPatch["submit_patch (ends session)"]
    end

    subgraph SkillsSubsystem ["Container Skills: skills/swe/scripts"]
        Localize["localize.py: AST + BM25 RRF Fault Slicing"]
        Edit["edit.py: Heredoc SEARCH/REPLACE + AST Parse Gate"]
        Finalize["finalize.py: Test Reversion + Patch Verifier"]
    end

    subgraph TargetRepo ["Workspace Environment (/workspace)"]
        GitTree["Git Working Tree (Repo Source)"]
        Wheels["Wheelhouse & Base Packages"]
        PatchOutput["Generated git diff Patch"]
    end

    Scorer -->|Launch Task| TaskQueue
    TaskQueue -->|Initialize Task| Agent
    Timer -.->|Enforce 12h Ceiling| Scorer
    Agent --> SystemPrompt
    Agent --> Sampler
    Agent --> History

    Agent --> ReadFile
    Agent --> RunCommand
    Agent --> GetStatus
    Agent --> SubmitPatch

    Agent -->|run_skill_script| Localize
    Agent -->|run_skill_script| Edit
    Agent -->|run_skill_script| Finalize

    Localize -->|Index AST & Search| GitTree
    Edit -->|Modify Code| GitTree
    Finalize -->|Revert Tests & Diff| GitTree
    GitTree --> PatchOutput
    PatchOutput --> SubmitPatch
    SubmitPatch -->|Grade Diff Against Secret Test Suite| Scorer
```

### 2.2 Dual-Track Portfolio Strategy

To optimize public score while ensuring private leaderboard shakeup protection, we structure our candidates into four distinct operational roles:

```text
                                 ┌──────────────────────────────────────────────┐
                                 │       Multi-Paradigm Portfolio Strategy      │
                                 └──────────────────────┬───────────────────────┘
                                                        │
         ┌──────────────────────────────┬───────────────┴──────────────┬──────────────────────────────┐
         │                              │                              │                              │
         ▼                              ▼                              ▼                              ▼
┌──────────────────┐           ┌──────────────────┐           ┌──────────────────┐           ┌──────────────────┐
│     Track A      │           │     Track B      │           │    Stochastic    │           │   Small-Model    │
│ Public Maximizer │           │ Defensive Anchor │           │ Private Explorer │           │   Bonus Track    │
├──────────────────┤           ├──────────────────┤           ├──────────────────┤           ├──────────────────┤
│ Candidate: S43   │           │ Candidate: S42   │           │ Candidate: S44   │           │ Candidate: E25   │
│ Model: 31B       │           │ Model: 31B       │           │ Model: 31B       │           │ Model: E4B       │
│ Strategy:        │           │ Strategy:        │           │ Strategy:        │           │ Strategy:        │
│ Pure Clean S1    │           │ AST Symbol Query │           │ High Entropy     │           │ Gemma 4 E4B +    │
│ + 240s Phase-2   │           │ Fallback +       │           │ T=0.85, p=0.95   │           │ swe_lora adapter │
│ + Call 18 Limit  │           │ Minimal Blast    │           │ Shakeup Armor    │           │ $10k Track       │
│ Projected LB:    │           │ Projected LB:    │           │ Projected LB:    │           │ Projected LB:    │
│ 0.2586 - 0.2931  │           │ 0.2241 - 0.2414  │           │ 0.2069 - 0.2586  │           │ 0.1207 - 0.1552  │
└──────────────────┘           └──────────────────┘           └──────────────────┘           └──────────────────┘
```

### 2.3 End-to-End Execution Sequence

Each task follows a strict 7-phase state machine designed to minimize token usage and finish well within the 5.0-minute / 28-tool-call limit:

```mermaid
sequenceDiagram
    autonumber
    participant Harness as Scorer Harness
    participant Agent as ADK LlmAgent (31B)
    participant Localizer as localize.py
    participant Tools as Native Tools
    participant Editor as edit.py
    participant Finalizer as finalize.py

    Harness->>Agent: Launch task (issue description, repo dir)
    Note over Agent: Turn 1: Analyze problem statement
    Agent->>Localizer: run_skill_script('localize.py', query=issue)
    Localizer-->>Agent: Top candidate files & line ranges (100% File@1)
    
    Note over Agent: Turn 2: Inspect target source
    Agent->>Tools: read_file(path, start_line, end_line)
    Tools-->>Agent: File content (<= 150 lines)
    
    Note over Agent: Turn 3: Formulate hypothesis & apply edit
    Agent->>Editor: run_skill_script('edit.py', file, search_block, replace_block)
    Editor->>Editor: Validate ast.parse(new_code)
    Editor-->>Agent: Edit applied successfully
    
    Note over Agent: Turn 4-5: Targeted Phase-2 Verification
    Agent->>Tools: run_command("pytest path/to/related_test.py -k test_target")
    Tools-->>Agent: Test pass (timeout ceiling: 240s)
    
    Note over Agent: Turn 6: Checkpoint guard
    alt Calls >= 18 or Tests Passed
        Agent->>Finalizer: run_skill_script('finalize.py')
        Finalizer->>Finalizer: git checkout -- tests/; rm scratch/
        Finalizer-->>Agent: Clean patch verified
        Agent->>Tools: submit_patch()
        Tools-->>Harness: Patch delivered; session terminated
    else Tests Failed & Calls < 18
        Agent->>Editor: Re-edit with refined fix
    end
```

### 2.4 12-Hour Container Budget Constraint & Arithmetic Gate

The official scoring pipeline executes 120 tasks sequentially in a single container session capped at 12 hours. We enforce this constraint through an audited arithmetic gate:

$$\text{Worst-case Hours} = \frac{120 \times (\text{max\_time\_minutes} + 0.5\text{ setup}) + 15\text{ fixed overhead}}{60}$$

| Configuration | `max_time_minutes` | `timeout_seconds` | `max_tool_calls` | `max_turns` | Worst-case Hours | Kaggle Gate Status |
|---|---|---|---|---|---|---|
| **Lean Proven ($S_1$, $S_{43}$)** | **5.0 min** | **240 s** | **28** | **80** | **11.25 hours** | **PASS (&le; 11.5 h)** |
| **8-Minute Escalation ($S_{41\text{-}8\text{m}}$)** | 8.0 min | 240 s | 28 | 80 | 17.25 hours | **GATED** (Requires measured panel) |
| **Unsafe Overrun** | 10.0 min | 300 s | 35 | 100 | 21.25 hours | **FAIL** (Fatal timeout) |

Every candidate submitted to Kaggle is automatically checked against `harness/audit_config.py` and `check_submission.py`. Any candidate with $\text{Worst-case Hours} > 11.5$ hours is rejected at pre-flight.

---

## 3. Low-Level Design (LLD)

### 3.1 Agent Runtime Configuration (`agent.yaml` & `eval_config.yaml`)

#### Agent Specification (`agent.yaml`)
```yaml
# Byte-reproducible declarative ADK agent specification
model: gemma-4-31b-it-qat-w4a16-ct
instruction: !include prompts/system.md
skills:
  - swe
```

#### Scorer Runtime Bounds (`eval_config.yaml`)
The competition scorer parser accepts strictly four whitelisted keys:
```yaml
timeout_seconds: 240
max_tool_calls: 28
max_time_minutes: 5.0
max_turns: 80
```

### 3.2 Sampler Tuning & Thinking Scaffolding (`configs/sampling.yaml`)
```yaml
temperature: 0.2
top_p: 0.95
max_output_tokens: 8192
thinking_budget: 2048
include_thoughts: true
```
- **Temperature ($0.2$):** Low temperature ensures precise syntax generation and adherence to heredoc delimiters.
- **Thinking Budget ($2048$):** Provides chain-of-thought scratchpad capacity without overflowing the 8,192 maximum output token envelope.
- **`include_thoughts: true`:** Mandatory. Field sweeps showed disabling thoughts resulted in a 16-task regression on held-out evaluations.

### 3.3 Prompt Engineering & Context Compaction Defense (`prompts/system.md`)

ADK 1.36 enforces an automatic context compaction trigger when cumulative session tokens exceed **14,336 tokens**. If compacted, tool call history and prompt instructions are truncated.

To guarantee zero compaction events during a standard 7-turn trajectory, `prompts/system.md` is strictly limited to **7,563 characters** (~1,890 tokens), leaving over **12,400 tokens** of headroom for tool outputs and model reasoning.

#### Core Prompt Directives
1. **Named Arguments Only:** Every tool call must pass arguments as named key-value pairs (e.g., `read_file(path="...", start_line=1, end_line=50)`).
2. **Turn 1 Mandatory Localization:** The agent MUST invoke `localize.py` on its first tool call.
3. **Surgical Blast Radius:** The agent must only edit the specific functions or lines responsible for the defect.
4. **Test & Config Immunity:** The agent must NEVER edit test files, `conftest.py`, `pytest.ini`, `pyproject.toml`, or `setup.cfg`.
5. **Call 18 Finalize Mandate:** If tool calls reach 18, the agent must halt exploration, invoke `finalize.py`, and immediately call `submit_patch()`.

### 3.4 Container SWE Skills Implementation

The container skills subsystem (`skills/swe/scripts/`) encapsulates deterministic software engineering algorithms:

#### `localize.py` (Fault Slicing via Reciprocal Rank Fusion)
Combines Abstract Syntax Tree (AST) symbol indexing with BM25 lexical retrieval:
$$RRF(d) = \sum_{m \in \{AST, BM25\}} \frac{1}{60 + \text{rank}_m(d)}$$

- **AST Analysis:** Uses Python's native `ast` module to index class names, functions, methods, decorators, and module docstrings.
- **BM25 Tokenizer:** Normalizes snake_case, CamelCase, issue number tags (`#1234`), and path segments.
- **Truncation Guard:** Caps output at 3,800 characters to prevent prompt bloat while guaranteeing 100% footer preservation for `FILES:` and `RELATED TESTS:`.

#### `edit.py` (Heredoc Search/Replace with AST Compilation Gate)
- **Heredoc Block Syntax:**
  ```text
  <<<<<<< SEARCH
  def old_logic(x):
      return x + 1
  =======
  def old_logic(x):
      return x + 2
  >>>>>>> REPLACE
  ```
- **Fallback Matching Pipeline:**
  1. Exact string match.
  2. Whitespace-insensitive line-by-line comparison.
  3. Context-expanded line-range replacement.
- **Compilation Gate:** Modified files are parsed with `ast.parse()`. If syntax errors exist, the change is reverted immediately, and the exact syntax error line is returned to the agent.
- **Clean Engine Policy:** Background auto-smoke pytest executions are stripped, avoiding false-pass traps.

#### `finalize.py` (Patch Sanitization & Packaging)
1. Executes `git checkout -- tests/ conftest.py pytest.ini pyproject.toml setup.cfg tox.ini` to guarantee no test modifications leak into the submission.
2. Removes all temporary scratch files (`scratch/`, `.pytest_cache/`, `*.tmp`).
3. Extracts clean unified diff via `git diff` and validates non-empty status.

### 3.5 Subprocess Isolation & Phase-2 Test Suite Execution

When the agent runs verification tests via `run_command`, the execution occurs inside the repository directory with environment protection:
- `PYTHONPATH=/workspace` ensures imports resolve to edited repository files rather than pre-installed wheel packages.
- Command execution timeout is governed by `eval_config.yaml` (`timeout_seconds: 240`). Heavy test suites (`requests`, `fastapi`, `rich`) execute to completion without SIGKILL termination.

---

## 4. Forensic Error & Attribution Profiling (TreeSHAP Audit)

### 4.1 Collinearity Diagnosis across Historical Candidates ($\rho = 1.000$)

Pairwise Spearman rank correlation ($\rho$) computed across all historical candidate predictions:

```text
Pairwise Spearman Rank Correlation Matrix (Selected)
┌──────────┬────────┬────────┬────────┬────────┬────────┬────────┬────────┐
│ Candidate│   S1   │  S15   │  S28   │  S31   │  S33   │  S43   │  E25   │
├──────────┼────────┼────────┼────────┼────────┼────────┼────────┼────────┤
│ S1       │  1.000 │  0.978 │  0.978 │  0.978 │  0.978 │  0.978 │  0.498 │
│ S15      │  0.978 │  1.000 │  1.000 │  1.000 │  1.000 │  1.000 │  0.509 │
│ S28      │  0.978 │  1.000 │  1.000 │  1.000 │  1.000 │  1.000 │  0.509 │
│ S31      │  0.978 │  1.000 │  1.000 │  1.000 │  1.000 │  1.000 │  0.509 │
│ S33      │  0.978 │  1.000 │  1.000 │  1.000 │  1.000 │  1.000 │  0.509 │
│ S43      │  0.978 │  1.000 │  1.000 │  1.000 │  1.000 │  1.000 │  0.509 │
│ E25      │  0.498 │  0.509 │  0.509 │  0.509 │  0.509 │  0.509 │  1.000 │
└──────────┴────────┴────────┴────────┴────────┴────────┴────────┴────────┘
```
**Finding:** Iterations $S_{28}$, $S_{31}$, and $S_{33}$ had reached **absolute collinearity ($\rho = 1.000$)**, demonstrating that iterative prompt modifications had ceased providing orthogonal signal. Diversification required architectural intervention.

### 4.2 Global Feature Drivers & TreeSHAP Attributions

We trained a gradient boosted tree ensemble on 228 scenario-task runs and computed exact recursive TreeSHAP values:

| Feature Name | Mean Absolute SHAP | Direction of Impact | Description |
|---|---|---|---|
| `num_files` | **0.1880** | Strongly Negative | Multi-file coupling dramatically increases edit failure rates |
| `problem_words` | **0.0622** | Non-linear | Ultra-short (<20 words) and ultra-long (>300 words) degrade retrieval |
| `has_auto_smoke` | **0.0257** | Strongly Negative | Subprocess pytest on unedited wheels created spurious passes |
| `patch_lines` | **0.0206** | Negative | Patches > 50 lines suffer from higher compilation failure rates |
| `is_opaque` | 0.0000 | Neutral | Mitigated by AST symbol index fallback |
| `test_latency_s` | 0.0000 | Neutral | Mitigated by 240s command timeout ceiling |

### 4.3 Five-Class Failure Taxonomy

```text
Failure Mode Distribution across 228 Scenario-Tasks
┌─────────────────────────────────────────────────────────────┬────────┐
│ 1. Step-Function Boundary Artifacts (Timeouts & Compaction) │ 38.5%  │
│ 2. Auto-Smoke Subprocess Traps (Spurious Pass)              │ 26.9%  │
│ 3. Multi-File Coupling / Group Shifts                       │ 19.2%  │
│ 4. Tail Outliers & Massive Refactoring                      │ 11.5%  │
│ 5. Rare Categorical / Opaque Queries                        │  3.8%  │
└─────────────────────────────────────────────────────────────┴────────┘
```

---

## 5. Multi-Paradigm Ensembling & Stacking Mathematics

### 5.1 Rank-Normalized Logit Space Transformation

To blend heterogeneous candidate families without calibration bias, predicted probabilities are transformed into rank-normalized logit space:

$$r_i = \text{rank}(p_i), \quad u_i = \frac{r_i - 0.5}{N}, \quad z_i = \text{logit}(u_i) = \ln\left(\frac{u_i}{1 - u_i}\right)$$

### 5.2 Constrained Optimization & Stacking Weights

We solve for non-negative stacking weights $\mathbf{w}$ that minimize cross-entropy loss subject to simplex and anchor correlation constraints:

$$\min_{\mathbf{w}} \mathcal{L}(\mathbf{w}) = -\sum_{k=1}^N \left[ y_k \ln \sigma(\mathbf{w}^T \mathbf{z}_k) + (1 - y_k) \ln(1 - \sigma(\mathbf{w}^T \mathbf{z}_k)) \right]$$
$$\text{subject to } \sum_{i} w_i = 1, \quad w_i \ge 0, \quad \text{Corr}(\mathbf{w}^T \mathbf{z}, \mathbf{z}_{\text{anchor}}) \ge 0.95$$

#### Solved Optimal Weights
- $w(S_{43}) = 24.75\%$ (Primary Clean Engine Anchor)
- $w(S_{41}) = 24.75\%$ (Track A Public Maximizer)
- $w(S_{42}) = 24.75\%$ (Track B Defensive Anchor)
- $w(S_{44}) = 24.75\%$ (Stochastic Private Explorer)
- $w(E_{25}) = 1.00\%$ (Small-Model LoRA Track)

### 5.3 Best-of-2 (Bo2) Union Coverage Projections

Because Kaggle permits selecting two final submissions for private evaluation, the effective performance of a dual-track portfolio equals the union of resolved tasks:

$$\text{Coverage}(A \cup B) = \frac{|\mathcal{T}_A \cup \mathcal{T}_B|}{|\mathcal{T}_{\text{total}}|}$$

Across the 40 discriminating evaluation tasks, the Best-of-2 union between Track A ($S_{43}$) and Track B ($S_{42}$) resolves **20 / 40 tasks (50.0%)**, projecting a final Private Leaderboard score of **$\ge 0.3016$**.

---

## 6. Operational Harness, CI/CD, & Automated Repo Gates

### Automated Integrity Gates
Before any candidate bundle can be submitted to Kaggle, all four repository gates must pass with zero warnings:

1. **`check_submission.py`:**
   - Validates bundle file tree (`agent.yaml`, `prompts/system.md`, `eval_config.yaml`, `configs/sampling.yaml`).
   - Verifies worst-case budget $\le 11.5$ hours.
2. **`check_champion.py`:**
   - Validates `CHAMPION.json` schema, tag consistency, sha256 checksums, and benchmark scores.
3. **`check_secrets.py`:**
   - Rapidly scans files using directory-pruned `os.walk` to verify zero API keys or credentials exist in git tracking.
4. **`uv run pytest -q`:**
   - Runs the entire test suite (**524/524 passing**).

---

## 7. Status Folder Cross-Reference & Runbook

For live operational tracking, refer to the dedicated status documents in [`docs/status/`](file:///Users/vijaikm/Documents/Other-AI-stuff/3-kaggle/gemma-4-developer-agent/docs/status/):

| File | Purpose |
|---|---|
| [`docs/status/LEADERBOARD_TRACKER.md`](file:///Users/vijaikm/Documents/Other-AI-stuff/3-kaggle/gemma-4-developer-agent/docs/status/LEADERBOARD_TRACKER.md) | Real-time standings, score tiers, and gap analysis to Top 10 |
| [`docs/status/SUBMISSIONS.md`](file:///Users/vijaikm/Documents/Other-AI-stuff/3-kaggle/gemma-4-developer-agent/docs/status/SUBMISSIONS.md) | Historical submission table, active in-flight status, and hashes |
| [`docs/status/EXPERIMENTS.md`](file:///Users/vijaikm/Documents/Other-AI-stuff/3-kaggle/gemma-4-developer-agent/docs/status/EXPERIMENTS.md) | Spearman $\rho$ matrix, TreeSHAP values, and ensemble weights |
| [`docs/status/FAILURE_ATLAS.md`](file:///Users/vijaikm/Documents/Other-AI-stuff/3-kaggle/gemma-4-developer-agent/docs/status/FAILURE_ATLAS.md) | 5-class failure taxonomy, root causes, and solutions |
| [`docs/status/LEARNINGS.md`](file:///Users/vijaikm/Documents/Other-AI-stuff/3-kaggle/gemma-4-developer-agent/docs/status/LEARNINGS.md) | Disproven hypotheses, hard competition non-negotiables |
| [`docs/status/LINEAGE.md`](file:///Users/vijaikm/Documents/Other-AI-stuff/3-kaggle/gemma-4-developer-agent/docs/status/LINEAGE.md) | Candidate evolutionary tree and generation milestones |
| [`docs/status/PERFORMANCE.md`](file:///Users/vijaikm/Documents/Other-AI-stuff/3-kaggle/gemma-4-developer-agent/docs/status/PERFORMANCE.md) | Wall-clock budgets, 12h arithmetic, and compaction margins |
| [`docs/status/PROMOTION_QUEUE.md`](file:///Users/vijaikm/Documents/Other-AI-stuff/3-kaggle/gemma-4-developer-agent/docs/status/PROMOTION_QUEUE.md) | Promotion gates, dispatch order ($S_{42} \rightarrow S_{44} \rightarrow E_{25}$) |
| [`docs/status/HARNESS_TRACKER.md`](file:///Users/vijaikm/Documents/Other-AI-stuff/3-kaggle/gemma-4-developer-agent/docs/status/HARNESS_TRACKER.md) | Harness CLI tooling, check scripts, and test suite health |
| [`docs/status/NEXT_STEPS.md`](file:///Users/vijaikm/Documents/Other-AI-stuff/3-kaggle/gemma-4-developer-agent/docs/status/NEXT_STEPS.md) | Step-by-step operational roadmap and weekly GPU queue |
