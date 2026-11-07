# Local Cross-Validation, Gold-Patch Solvability Filter, and Top-10 Execution Roadmap

## Reconciling the 52/129 vs. 127/129 Local Gold-Patch Verification Gap

In `research/reports/2026-11-03-baseline.md`, the 3-task 4xL4 smoke test (`fastapi_13207`, `requests_7315`, `requests_7427`) produced `0/3` resolved for both candidate `S1` and the ground-truth reference (`gold`) patches because `fastapi` failed on a missing `inline_snapshot` module and `requests` failed on unrelated test-runner errors.

Community audits across all 129 public tasks in [tasks.jsonl](https://www.kaggle.com/competitions/gemma-4-developer-agent/data?select=tasks.jsonl) documented by Zbigniew Kirchner in [Discussion #751487](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/751487) and [Discussion #744370](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/744370) prove that in a plain Kaggle notebook (`sandbox='subprocess'`), only **52 / 129 (40.3%)** gold patches pass, whereas in the reconstructed scorer environment (`Dockerfile.sandbox` / repaired venv), **127 / 129 (98.4%)** gold patches pass cleanly (and host Ryan Holbrook confirmed in [Discussion #744370](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/744370) that **100%** of hidden evaluation tasks pass their gold patches in the official scorer).

| Repository | Total Public Tasks | Unpatched Subprocess Gold Pass | Repaired Venv / Scorer Gold Pass | Exact Fix Implemented in `harness/grade.py` and `kernels/agent_eval/build.py` |
| :--- | :--- | :--- | :--- | :--- |
| **`fastapi/fastapi`** | 67 | 10 / 67 (14.9%) | **66 / 67 (98.5%)** | Added `typing-inspection`, `inline-snapshot`, `dirty-equals`, `sqlalchemy`, `aiosqlite`, `python-multipart` to `harness/grade.py` ([Discussion #744370](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/744370)). |
| **`Textualize/rich`** | 48 | 39 / 48 (81.3%) | **47 / 48 (97.9%)** | Added `pygments==2.13.0` to `harness/grade.py` for ANSI syntax-highlighting snapshot tests ([Discussion #751487](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/751487)). |
| **`psf/requests`** | 13 | 3 / 13 (23.1%) | **13 / 13 (100.0%)** | Prepended `/workspace/src` to `PYTHONPATH` when `src/` exists (fixing skipped `pip install -e /workspace` in `SubprocessManager`; [Discussion #748428](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/748428)), added `pytest-httpbin`, and set `timeout_seconds: 240` ([Working Baseline](https://www.kaggle.com/code/leoprovorov/gemma-4-agent-working-baseline)). |
| **`encode/httpx`** | 1 | 0 / 1 (0.0%) | **1 / 1 (100.0%)** | Set `PYTHONPATH="/workspace/src:/workspace"` and installed `anyio`, `trio`, `trustme`, and `uvicorn` ([Discussion #744370](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/744370)). |
| **All Public Tasks** | **129** | **52 / 129 (40.3%)** | **127 / 129 (98.4%)** | Normalized trailing `\n` on both `patch` and `test_patch` before `git apply` in `harness/grade.py` and `kernels/agent_eval/build.py` ([Walkthrough Findings](https://www.kaggle.com/code/zhukovoleksiy/gemma-4-walkthrough-findings-submission/notebook?scriptVersionId=353063320)). |

## Statistical Promotion Protocol and Discriminating Panel Design

As recorded in `AGENTS.md` and confirmed by [Dariush Afshar's Public Config Draws](https://www.kaggle.com/dariushafshar/gemma-4-agent-public-config-draws), public leaderboard evaluations exhibit a single-draw standard deviation of $\sigma_{\text{pub}} \approx 1.5\text{ to }2.2$ tasks ($\pm 0.026\text{ to }0.038$ LB points) on the 58-task public split.

When comparing a candidate configuration $C_1$ against baseline $C_0$ over $R = 3$ paired evaluation seeds on the 52-task panel (`40` discriminating + `10` always-resolved + `2` anchor controls), compute the paired per-task difference $d_i = \bar{y}_{i, 1} - \bar{y}_{i, 0}$. Promote $C_1$ if and only if:
1. **Mean Gain**: $\Delta = \sum_{i=1}^{52} d_i \ge +1.0$ resolved tasks on the panel.
2. **Paired Confidence Interval**: The 90% paired t-confidence interval $\Delta \pm 1.675 \times \sqrt{52 \cdot s_d^2}$ excludes zero.
3. **Wall-Clock Budget Gate**: Worst-case or measured 4xL4 runtime fits within the proven 12-hour scorer envelope (`max_time_minutes <= 8.0`, `max_tool_calls <= 28`, `max_turns <= 80`, `timeout_seconds <= 240`).

## Concrete Day-by-Day Execution Checklist

| Window | Milestone | Exact Files Modified or Created | Verification & Submission Action |
| :--- | :--- | :--- | :--- |
| **Days 1–2 (`Nov 3–4`)** | **Build & Validate `S4` (`31B` Top-10 Upgrade)** | Updated `eval_config.yaml` (`timeout_seconds: 240`, `max_time_minutes: 7.0`, `max_tool_calls: 28`, `max_turns: 70`), `sampling.yaml` (`max_output_tokens: 6144`, `include_thoughts: false`), `system.md` (`STATE:` compaction-immunity breadcrumb + `/workspace/.git/swe/finalize.py`), `localize.py` (1-hop call graph + module-stem test pairing + `finalize.py` install), `edit.py` (Tier 5 blank-line tolerant matcher), and `finalize.py` (trailing newline normalization). | Run `uv run pytest -q` and `uv run python -m harness.build_submission --tag S4`; submit `S4` once `S1` completes. |
| **Days 3–5 (`Nov 5–7`)** | **Run Repaired 4xL4 Gold & Discriminating Panel** | Repaired `harness/grade.py` and `kernels/agent_eval/build.py` (`PYTHONPATH` `/workspace/src:/workspace`, trailing `\n` normalization, missing test wheels). | Run `--gold-only` across the 40 discriminating tasks to confirm 98%+ gold solvability, then evaluate `S4` on the 4xL4 kernel. |
| **Days 6–14 (`Nov 8–16`)** | **Prepare Paper Track & Train Rank-8 QAT W4A16 LoRA (`S5-lora`)** | Curate 1,200 verified 6–10 turn `<|channel>thought` + `STATE:` trajectories from [SWE-Gym](https://github.com/SWE-Gym/SWE-Gym) and [R2E-Gym](https://github.com/R2E-Gym/R2E-Gym); train `r=8, alpha=8` LoRA on `language_model.model.layers.*`. | Submit [Paper Track](https://www.kaggle.com/competitions/gemma-4-developer-agent-paper) by Nov 12; validate and submit `S5-lora` (targeting `0.27–0.31+`). |
| **Days 15–29 (`Nov 17–Dec 2`)** | **Evaluate `submission-e4b` Bonus Track & Lock Final 2 Submissions** | Upgraded `submission-e4b` with the same `S4` skill/prompt stack + `r=16` E4B LoRA. | Claim top spot on the [Small-Model Leaderboard](https://www.kaggle.com/code/ryanholbrook/gemma-4-developer-agent-small-model-leaderboard) and select the two highest-EV decorrelated final submissions before December 2, 2026. |

## References

- [Google - The Gemma 4 Developer Agent Competition Overview](https://www.kaggle.com/competitions/gemma-4-developer-agent)
- [Google - The Gemma 4 Developer Agent Paper Track](https://www.kaggle.com/competitions/gemma-4-developer-agent-paper)
- [Ryan Holbrook — Official Small-Model Track Leaderboard](https://www.kaggle.com/code/ryanholbrook/gemma-4-developer-agent-small-model-leaderboard)
- [Dariush Afshar — Gemma 4 Agent Public Config Draws](https://www.kaggle.com/dariushafshar/gemma-4-agent-public-config-draws)
- [Aleksei Provorov — Working Baseline and timeout_seconds Verification Analysis](https://www.kaggle.com/code/leoprovorov/gemma-4-agent-working-baseline)
- [Oleksii Zhukov — Gemma 4 Walkthrough and Patch Newline Quirk](https://www.kaggle.com/code/zhukovoleksiy/gemma-4-walkthrough-findings-submission/notebook?scriptVersionId=353063320)
- [Zbigniew Kirchner — Gemma 4 Agent Local Eval Pythons](https://www.kaggle.com/datasets/zbigniewkirchner/gemma-4-agent-local-eval-pythons)
- [Discussion #751487 — Reconstructed Docker Sandbox Gold Patch Verification](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/751487)
- [Discussion #748428 — SubprocessManager ensurepip and Editable Install Skip](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/748428)
- [Discussion #744370 — Gold Patch Soundness and Missing Local Dependency Wheels](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/744370)
- [SWE-Gym — Environment for Training Software Engineering Agents](https://github.com/SWE-Gym/SWE-Gym)
- [R2E-Gym — Procedural Environments and Hybrid Verifiers for Scaling Open-Weights SWE Agents](https://github.com/R2E-Gym/R2E-Gym)


---

## v13 Top-10 Cohort Status Update (`2026-11-07` — `100.0%` Complete)

- **Localization & Footer Integrity (`100.0%`):** `localize.py` achieves **`25/25 (100.0%)` File@1** and **`25/25 (100.0%)` SymFile@1** across all 25 scorer-like snapshots, **`21/21 (100.0%)` File@1** across the 21-task solvable panel (both raw issue descriptions and empirical Turn-1 agent queries), and **`0/25 (0.0%)` footer truncation** (`100.0%` preservation of `FILES:` and `RELATED TESTS:` under `MAX_OUT_CHARS = 3800`).
- **All Cohorts Complete (`100.0%`):** Diagnostic cohorts `C1`–`C10` (`10/10 = 100.0%`), problem-class cohorts `Cohort 1`–`Cohort 4` (`4/4 = 100.0%`), and finalist bundle cohorts `S11`–`S35` & `E11`–`E22` (`37/37 = 100.0%` verified via `harness.finals_check` with `0` audit warnings).
- **Frozen v13 Top-10 Cohort:** `S33` (`sha256: 979a2326c06c`, 31B Primary Lean-Fit `11.25h`), `S34` (`sha256: 912791212048`, 31B Decorrelated Final-B $T=1.0, \text{top\_k}=64$ Lean-Fit `11.25h`), `S35` (`sha256: 180ee3fdc050`, 31B Proven 8-Min `17.25h`), `E21` (`sha256: 972a44addca5`, E4B Primary Lean-Fit `11.25h`), and `E22` (`sha256: ad126197bddb`, E4B + `swe_lora` Lean-Fit `11.25h`).
- **Test Suite (`100.0%`):** `458/458` (`100.0%`) pytest unit and integration tests passing.
