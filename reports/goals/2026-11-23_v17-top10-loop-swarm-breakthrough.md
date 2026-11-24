# v17 Top-10 Public & Private Leaderboard Breakthrough: Full Codebase Forensic Audit, Loop Engineering & Dual-Track Swarm Execution

**Date:** 2026-11-23  
**Competition:** [Google – The Gemma 4 Developer Agent Competition](https://www.kaggle.com/competitions/gemma-4-developer-agent) (Deadline: 2026-12-02)  
**Worktree / Branch:** `feat/v17-top10-loop-swarm` → merged to `main`  
**Track A (Public Top-10 Precision Anchor):** `S52` (`5.0m / 28 calls / 80 turns / 240s`, `T=0.2`, `thinking_budget=2048`, `11.25h <= 11.5h` instant-dispatch)  
**Track B (Private Top-10 / 0.22+ Orthogonal Deep-Reasoning Explorer):** `S51` (`6.5m / 28 calls / 80 turns / 240s`, `T=0.7`, `thinking_budget=4096`, panel-gated partner)

---

## 1. Empirical Reality Check: Why `S15`–`S48` Plateaued at `0.10–0.13`

A forensic audit of `runs.csv`, `CHAMPION.json`, `results/kaggle_eval_S1`, `results/kaggle_eval_S49`, and live November 2026 competition studies reveals why every submission after `S1` (`0.15`, 9/58) landed in `0.10–0.13` while the current [Kaggle Leaderboard](https://www.kaggle.com/competitions/gemma-4-developer-agent/leaderboard) has Top 16 at **`0.24`** (`14/58`), Ranks 17–49+ at **`0.22`** (`13/58`), and Bronze at **`0.20`** (`12/58`):

### 1.1 Exact 21-Task Trace Diff: `S1` (`16/21`) vs. `S49` (`18/21`, `8.49h` projected on 4xL4)

| Task ID | `S1` Resolved | `S1` Time / Calls / Patch | `S49` Resolved | `S49` Time / Calls / Patch | Delta & Forensic Root Cause |
| :--- | :---: | :--- | :---: | :--- | :--- |
| `fastapi_14873` | False | 304.5s / 20 / 0 B | **True** | 240.5s / 23 / 1,679 B | **GAIN** — extra call headroom + compaction-safe localize |
| `rich_3676` | False | 299.8s / 20 / 1,134 B | **True** | 224.3s / 26 / 1,245 B | **GAIN** — collection type fidelity (`__notes__` `list[str]`) |
| `rich_4077` | False | 197.2s / 15 / 402 B | **True** | 262.3s / 22 / 651 B | **GAIN** — proxy delegation (`isatty`/`fileno`/`flush`/`seek`) |
| `fastapi_14616` | **True** | 217.3s / 20 / 1,170 B | **False** | 369.6s / 26 / 2,087 B | **LOSS (Smoking Gun #1):** Patch contained **only** untracked scratch script `check_field.py` and 0 source edits |
| `rich_3506` | False | 302.0s / 5 / 0 B | False | 363.1s / 16 / 0 B | **BOTH_FAIL (Smoking Gun #2):** Timed out at 6.0m with 0 patch bytes after 16 read/explore calls |
| `rich_3521` | False | 301.9s / 18 / 0 B | False | 362.7s / 12 / 0 B | **BOTH_FAIL (Smoking Gun #2):** Timed out at 6.0m with 0 patch bytes after 12 read/explore calls |
| `fastapi_11194`, `fastapi_9555`, `rich_3043`, `rich_3676` | True/False | — | **True** | **26 / 26 calls** | **4 of 18 solved tasks hit the 26-call ceiling** (proving `S48`'s 24-call cap clipped solvable trajectories) |

### 1.2 Five External November 2026 Findings That Govern `0.22–0.24+`
1. **The 150-Line `read_file` Horizon & Zero Second-Edit Recovery (`0/10`):** Agents open a gold target file in `84.1%` (37/44) of runs but resolve only `15.9%` (7/44) because `read_file` truncates at 150 lines, hiding companion edit sites, and `0/10` episodes recover after a failed first edit ([From Local Validation to Live Evaluation](https://www.kaggle.com/competitions/gemma-4-developer-agent-paper/writeups/from-local-validation-to-live-evaluation)).
2. **ADK 1.36 Compaction Amnesia at 14,336 Tokens:** `LlmEventSummarizer` drops all `function_call` and `function_response` parts when compaction triggers, causing `53/83` repeated tool calls ([Kaggle Discussion #754783](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/754783), [arXiv:2611.19359](https://arxiv.org/html/2611.19359v1)). Stripping pytest runner boilerplate saves `30.6%` tokens ([Kaggle Discussion #751104](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/751104)).
3. **Outdated-Test Regression Trap (1 in 10 Issues):** Across 32 public models, `71%` of failing patches pass every existing test, and on 1 in 10 issues the correct fix breaks an outdated test—causing Gemma 4 31B to **undo its own correct patch 12/13 times** when told to keep existing tests green ([Sugam Panthi, Nov 22 2026](https://spanthi.com/blog/gemma-4-wrong-fixes/)).
4. **Why 31B LoRA Hurts on Kaggle 4xL4 (Skip 31B LoRA SFT):** Unmerged LoRA on W4A16 at `batch_size=1` exits the fused 4-bit kernel path, cutting episode throughput **27%–45%** (`+90.5s/task`, `p=0.006`), and across three independent studies no small-data LoRA/DPO adapter beat pure base 31B/12B/E4B on unseen repos ([From Local Validation to Live Evaluation](https://www.kaggle.com/competitions/gemma-4-developer-agent-paper/writeups/from-local-validation-to-live-evaluation), [Japan Open Data Lab](https://zenn.dev/jpopendata/articles/7c88a2eeb44c4e?locale=en), [AEVELABS](https://huggingface.co/AEVELABS/slower-longer-never-stopping-gemma4-lora)).
5. **Leaderboard Noise & Queue Reality:** Single-run SD is ~2 tasks on 58 tasks (byte-identical resubmissions have swung `0.12 → 0.17`) ([ResearchForge](https://www.researchforgehq.com/blog/kaggle-leaderboard-noise), [Kaggle Discussion #753524](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/753524)), and submission turnaround is currently **20–24 hours** ([Kaggle Discussion #760471](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/760471)).

---

## 2. Implemented v17 Codebase & Loop-Engineering Fixes

All fixes were implemented in `submission/`, synced across all 4 sibling variants (`submission-e4b`, `submission-s2`, `submission-s3`, `submission-s5`), and packaged into frozen bundles `S52` and `S51`:

1. **Scratch-File Creation Guard (`submission/skills/swe/scripts/edit.py`):**
   - Added `SCRATCH` regex parity with `finalize.py` and hard-blocked creating new untracked scratch scripts (`check_*.py`, `repro*.py`, `debug*.py`, `poc*.py`, `tmp/*`, `*_verify.py`, `*_bug.py`) inside `/workspace`.
   - Eliminates `fastapi_14616`-class failures where `submit_patch` (`git add -N .`) submits only a scratch script on timeout. Legitimate new package modules remain allowed.
2. **Pytest Traceback Compression & Outdated-Test Notice (`submission/skills/swe/scripts/edit.py`):**
   - Added `compress_traceback()` stripping `_pytest/`/`pluggy/` runner frames and session headers while preserving `File "..."`, `E   ...`, and `FAILED ...` lines (~30% token reduction to stay below ADK 1.36's 14,336-token compaction cliff).
   - Appended an explicit outdated-test safeguard on smoke failure so Gemma 4 31B does not undo valid spec-change patches.
3. **150-Line Horizon Companion-Site Map & Compaction-Resilient Action Recap (`localize.py`, `edit.py`, `finalize.py`):**
   - Added `companion_sites_line()` to `localize.py` to emit `COMPANION SITES (>100L from #1): ...` in the footer whenever the top-ranked file has distant matching symbols, breaking the 150-line `read_file` horizon.
   - Added `.git/swe/traces/recap.txt` logging across `localize.py` and `edit.py`, surfaced via `[RECAP: ...]` in `edit.py` telemetry (`script_calls >= 4`) and `finalize.py` empty-patch recovery so the agent retains state even if ADK 1.36 compacts history.
4. **Universal v17 System Prompt (`submission/prompts/system.md`, `3,914 B`, zero backticks):**
   - Added the **Outdated-test rule**, **Hard No-Scratch rule**, **COMPANION SITES** workflow, and **Call-6 First-Edit / Call-20 Finalize** discipline while remaining strictly `<= 4,000 B` with zero local overfit.
5. **28-Call Headroom (`submission/eval_config.yaml`):**
   - Raised `max_tool_calls: 24 → 28` and `max_turns: 72 → 80` while keeping `max_time_minutes: 5.0` (`11.25h <= 11.5h` instant-dispatch gate) and `timeout_seconds: 240`, removing the 24/26-call ceiling observed on 4/18 solved `S49` tasks.
6. **Upgraded Loop Engineering & 5-Agent Swarm Command (`harness/loop_engineering.py`, `harness/swarm_command.py`):**
   - Added `v17_horizon_scratch_traceback_recap` check in `harness/loop_engineering.py`.
   - Added `run_v17_top10_swarm()` (`--mode v17` default) with calibrated sensitivity analysis across `p_solve ∈ {0.15, 0.20, 0.24, 0.26}` and Best-of-2 portfolio union math.

---

## 3. Dual-Track Submission Strategy (Nov 23 – Dec 2, 2026)

Because Kaggle allows **2 final selected submissions** and single-run SD is ~2 tasks on 58 tasks, maximizing both Public Top-10 (`>= 0.24`) and Private Top-10 / Top-100 (`>= 0.22`) requires two **genuinely orthogonal, pure fused-W4A16 31B** bundles:

| Track | Tag | Budget & Wall Gate | Decoding & Thinking | Role & Dispatch Order |
| :--- | :---: | :--- | :--- | :--- |
| **Track A (Public Top-10 Anchor)** | **`S52`** | `5.0m / 28 calls / 80 turns / 240s` (`11.25h <= 11.5h`) | `T=0.2, top_p=0.95, out=8192, think=2048` | **Submit immediately today** (clears instant-dispatch gate; zero LoRA overhead; all v17 fixes). |
| **Track B (Private Top-10 / 0.22+ Explorer)** | **`S51`** | `6.5m / 28 calls / 80 turns / 240s` (`14.25h` worst-case; panel-gated) | `T=0.7, top_p=0.95, out=8192, think=4096` | **Run 4xL4 21-task solvable panel first** (`eval_candidate --tag S51 --panel solvable --n 21 --push`), confirm projected wall `<= 11.0h`, then dispatch as Final Slot #2. |
| **Staged Backup (Already Panel-Cleared)** | **`S49`** | `6.0m / 26 calls / 78 turns / 240s` (`8.49h` measured on 4xL4) | `T=0.6, top_p=0.95, out=8192, think=2048` | Already verified at **18/21 (85.7%)** on 4xL4; fallback Slot #2 if GPU quota or queue timing tightens. |

### Exact Next Execution Commands (Bundled, Zero Wasted GPU Quota)
1. **Dispatch Track A (`S52`) immediately** (uses 0 personal GPU quota; instant-dispatch `11.25h` gate cleared):
   ```bash
   uv run python -m harness.submit --tag S52 --hypothesis "v17 Track A Precision Anchor: 28 calls, scratch-guard, companion-sites, traceback compression, outdated-test rule"
   ```
2. **Gate Track B (`S51`) on 4xL4** (1 single bundled 4xL4 evaluation run):
   ```bash
   uv run python -m harness.eval_candidate --tag S51 --panel solvable --n 21 --push
   ```
3. **Dispatch Track B (`S51`) once 4xL4 panel confirms `<= 11.0h` and `S52` clears the 20–24h queue** (or submit panel-cleared `S49` if `S51` exceeds `11.0h`), then select the two highest-performing orthogonal runs (`S52` + `S51`/`S49`) as your 2 Final Private LB submissions before **Dec 2, 2026 23:59 UTC**.
