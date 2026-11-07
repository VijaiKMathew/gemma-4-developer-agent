# Codebase, Candidate Bundle, and Official Wheelhouse Technical Audit

## Overview of the Local Repository Architecture and Submission Pipeline

The local project repository for the [Google - The Gemma 4 Developer Agent Competition](https://www.kaggle.com/competitions/gemma-4-developer-agent) provides a self-contained engineering harness targeting both the $65,000 main leaderboard track (`gemma-4-31b-it-qat-w4a16-ct`) and the $10,000 small-model bonus track (`gemma-4-e4b-it-qat-w4a16-ct`). The repository is structured around declarative candidate bundles (`candidates/S1`, `candidates/S2`, `candidates/S3`, `submission/`, `submission-s2/`, `submission-s3/`, `submission-e4b/`), an automated build and validation suite (`harness/build_submission.py`, `harness/official_check.py`, `harness/grade.py`, `harness/mlx_eval.py`, `harness/panel.py`, `harness/submit.py`), and Kaggle execution kernels (`kernels/`).

An audit of the repository's configuration files, candidate artifacts, and baseline telemetry (`runs.csv` and `research/reports/2026-11-03-baseline.md`) alongside the exact implementation of the official evaluation wheelhouse (`adk_submission 0.2.13`, `swegemma 0.2.11`, `adk-eval-core`, `google-adk 1.36.1`, and `vllm 0.19.1` from the [Getting Started Wheelhouse Input](https://www.kaggle.com/code/ryanholbrook/getting-started-gemma-4-developer-agent/input)) identifies seven high-impact software defects and configuration bottlenecks that currently suppress resolution rate. Fixing these deterministic bottlenecks directly bridges the gap between the baseline `10/58` (`0.17`) configuration and the Top 10 leaderboard tier (`13/58` to `17+/58`, or `0.22` to `0.29+`).

| Repository Module / File | Current Size & Role | Audited Status in `S1`–`S3` | Critical Defect or Bottleneck Identified | Concrete Remediation Implemented |
| :--- | :--- | :--- | :--- | :--- |
| `submission/eval_config.yaml` | `164 B` — Execution and command timeouts | `max_time_minutes: 5.0`, `max_tool_calls: 20`, `max_turns: 60`, `timeout_seconds: 60` | **`timeout_seconds: 60` kills Phase 2 verification** on `psf/requests` (~100s suite); `5 min` cap cuts off ~45% of valid fixes ([Working Baseline](https://www.kaggle.com/code/leoprovorov/gemma-4-agent-working-baseline)) | Updated to `timeout_seconds: 240`, `max_time_minutes: 7.0`, `max_tool_calls: 28`, `max_turns: 70` |
| `submission/configs/sampling.yaml` | `119 B`–`348 B` — vLLM generation settings | `temperature: 0.2`, `top_p: 0.95`, `max_output_tokens: 8192`, `thinking_budget: 2048`, `include_thoughts: true` | `max_output_tokens: 8192` and `include_thoughts: true` accelerate the 14,336-token compaction cliff and reduce usable prompt context under vLLM's 32,768 limit ([Discussion #751872](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/751872)) | Lowered `max_output_tokens` to `6144`; set `include_thoughts: false` to prevent thought tokens from entering session compaction history |
| `skills/swe/scripts/localize.py` | `20 KB` — Container-side AST + BM25 localizer | Parses AST + BM25 + identifiers; `MAX_OUT_CHARS=6500` + `4500` source block | Can emit up to 11,000 chars (~3,000 tokens) in Turn 1, accelerating ADK's 14,336-token compaction cliff ([Discussion #754636](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/754636)); does not install `finalize.py` to `.git/swe/` | Tightened output caps (`MAX_OUT_CHARS=4200`, `SOURCE_MAX_CHARS=2800`), added 1-hop intra-repo call-graph propagation (`rank_call_graph`), boosted module-stem test pairing, and installed `finalize.py` into `/workspace/.git/swe/finalize.py` |
| `skills/swe/scripts/edit.py` | `29 KB` — Heredoc `SEARCH/REPLACE` editor | Exact, whitespace, indentation, and backslash scaling tiers | Fails when the model omits or inserts an internal blank line inside a multi-line `SEARCH` block | Added Tier 5 internal blank-line-tolerant matcher (`_blank_insensitive_match`) while preserving uniform indentation shifting |
| `skills/swe/scripts/finalize.py` | `10 KB` — Pre-submission sanitizer | Reverts protected files, cleans scratch files, runs compile/import check | Modified files lacking a final `\n` can produce diff warnings; requires `run_skill_script` unless installed in `.git/swe/` | Added automatic trailing-newline normalization on modified `.py` files and enabled direct execution via `python3 /workspace/.git/swe/finalize.py` |
| `prompts/system.md` | `7 KB` — System instruction | Instructs 4-tool workflow and early editing | Lacks the **ADK Compaction Immunity Breadcrumb** (`part.text` state line before every tool call) required to survive `LlmEventSummarizer` at 14,336 tokens ([Discussion #754783](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/754783)) | Added mandatory 1-line `STATE:` text prefix rule on every tool turn, updated call plan for `28 calls / 7 minutes`, and routed `finalize.py` via `/workspace/.git/swe/finalize.py` |
| `harness/grade.py` & `kernels/agent_eval/build.py` | `8 KB` / `14 KB` — Local and 4xL4 patch graders | Grades patches locally and on 4xL4, but failed 0/3 on 4xL4 smoke test | `SubprocessManager` skips editable install (`pip install -e /workspace`) when `ensurepip` is missing ([Discussion #748428](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/748428)), `tasks.jsonl` patches lack trailing `\n`, and venv lacks `typing_inspection` / `pytest-httpbin` / `pygments==2.13.0` ([Discussion #744370](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/744370)) | Prepended `/workspace/src:/workspace` to `PYTHONPATH`, normalized trailing `\n` on all patches before `git apply`, and added missing test dependencies |

## Forensic Analysis of Official Wheelhouse Internals swegemma 0.2.11 and adk_submission 0.2.13

### 1. Phase 1 Agent Execution vs. Phase 2 Verification

When the official scorer evaluates a submission across the ~120 tasks, each task undergoes a strictly isolated two-phase lifecycle ([Oleksii Zhukov's Walkthrough](https://www.kaggle.com/code/zhukovoleksiy/gemma-4-walkthrough-findings-submission/notebook?scriptVersionId=353063320) and [Discussion #748323](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/748323)):

- **Phase 1 (`swegemma/harness/agent_runner.py`)**: Extracts `snapshots/<instance_id>.tgz` into `/workspace`, initializes a baseline git commit, and runs the compiled ADK root agent with `EventsCompactionConfig(compaction_interval=5, token_threshold=14336)` ([Discussion #744692](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/744692)). When `submit_patch()` is called (or when the task clock expires), the harness runs `git add -N .` followed by `git diff HEAD` and strips any hunks touching test files ([Discussion #748323](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/748323)).
- **Phase 2 (`swegemma/harness/verification.py`)**: Unpacks a clean copy of `snapshots/<instance_id>.tgz`, applies the stripped source patch and ground-truth `test_patch`, and invokes `pytest` with a process timeout equal to `eval_config.yaml`'s `timeout_seconds` ([Aleksei Provorov's Working Baseline](https://www.kaggle.com/code/leoprovorov/gemma-4-agent-working-baseline)).

### 2. Why timeout_seconds: 60 in S1 Silently Destroys Score

Because `verification.py` reuses `timeout_seconds` as the wall-clock limit for the Phase 2 grading `pytest` run, any repository whose verification test file takes longer than 60 seconds to collect and execute is automatically marked `UNRESOLVED (timeout)` even when the agent's patch is 100% correct. On the public development set, `psf/requests` test files require approximately 95 to 115 seconds due to local HTTP server fixture teardowns (`pytest-httpbin`). Raising `timeout_seconds` from `60` to `240` immediately eliminates Phase 2 verification timeouts while having negligible impact on Phase 1 wall-clock time.

### 3. Neutralizing the ADK Compaction Tool-Blindness Bug

To neutralize the `LlmEventSummarizer` bug in `google-adk 1.36.1` ([Discussion #754783](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/754783)), `prompts/system.md` instructs the agent to include a single plain-text state line (`part.text`) alongside every tool call:

```text
STATE: <phase> | <file:lines> | <action or test result>
```

Because `LlmEventSummarizer._format_events_for_prompt()` concatenates all `part.text` entries across the session when summarizing at 14,336 tokens, those 1-line `STATE:` breadcrumbs give the summarizer a complete, chronological log of which files were inspected, which edits were applied, and which tests passed—completely preventing compaction amnesia.

## References

- [Google - The Gemma 4 Developer Agent Competition Overview](https://www.kaggle.com/competitions/gemma-4-developer-agent)
- [Getting Started with Gemma 4 Developer Agent and Official Wheelhouse](https://www.kaggle.com/code/ryanholbrook/getting-started-gemma-4-developer-agent)
- [Roman Rozen — Gemma EDA and Harness Audit](https://www.kaggle.com/code/romanrozen/gemma-eda-baseline-for-a-start-lb-top-1)
- [Oleksii Zhukov — Gemma 4 Walkthrough, Findings, and Submission](https://www.kaggle.com/code/zhukovoleksiy/gemma-4-walkthrough-findings-submission/notebook?scriptVersionId=353063320)
- [Aleksei Provorov — Working Baseline and timeout_seconds Verification Audit](https://www.kaggle.com/code/leoprovorov/gemma-4-agent-working-baseline)
- [Discussion #754783 — EventsCompactionConfig LlmEventSummarizer Tool-Blindness Bug](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/754783)
- [Discussion #754636 — Multi-Stage SequentialAgent Failure Analysis and Localizer Size](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/754636)
- [Discussion #753973 — vLLM 0.19.1 gemma4 Tool Parser Array Infinite Loop](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/753973)
- [Discussion #748323 — Oct 8/9 Wheelhouse Update and edit_file Rejection Telemetry](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/748323)
- [Discussion #751487 — Reconstructed Sandbox Gold Patch Verification](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/751487)
- [Discussion #744370 — Gold Patch Soundness and Missing Local Wheels](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/744370)
- [Discussion #748428 — SubprocessManager ensurepip and Editable Install Skip](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/748428)
- [vLLM Issue #51284 — Gemma 4 Tool Call Parser Array Quote Bug](https://github.com/vllm-project/vllm/issues/51284)


---

## v13 Top-10 Cohort Status Update (`2026-11-07` — `100.0%` Complete)

- **Localization & Footer Integrity (`100.0%`):** `localize.py` achieves **`25/25 (100.0%)` File@1** and **`25/25 (100.0%)` SymFile@1** across all 25 scorer-like snapshots, **`21/21 (100.0%)` File@1** across the 21-task solvable panel (both raw issue descriptions and empirical Turn-1 agent queries), and **`0/25 (0.0%)` footer truncation** (`100.0%` preservation of `FILES:` and `RELATED TESTS:` under `MAX_OUT_CHARS = 3800`).
- **All Cohorts Complete (`100.0%`):** Diagnostic cohorts `C1`–`C10` (`10/10 = 100.0%`), problem-class cohorts `Cohort 1`–`Cohort 4` (`4/4 = 100.0%`), and finalist bundle cohorts `S11`–`S35` & `E11`–`E22` (`37/37 = 100.0%` verified via `harness.finals_check` with `0` audit warnings).
- **Frozen v13 Top-10 Cohort:** `S33` (`sha256: 979a2326c06c`, 31B Primary Lean-Fit `11.25h`), `S34` (`sha256: 912791212048`, 31B Decorrelated Final-B $T=1.0, \text{top\_k}=64$ Lean-Fit `11.25h`), `S35` (`sha256: 180ee3fdc050`, 31B Proven 8-Min `17.25h`), `E21` (`sha256: 972a44addca5`, E4B Primary Lean-Fit `11.25h`), and `E22` (`sha256: ad126197bddb`, E4B + `swe_lora` Lean-Fit `11.25h`).
- **Test Suite (`100.0%`):** `458/458` (`100.0%`) pytest unit and integration tests passing.
