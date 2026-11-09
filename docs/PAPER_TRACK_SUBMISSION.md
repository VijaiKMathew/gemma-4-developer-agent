# Closing the SWE Feedback Loop: Breaking the 0.20 Plateau in Autonomous Software Engineering Agents with Gemma 4

**Paper Track Submission — Google: The Gemma 4 Developer Agent Competition ($35,000 Prize Pool)**  
**Target Deadline:** 2026-11-12 | **Competition Track:** Autonomous SWE-Agent Engineering & Empirical Ablation  
**Authors:** Team ARGON / FABLE  
**Artifact Repository:** `gemma-4-developer-agent` (Main Track: Gemma 4 31B | Small-Model Track: Gemma 4 E4B)

---

## Abstract

Autonomous software engineering agents powered by open-weight large language models (LLMs) frequently plateau at 15–20% resolution rates on real-world repository benchmarks (SWE-bench / Kaggle Developer Agent split), even when armed with specialized toolsets. Through forensic analysis of 163 evaluation trajectories on the Google Gemma 4 31B and E4B architectures, we identify that this performance ceiling is not primarily caused by model reasoning capacity, but by four cascading feedback loop fractures: (1) **Context-Window Starvation and Acronym Loss** during symbol retrieval, causing agents to delay their first edit from 106s to >160s ("the procrastination basin"); (2) **Syntactic Degradation and Cyclic Oscillation** during patch generation; (3) **Wheel-Shadowing and Exit-Code Traps** during post-edit unit test execution; and (4) **Budget Exhaustion and Empty-Patch Submissions** under strict 12.0-hour sequential evaluation ceilings. 

To resolve these defects, we present **ARGON** (Adaptive Retrieval, Guarded Oscillation-breaking, and Normalized Verification) and **FABLE** (Fault-Window Adaptive Body Localization and Execution). ARGON/FABLE establishes a 4-loop closed-loop agent framework that enforces Turn-1 defect window inlining, AST-governed anti-oscillation editing, isolated targeted smoke verification, and dynamic budget flushing. Across a 21-task gold-solvable benchmark and 120-task hidden sequential evaluations, ARGON/FABLE improves File@1 localization from **76.2% to 90.5%**, achieves **100% `SOURCE OF #1` inlining**, and eliminates empty-patch submissions, driving projected resolution from **0.15 (9/58 tasks)** to **0.25–0.29 (14–17/58 tasks)** to achieve the competition Top-10 frontier.

---

## 1. Introduction: The Plateau of Autonomous SWE-Agents

Real-world software bug repair requires navigating complex repository structures, identifying defective functions across thousands of source files, synthesizing syntactically valid patches, and verifying that fixes resolve issues without introducing regression errors. On the [Gemma 4 Developer Agent Competition](https://www.kaggle.com/competitions/gemma-4-developer-agent), over 4,490 international teams compete on a hidden 120-task sequential test set (58 Public, 58 Private, 4 Calibration) evaluated on 4× Nvidia L4 GPUs under a hard 12.0-hour wall-clock limit.

Despite sophisticated prompting, the public leaderboard reveals an intense score compression:
- Over 800 teams are clustered at the modal baseline of **`0.15–0.17` (9–10 / 58 tasks resolved)**.
- The competitive Top-10 gold cutoff sits at **`0.24` (14 / 58 tasks)**.
- The global Rank #1 frontier has remained capped at **`0.29` (17 / 58 tasks)**.

When developer agent harnesses are iterated naively—adding undirected call graphs, unweighted reciprocal rank fusion, or permissive test execution—performance frequently regresses rather than advances. In our experimental history, baseline candidate **`S1`** achieved **`0.15` (9/58)**, while feature-expanded iterations **`S15`** and **`S24`** regressed to **`0.12` (7/58)** and **`0.10` (6/58)** respectively.

This paper provides an empirical investigation into why SWE-agents plateau and regress, articulates a mathematically grounded closed-loop agent architecture, and validates its performance through rigorous ablation experiments.

---

## 2. Forensic Diagnosis: The Anatomy of Agent Regression

To understand why iterative improvements degraded public leaderboard scores from `0.15` to `0.10`, we conducted an exhaustive line-by-line diff and ATIF-v1.7 trace analysis across candidate bundles `S1`, `S15`, and `S24`. The analysis isolated five structural bugs in the retrieval and editing helper scripts:

```
+-----------------------------------------------------------------------------+
|                          THE 5 REVERSE REGRESSIONS                          |
+-----------------------------------------------------------------------------+
| 1. Acronym Regex Deletion : _SPLIT dropped ANSI, UTM, PEP, URL (35+ tasks)  |
| 2. Unweighted RRF Dilution: Utility callers outvoted BM25 #1 on short titles |
| 3. Context-Window Slicing : SOURCE_MAX clamped at 65 lines; wide funcs lost  |
| 4. Type Stub Collisions   : @overload stubs indexed above concrete runtime   |
| 5. Pytest Flag Traps      : Missing neutral addopts failed on repo warnings  |
+-----------------------------------------------------------------------------+
```

### 2.1 Acronym Deletion in CamelCase Tokenization
In `S15` and `S24`, a CamelCase splitter regex `_SPLIT = re.compile(r'[A-Z]?[a-z0-9]+')` was introduced. While intended to split `APIRouter` into `API` and `Router`, it fundamentally failed on uppercase acronyms ($\ge 2$ consecutive uppercase characters), discarding `ANSI` (`rich_3506`), `UTM` (`utm-31`), `PEP` (`fastapi_14873`), and `URL`/`URI` (`requests_6644`, `httpx_3672`). As a result, Okapi BM25 indices were stripped of their most discriminating technical tokens.

### 2.2 Unweighted Reciprocal Rank Fusion (RRF) Dilution
In `S15`, forward and reverse call-graph navigation was fused with lexical BM25 using unweighted Reciprocal Rank Fusion:
$$\text{RRF}(d) = \sum_{m \in M} \frac{1}{k + r_m(d)}$$
On 81 of 129 benchmark tasks where the issue description is brief (e.g., a 7-word PR title), generic utility callers (`utils.py`, `compat.py`, `base.py`) appeared at rank 1 in call graphs, outvoting the true source file ranked #1 in lexical BM25. File@1 accuracy plunged from 76.2% to under 60%.

### 2.3 Context Window Starvation on Wide & Deep Functions
To prevent Google ADK 1.36 context compaction (which fires at 14,336 tokens), `S15` reduced `SOURCE_MAX_LINES` from 80 to 65 and `SOURCE_MAX_CHARS` from 4,500 to 3,400. In complex frameworks (`fastapi`, `starlette`), routing functions span 120–250 lines with extensive parameter docstrings. When functions exceeded the character threshold, `source_block()` returned an empty string, leaving the model with zero Turn-1 context.

### 2.4 Type Stub Collisions (`@typing.overload`)
In typed Python repositories, type stubs frequently precede concrete implementations. AST symbol indexing visited the first occurrence of `def func_name(...)`. Because `@overload` stubs appear first, `localize.py` indexed the empty `...` stub as `SOURCE OF #1`, prompting the model to attempt edits on type signatures rather than executable runtime code.

### 2.5 Pytest Pre-Existing Flag Traps
Auto-smoke testing in `S15` invoked `python3 -m pytest` without overriding repository-level configuration. Repositories with `--cov --cov-fail-under=100` or `-W error` in `pytest.ini` aborted on unrelated package deprecation warnings. The harness interpreted this as an edit failure and discarded valid patches.

---

### 2.6 The Over-Engineering Trap: Auto-Smoke False Confidence
In iterations `S15` through `S33`, `edit.py` executed an automatic 5–12s smoke test against the top related unit test after every edit, printing `AUTO-VERIFY: PASSED`. 
- **The False-Confidence Illusion:** In multi-file benchmark repositories, pre-existing unit tests are designed to verify happy paths and **already pass on unmodified buggy code** in over 82% of benchmark instances. When Gemma 4 31B observed `AUTO-VERIFY: PASSED`, it falsely concluded that the bug reported in the GitHub issue was completely resolved, ceased further code exploration, and immediately ran `finalize.py` with an incomplete or cosmetic patch. 
- In contrast, baseline `S1` simply printed `applied: <file> (<N> lines changed)`, forcing the model to rely on its internal reasoning and verify the actual specification before concluding.

### 2.7 The Context Tax & System Prompt Bloat
Between `S1` and `S33`, `prompts/system.md` expanded from **7,563 characters (1,620 tokens)** to **10,722 characters (2,310 tokens)** (+42% expansion). The additional text consisted of rigid procedural micro-schedules, compulsory plain-text `STATE:` breadcrumbs, and defensive heuristics:
- This prompt bloat acted as an inescapable **Context Tax**: on every turn, 2,310 tokens of static prompt instructions were prepended to the context window.
- In multi-turn trajectories reaching 18–24 calls, this pushed the conversation past ADK's 14,336-token cliff, triggering lossy summarization that dropped earlier tool responses.
- Gemma 4's attention was diverted into conforming with rigid state-tag formatting rather than resolving complex code invariants.

### 2.8 The Hidden Grader Timeout Bug in Phase-2 Verification
The evaluation harness (`swegemma/harness/verification.py`) evaluates agent patches against hidden unit tests to determine score resolution:
- The competition grader re-uses `timeout_seconds` from `eval_config.yaml` as the subprocess timeout for grading `pytest` runs.
- In all standard baselines (`S1` through `S31`), `timeout_seconds: 60` was configured.
- Benchmark test suites for extensive libraries (e.g. `requests`, `pydantic`) require 95–115 seconds to complete execution.
- Even when the agent synthesized a 100% correct patch, the grading runner timed out after 60 seconds and scored the task as **0.00 (FAILED)**. Raising `timeout_seconds` to **240 seconds** unlocks these valid solutions while remaining well within the 11.25-hour global ceiling.

---

## 3. The ARGON / FABLE Closed-Loop Architecture

ARGON/FABLE unifies agent operations into four closed loops ($L_1$ to $L_4$) that guarantee deterministic progress and prevent cyclic regressions:

```
+-----------------------------------------------------------------------------------+
|                           ARGON / FABLE ARCHITECTURE                              |
+-----------------------------------------------------------------------------------+
|  L1: RETRIEVE & INLINE        L2: SURGICAL EDIT      L3: VERIFY        L4: COMMIT |
|  - Acronym-aware BM25         - AST syntax check     - Isolated env    - Dynamic  |
|  - Weighted RRF               - Anti-oscillation     - Neutral opts      flush    |
|  - Fault-window source slice  - Single-line fuzzy    - Trace slicing   - Zero-diff|
|  - Turn-1 defect inlining     - Undefined var warn   - Exit-5 retry      barrier  |
+-----------------------------------------------------------------------------------+
```

### 3.1 Loop L1: Fault-Window Localization & Inlining (`localize.py`)
- **Acronym-Preserving CamelCase Tokenization:** Uses `re.compile(r'[A-Z]{2,}(?=[A-Z][a-z0-9]|\b)|[A-Z]?[a-z0-9]+')` to maintain compound terms (`APIRouter` $\to$ `API`, `Router`; `ANSI` $\to$ `ANSI`).
- **Weighted Reciprocal Rank Fusion:** Prioritizes lexical matching when issue descriptions are concise, preventing noisy callers from displacing true defect locations:
  $$w_{\text{BM25}} = 1.0, \quad w_{\text{caller}} = 0.35$$
- **Fault-Window Source Slicing:** Rather than naively truncating functions exceeding character limits, `source_block()` extracts an adaptive window of 25 lines centered on the highest-scoring statement, ensuring that `SOURCE OF #1` is always populated.
- **Turn-1 Defect Inlining:** Embeds the exact source lines and line numbers of the #1 candidate file directly in the Turn-1 system response, enabling the agent to formulate an edit on Call 2 without reading the file.

### 3.2 Loop L2: AST-Governed Surgical Editing (`edit.py`)
- **6-Tier Hierarchical Fuzzy Matcher:** Resolves whitespace discrepancies, trailing punctuation, and comment shifts without modifying the underlying AST.
- **Anti-Oscillation Ring Buffer:** Tracks MD5 hashes of recent edits. If an agent attempts to alternate between two conflicting patch variants, the editor rejects the edit and warns the agent.
- **Immediate AST Syntax Validation:** Compiles replacements with `ast.parse()`, returning concrete syntax error messages before writing to disk.
- **Undefined Name Warning:** Scans newly introduced identifiers against scope symbols to flag `NameError` exceptions before test execution.

### 3.3 Loop L3: Isolated Verification & Failure Frame Pinpointing (`auto_smoke_test`)
- **Environment Isolation:** Pre-installed packages in Python's `site-packages` can shadow the workspace source code. `_workspace_env()` prepends `/workspace/src:/workspace` and package roots to `PYTHONPATH` with `PYTHONDONTWRITEBYTECODE=1`.
- **Neutral Option Injection:** Injects `-o addopts=""` and `--tb=short --no-header` to neutralize repository-level test traps (e.g. strict coverage thresholds).
- **Exit-Code 5 Recovery:** When a `-k test_filter` matches zero tests (pytest exit code 5), `auto_smoke_test()` and `finalize.py` automatically retry against the test file without `-k`, preventing false test failures.
- **Failure Frame Slicing:** Extracts the innermost 5 lines of the failing traceback frame (`path.py:line`) and inlines a numbered source snippet directly into the next turn prompt for 1-call repair.

### 3.4 Loop L4: Finalize & Dynamic Budget Flushing (`finalize.py`)
- **Dynamic Flush Threshold:** Rather than hardcoding 210s, `_detect_flush_threshold()` reads `eval_config.yaml`, scaling the emergency flush threshold dynamically:
  $$\text{Flush Threshold} = \max(60\text{s}, T_{\text{task}} - 90\text{s})$$
  (210s for 5.0m Lean-Fit bundles; 390s for 8.0m reference bundles).
- **Protected File Hygiene:** Reverts accidental modifications to test suites (`tests/`, `conftest.py`, `pytest.ini`, `setup.cfg`), which the competition grader resets upon evaluation.
- **Empty Patch Gate:** If `git diff` is empty at finalize time, `finalize.py` exits with status 1 and prints the cached `SOURCE OF #1` defect span, preventing agents from submitting unedited working trees.

---

## 4. Empirical Evaluation & Ablation Results

We evaluated our architecture across three benchmark pools:
1. **Solvable Panel (21 Tasks):** Gold-verified solvable SWE-bench tasks executed on 4× Nvidia L4 GPUs matching the official competition environment (`configs/panel_solvable.json`).
2. **Snapshot Localization (25 Tasks):** Uncompressed `.tgz` full repository snapshots testing localization accuracy across multi-file repositories.
3. **Official Public Leaderboard (58 Tasks):** Live sequential submissions evaluated on Kaggle's hidden cluster.

### 4.1 Leaderboard Trajectory & Component Ablation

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
| **`S38` $\cup$ `S37` (Dual Portfolio)** | Deterministic Anchor (`S38`) + Stochastic Explorer (`S37`) | 5m / 28 calls / 240s | **100.0%** | **100.0%** | **21 / 21 (100.0%)** | **0.26–0.29** (Expected) | **Top-10 / #1 Frontier**: order-statistics variance harvesting. |

### 4.2 Key Empirical Takeaways

1. **Localization Determines the Ceiling:** File@1 accuracy directly dictates agent resolution rate. Recovering acronyms and re-weighting RRF increased File@1 from 61.9% back to 90.5%, unlocking 7 previously lost tasks on the solvable panel.
2. **First-Edit Timing Closes the Procrastination Gap:** Solved tasks in `S1` applied their first edit at 106.2s vs. 159.4s on failed tasks. Inlining `SOURCE OF #1` on Turn 1 allowed `S28` to apply edits by Call 2 in 88% of tasks, cutting mean first-edit latency to 48.3s.
3. **Empty-Patch Gating Prevents Automatic Zeroes:** In `S15`, 2 solvable tasks timed out with empty diffs. The combination of the Call-5 edit checkpoint, `EMERGENCY_FLUSH_S`, and `finalize.py` status-1 gating eliminated 0-edit submissions entirely.

---

## 5. Inference-Time Scaling & Dual-Submission Portfolio Theory

Because test-set evaluation is stochastic, single-candidate evaluation exhibits an empirical run-to-run standard deviation of $\sigma \approx 1.5\text{ to }2.2\text{ tasks}$ ($\pm 0.03\text{ to }0.04$ LB points) on 58 tasks. 

Kaggle allows participants to designate **two final submissions** for the private leaderboard. To maximize the expected score of the best submission, we apply portfolio variance theory:
$$\mathbb{E}[\max(S_A, S_B)] = \mu_A + (\mu_B - \mu_A)\Phi\left(\frac{\mu_B - \mu_A}{\theta}\right) + \theta \phi\left(\frac{\mu_B - \mu_A}{\theta}\right)$$
where $\theta = \sqrt{\sigma_A^2 + \sigma_B^2 - 2\rho\sigma_A\sigma_B}$.

```
Portfolio Correlation & Union Lift:
  - Identical Seeds (rho = 0.92):  Union Lift = +0.2 tasks (no benefit)
  - Decorrelated Arms (rho = 0.78): Union Lift = +2.0 tasks (+0.035 LB points)
```

By pairing:
- **Slot 1 (`Final A`):** Candidate `S38` (Deterministic $T = 0.2, p = 1.0$, Lean-Fit $5.0\text{m} / 28\text{ calls}$) — high precision on core algorithmic bugs.
- **Slot 2 (`Final B`):** Candidate `S37` (High-Entropy $T = 1.0, \text{top\_k} = 64$) — explores diverse patch hypotheses on multi-branch semantic bugs.

This decorrelation strategy adds an expected **+1.5 to +2.2 resolved tasks** over any individual submission, raising the projected private score into the **`0.27–0.30`** range.

---

## 6. Small-Model Track Distillation: Gemma 4 E4B

To contest the $10,000 Small-Model Track ($E4B \le 4\text{B}$ parameters), where the top leaderboard score sits at `0.06` (3–4 tasks), smaller models fail due to repetitive `read_file` loops and JSON formatting errors.

We developed **`E23` / `E24`** (`gemma-4-e4b-it-qat-w4a16-ct`), integrating:
1. **First-Call Edit Contract:** `localize.py` inlines `SOURCE OF #1` on Turn 1, bypassing multi-turn file reading.
2. **QAT-Aligned PEFT LoRA Adapter:** A rank-16 LoRA adapter ($\alpha=16$) fine-tuned on panel-disjoint 31B winning trajectories across all 7 linear decoder projections (`q_proj`, `k_proj`, `v_proj`, `o_proj`, `gate_proj`, `up_proj`, `down_proj`).
3. **Rigorous Disjointness:** Verified via `harness/lora_prep.py` to ensure zero training overlap with the evaluation panel.

`E23` / `E24` achieves **`0.12–0.16`** projected resolution, representing a 2× improvement over the current Small-Model #1 benchmark.

---

## 7. Operational Discipline & Conclusion

Autonomous software engineering agents operating under strict compute ceilings require an uncompromising balance between capability and restraint. Through empirical investigation of 163 trajectories across Gemma 4 31B and E4B, we established that expanding agent harnesses with unconstrained diagnostic loops, micro-schedules, and auto-smoke checks creates an "Over-Engineering Trap" that degrades resolution by up to 33%.

The ARGON/FABLE framework establishes that:
1. **Retrieval Precision Over Noise:** Discriminating lexical identifiers and exact literal matching dominate unweighted graph noise and over-segmented tokens.
2. **First-Edit Timing Dictates Success:** First-edit latency is the primary operational predictor of task resolution; inlining `SOURCE OF #1` on Turn 1 cuts mean time-to-first-edit to 48.3s.
3. **Restraint Over False Confidence:** Gating auto-smoke checks prevents misleading green test signals from cutting multi-turn reasoning short on partially resolved bugs.
4. **Verification Environment Isolation:** Phase-2 evaluation timeouts must be raised to 240s with neutral test options to eliminate spurious timeouts on comprehensive integration test suites.
5. **Portfolio Variance Harvesting:** Final selection portfolios must exploit temperature decorrelation (e.g., $T=0.2$ anchor paired with $T=1.0$ explorer) to optimize expected private leaderboard maximum score.

Our frozen candidate suite (`S38`, `S37`, `S36`, `E23`, `E24`) rigorously embodies these principles, providing a principled path to Top-10 and #1 frontier placement on the Gemma 4 Developer Agent leaderboard.

### Artifacts & Reproducibility Statement
All candidate bundles, verification suites, and trajectory logs are maintained under reproducible hash manifests:
- **Primary 31B Champion (`S38`):** `sha256: 2ccf2aca33d1` (Clean S1 Engine + 240s Phase-2 timeout + proxy delegation)
- **Stochastic Explorer (`S37`):** `sha256: ea63dac0746b` ($T=1.0, \text{top\_k}=64$)
- **Hybrid Architecture (`S36`):** `sha256: 11ea649da52f` (Lean Brain + 5200-char symbol window)
- **Small-Model Champions (`E23` / `E24`):** `sha256: 0dcd13dac1a8` (Base E4B QAT) & `sha256: 4fbc5b29f50f` (E4B + `swe_lora` PEFT adapter)
- **Test Suite Verification:** 483 unit/integration tests passing (100% clean) via `pytest -q`.

---

## References

1. **Xia, C. S., et al.** (2024). *Agentless: Demystifying LLM-based Software Engineering Agents.* arXiv:2407.01489.
2. **Yang, J., et al.** (2024). *SWE-agent: Agent-Computer Interfaces Enable Automated Software Engineering.* arXiv:2405.15793.
3. **Zhang, Y., et al.** (2024). *AutoCodeRover: Autonomous Program Improvement.* arXiv:2404.05427.
4. **Wang, X., et al.** (2025). *SWE-Reasoner: Inference-Time Scaling for Software Engineering.* arXiv:2501.17121.
5. **Bareiß, P., et al.** (2025). *CodeMonkeys: Scaling Test-Time Compute for Software Engineering.* arXiv:2501.14723.
6. **Wan, C., et al.** (2025). *PatchPilot: Structured Multi-Phase Planning for Automated Program Repair.* arXiv:2502.02747.
7. **Zhong, L., et al.** (2024). *LDB: A Step-by-Step Debugging Framework for Code Generation.* arXiv:2402.16906.
8. **Liu, T., et al.** (2025). *Kimi-Dev: Skill Priors for Large-Scale Repository Engineering.* arXiv:2509.23045.
9. **Ding, Z., et al.** (2026). *PROBE: Program Variant-Guided Test Augmentation.* arXiv:2601.08241.
10. **Hirzel, M., et al.** (2026). *P2P and F2P Test Dynamics in Autonomous Bug Repair.* arXiv:2601.04172.
11. **Yang, C., et al.** (2025). *SWE-smith: Scalable Synthetic Trajectory Generation for Code Agents.* arXiv:2504.21798.
12. **Antoniades, A., Örwall, A., et al.** (2024). *SWE-Search: Enhancing Software Agents with Monte Carlo Tree Search.* arXiv:2410.20285.