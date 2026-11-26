# Gemma 4 Developer Agent — Top-50 Leaderboard Roadmap & Final 5-Day Execution Plan

**Competition:** [Google — The Gemma 4 Developer Agent Competition](https://www.kaggle.com/competitions/gemma-4-developer-agent) (Featured Code Competition, $75,000 Prize Pool + $10,000 Small-Model Bonus)  
**Final Submission Deadline:** December 2, 2026 at 23:59:00 UTC (**5–6 Days Remaining**; ~5 remaining daily submission slots at ~20–24h scorer turnaround)  
**Last Updated:** November 27, 2026 (`main` @ `b431c28`)  
**Current Certified Score:** **`0.18`** (`11/58` public tasks, Candidate `S49`, `ref 58762101`, COMPLETE)  
**In-Flight Submission:** Candidate **`S54`** (`ref 58932233`, SHA `9a8904014c01`, dispatched `2026-11-26 06:47`, `PENDING`)  
**Primary Goal:** Break into **Top 50** (and push for **Top 10 / Gold**) on both Public and Private Leaderboards (`>= 0.24` / `14+/58` tasks) via targeted v20 inner-loop defect fixes and a structurally decorrelated Best-of-2 portfolio.

---

## 1. Live Leaderboard Reality & Exact Top-50 Thresholds (Nov 27, 2026)

### 1.1 The Top-50 Tie-Breaking Wall
Per the live [Kaggle Leaderboard](https://www.kaggle.com/competitions/gemma-4-developer-agent/leaderboard) and [Competition Rules (§7b)](https://www.kaggle.com/competitions/gemma-4-developer-agent/rules):

- **Ranks #1 – #18:** Tied at **`0.24`** (`14/58` public tasks resolved).
- **Ranks #19 – #49+:** Tied at **`0.22`** (`13/58` public tasks resolved).
- **Current Certified Score (`S49`):** **`0.18`** (`11/58` public tasks resolved).
- **Tie-Breaking Rule (§7b):** *"In the event of a tie, the Submission that was entered first to the Competition will be the winner."*

**Strategic Implication for Top 50:**
1. **Public LB Top 50 now requires `0.24` (`14/58`, +3 tasks above `S49`):** Because 49+ teams already hold `>= 0.22`, merely tying `0.22` between Nov 27 and Dec 2 will rank *outside* the Public Top 50 due to timestamp tie-breaking.
2. **Private LB Top 50 requires genuine `p >= 0.22–0.24` + decorrelated Best-of-2:** With 6,000+ teams and single-run scorer noise of `sigma ~ 1.5–2.0 tasks` (`+/-0.03` per [Kaggle Discussion #753524](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/753524), [Discussion #761254](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/761254), and [arXiv:2611.16485v1](https://arxiv.org/html/2611.16485v1)), Private LB shakeup will drop lucky `0.22` public-notebook draws. A true `p = 0.241` (`14/58`) agent paired with a decorrelated Track B (`rho ~ 0.58`) yields an expected Private Best-of-2 of **`0.262` (`15.2/58`)**, with **`>90%` probability of `>= 0.22`** and **`~76%` probability of `>= 0.24`**.

```text
Live Public Leaderboard Distribution (58 Public Tasks, 1 task = 0.01724):
Score 0.24  ─── Ranks #1 to #18  [14/58 tasks]  <-- Required to clear Top-50 tie block on Public LB
Score 0.22  ─── Ranks #19 to #49+ [13/58 tasks] <-- Saturated tie block (early-entry tie-break)
Score 0.18  ─── Current S49      [11/58 tasks]  <-- Certified floor (+0.06 jump over S48)
Score 0.15  ─── Baseline S1      [ 9/58 tasks]
```

### 1.2 Corpus & Bottleneck Reality
From our 129-task audit of [`data/raw/tasks.jsonl`](file:///Users/vijaikm/Documents/Other-AI-stuff/3-kaggle/gemma-4-developer-agent/data/raw/tasks.jsonl) and the 114-task sound panel:
- **70.5% (91/129)** of tasks are single-file edits; median gold patch is **12 lines** (`p25 = 4`, `p75 = 44`).
- **90.7% (117/129)** contain **no runnable code snippet or traceback**; **42.6% (55/129)** are short issues (`< 300` chars).
- **29.5% (38/129)** require coordinated edits across **2–3 coupled files** (e.g., `models.py` + `_types.py`, `traceback.py` + `default_styles.py`, `dependencies/utils.py` + `params.py`).
- **The 3-task gap (`0.18 -> 0.24`) lives inside the 40-task discriminating cohort** (median 6 lines, 35/40 single-file) plus the 23 short `<= 15`-line tasks in the "never solved" cohort where agents timed out before editing or lost context to ADK 1.36.1's 14,336-token compaction cliff.
- **Why pure fused-W4A16 31B beats unmerged 31B LoRA in the final 5 days:** On 4x L4 GPUs, pure 31B decodes at `38.1 tok/s` ([arXiv:2611.16485v1](https://arxiv.org/html/2611.16485v1)), while unmerged W4A16 PEFT LoRA at `batch_size=1` drops throughput by 27%–45% (`+90.5s/task`), triggering 5m/12h timeouts. Keep 31B pure base for Top-50 Tracks A & B.

---

## 2. Codebase Gap Audit (`main` @ `b431c28`): What `S54` Fixed vs. What Is Still Open

Candidate `S54` (currently `PENDING` on Kaggle, `ref 58932233`) already shipped three high-value upgrades: Call-2 Instant Edit / Zero Synthetic Repro (`system.md:19-21`), atomic untracked scratch-file pruning (`edit.py:89-111`), and fast finalize cadence (`system.md:41`).

However, direct inspection of `main` (`b431c28`) confirms **9 high-leverage defects remain open** and represent the cleanest, fastest path from `0.18` to `0.24+` (Top 50 / Top 10):

| ID | Priority | Verified File & Line(s) | Status on `main` (`b431c28`) | Exact Gap & Top-50 Impact | Required Fix (Target: `S55` / `S56`) |
| :--- | :---: | :--- | :---: | :--- | :--- |
| **F-01** | **P0** | `submission/skills/swe/scripts/edit.py:517,556`<br>`submission/prompts/system.md:36` | **OPEN** | `auto_smoke_test()` (which calls `compress_traceback()` and `extract_failure_frame()`) is gated behind unset `SWE_ENABLE_AUTO_SMOKE == "1"`. `system.md:36` still runs raw `pytest ... \| tail -25`, so ~30% traceback compression and 5-line failure-frame pinpointing are **100% dead code on Kaggle**. | Install `/workspace/.git/swe/test_run.py` in `localize.py:install_editor()`. Route Phase 3 Step 9 through `python3 /workspace/.git/swe/test_run.py <file> -k <kw>` so every test run gets `-o addopts=`, `compress_traceback()`, `extract_failure_frame()`, Outdated-Test Guard, and `[RECAP]`. |
| **F-05** | **P0** | `submission/skills/swe/scripts/localize.py:479`<br>`submission/prompts/system.md:38` | **OPEN** | `system.md:38` already tells the model to check `CROSS-FILE COMPANIONS`, but `companion_sites_line()` filters strictly on `s.path == primary.path`. Agent is blind to 2–3 file coupled edits (29.5% of corpus). | Emit both `COMPANION SITES (>100L same-file)` and `CROSS-FILE COMPANIONS` (top-2 non-primary-file symbols from `top[1:8]` via call-graph/sibling edges). |
| **F-07** | **P0** | `submission/skills/swe/scripts/edit.py`<br>`localize.py` / `test_run.py` | **OPEN** | S49 lost `rich_3506` (`16c, 363s, 0B`) and `rich_3521` (`12c, 363s, 0B`) to zero-edit timeouts. No runtime alarm enforces the prompt's Call-4 edit deadline. | Inject deterministic `[NO EDIT YET: elapsed>=120s, patch=0B — apply best-hypothesis edit via edit.py on NEXT call]` banner whenever `git diff --quiet` is empty past 120s. |
| **F-08** | **P0** | `configs/submission_portfolio.json`<br>`CHAMPION.json` | **OPEN** | Track A (`S54`: `T=0.6, think=2048, 5.0m`) and Track B (`S49`: `T=0.6, think=2048, 6.0m`) share identical temperature and thinking depth (`rho ~ 0.80+`), wasting Kaggle's 2nd Private LB slot. | Build & 4xL4 panel-gate **`S56` (Track B Orthogonal Deep Generalizer)**: `T=0.4, think=3072, 6.0m/28c/240s`, Direct-to-Edit + 2-Pass Spec-Diff Audit (`rho ~ 0.55–0.60`, projected `<= 10.5h`). |
| **F-04** | **P1** | `submission/skills/swe/scripts/edit.py:133` | **OPEN** | `_telemetry()` only counts script calls and triggers `[RECAP]` at `calls >= 4` (around agent Turn 10–15), *after* ADK 1.36.1's 14,336-token compaction cliff wipes tool history. | Trigger `[RECAP]` whenever `calls >= 2` OR `elapsed >= 90s` (~70 tokens), persisting `git diff --stat` + last `test_run.py` status into `recap.txt`. |
| **F-11** | **P1** | `submission/prompts/system.md:33` | **OPEN** | Prompt contains `list[str]` and omits a rule stripping `[ ]` from `run_skill_script` `args` (`vllm 0.19.1` tool-parser hang hazard on issues with type hints like `Json[list[str]]`). | Replace `list[str]` with `list of strings` and add 1-line rule under `TOOL CALLING`: `Strip square brackets from run_skill_script args.` |
| **F-12** | **P1** | `submission/skills/swe/scripts/localize.py:601-609` | **OPEN** | `_render_sym_source()` slices 65 lines from `body_start` whenever no quoted literal matches, missing defects in the bottom half of 90+ line functions. | Center the 65-line `SOURCE OF #1` slice on the highest-scoring `extract_identifiers(query)` line when no quoted literal matches. |
| **F-02** | **P2** | `harness/variance_audit.py:53-68` | **OPEN** | Computes task-level oracle union `p1 + p2 - joint` (3.2x overestimate) instead of submission-level `E[max(S_A, S_B)]`. | Replace with exact correlated bivariate Binomial(`58`, `p`) Monte Carlo for `E[max(S_A, S_B)]`, `P(>= 0.22)`, and `P(>= 0.24)`. |
| **F-03** | **P2** | `check_submission.py:55-64` | **OPEN** | Reads top-level `cfg.get("max_time_minutes", 5.0)` instead of `evaluation.max_time_minutes`, and checks `> 17.5h` instead of `11.5h` — silent budget-gate bypass. | Parse `cfg.get("evaluation", cfg).get("max_time_minutes")`; enforce `<= 11.5h` for instant dispatch and measured `<= 10.5h` 4xL4 panel summary above `11.5h`. |
| **F-06** | — | `submission/skills/swe/scripts/edit.py:89-111` | **FIXED (`S54`)** | `_prune_untracked_scratch(root)` now removes untracked scratch scripts after every edit. | Keep active in `S55`/`S56` and also call inside `test_run.py`. |

---

## 3. Corrected Submission-Level Best-of-2 Mathematics (Private Top-50 Insurance)

Kaggle evaluates your two selected final submissions independently on the `58` private tasks and takes $\max(\text{Score}_A, \text{Score}_B)$ — **not** per-task oracle union. For correlated $\text{Binomial}(58, p)$ runs with correlation $\rho$:

$$\mathbb{E}[\max(S_A, S_B)] \approx p + \sigma \sqrt{\frac{1 - \rho}{\pi}}, \quad \sigma = \sqrt{\frac{p(1 - p)}{58}}$$

| Single-Submission True `p` | Single-Run Median | Correlated Pair (`rho = 0.80`, e.g. `S54 + S49`) | Decorrelated Pair (`rho = 0.58`, e.g. `S55 + S56`) | `P(Best-of-2 >= 0.22)` (Private Top-50) | `P(Best-of-2 >= 0.24)` (Top-10 / Gold) |
| :---: | :---: | :---: | :---: | :---: | :---: |
| `0.180` (`10.4/58`, `S49` floor) | `0.172` | `0.193` (`11.2/58`, `+0.7t`) | `0.198` (`11.5/58`, `+1.1t`) | `~36%` | `~18%` |
| `0.224` (`13.0/58`, Top-50 pace) | `0.224` | `0.238` (`13.8/58`, `+0.8t`) | `0.244` (`14.2/58`, `+1.2t`) | `~78%` | `~55%` |
| **`0.241` (`14.0/58`, Target)** | **`0.241`** | **`0.255` (`14.8/58`, `+0.8t`)** | **`0.262` (`15.2/58`, `+1.2t`)** | **`>90%`** | **`~76%`** |
| `0.259` (`15.0/58`, Stretch) | `0.259` | `0.273` (`15.8/58`, `+0.8t`) | `0.280` (`16.2/58`, `+1.2t`) | `>96%` | `~89%` |

**Two Hard Takeaways:**
1. **Single-agent `p` dominates (`3x` leverage over decorrelation):** Closing `F-01`, `F-04`, `F-05`, `F-07`, `F-11`, `F-12` in `S55` is the #1 lever to push true `p` from `0.18` to `0.24+`.
2. **Do NOT sacrifice Slot 2 to E4B if Top-50 General LB is the priority:** Per [Kaggle Rules](https://www.kaggle.com/competitions/gemma-4-developer-agent), an E4B submission is eligible for the `$10,000` Small-Model Bonus *only if it occupies one of your 2 final selected submissions*. Using Slot 2 for `E26` forfeits the `+1.2` task Best-of-2 Private LB hedge. Only select `E26` in Slot 2 if Track A alone has already locked a verified `>= 0.24` Public LB score and you explicitly choose to trade Private Top-50 insurance for the Small-Model Bonus shot.

---

## 4. Final 5-Day Submission & Engineering Schedule (Nov 27 – Dec 2, 2026)

Every remaining daily Kaggle submission slot (~20–24h turnaround) is explicitly budgeted below so zero queue hours are wasted before `2026-12-02 23:59 UTC`:

| Slot | Window (UTC) | Candidate | Track & Config | Objective & Gate |
| :---: | :---: | :--- | :--- | :--- |
| **Slot 1** | **Nov 26 – Nov 27** *(In-Flight)* | **`S54`** (`ref 58932233`) | Track A v19 (`T=0.6, think=2048, 5.0m/28c`, `11.25h`) | **Monitor & sync** (`harness.sync`). Measures live LB lift from Call-2 Instant Edit + `_prune_untracked_scratch` + fast finalize. |
| **Slot 2** | **Nov 27 – Nov 28** | **`S55`** *(Build today)* | **Track A v20 Top-50 Anchor** (`T=0.6, think=2048, 5.0m/28c/240s`, `11.25h` instant gate) | **Close `F-01, F-04, F-05, F-07, F-11, F-12`** (+ `F-02, F-03` harness fixes) in an isolated git worktree, verify via `pytest` + `check_submission.py`, and dispatch immediately once `S54` clears. Target: **`0.22–0.24+`**. |
| **Slot 3** | **Nov 28 – Nov 29** | **`S56`** *(Panel-gated)* | **Track B v20 Orthogonal Deep Generalizer** (`T=0.4, think=3072, 6.0m/28c/240s`, Direct-to-Edit + 2-Pass Spec-Diff Audit) | Run **1 bundled 4xL4 panel eval** (`n=21`, gate: `>= 19/21` and projected `<= 10.5h`) while `S55` scores. Dispatch `S56` to unlock true `rho ~ 0.58` Private LB Best-of-2 hedge. |
| **Slot 4** | **Nov 29 – Nov 30** | **`S57`** *(Data-driven)* | **v20.1 Refined Winner** (best of `S54/S55/S56` + targeted tuning) | Analyze `S54` vs `S55` vs `S56` LB scores; tune highest-impact lever (e.g., `thinking_budget` `2048` vs `2560`, or sub-agent compaction opt-out per [Kaggle writeups](https://www.kaggle.com/omprakashpy/writeups)). |
| **Slot 5** | **Nov 30 – Dec 01** | **Variance-Hedge Rerun** *(or `E26`)* | Identical rerun of top `>= 0.22–0.24` candidate | Exploits `+/-0.03` single-run noise to punch `0.24+` on Public LB (clearing the `0.22` tie block) — OR dispatch `E26` (`<2.4KB` prompt, `think=2048`) only if explicitly pursuing the `$10k` Small-Model Bonus. |
| **Freeze** | **Dec 01 – Dec 02** *(Before 23:59 UTC)* | **Final 2-Submission Selection** | **Slot A:** Best Track A (`S55`/`S57`, `T=0.6, think=2048`)<br>**Slot B:** Best Track B (`S56`, `T=0.4, think=3072`; fallback `S49` `0.18` only if `S56` regresses) | Lock final 2 selections in Kaggle UI. Run `check_secrets.py`, `check_submission.py`, and `harness.verify`. No untested last-day edits. |

---

## 5. Honest Phase Completion Tracker

```text
[████████████████████] 100% Phase 1: Local Sandbox Harness, Official Regrader & Preflight Gates
[████████████████████] 100% Phase 2: 129-Task Corpus Audit & S49 Trace Autopsy (0.18 LB)
[████████████████████] 100% Phase 3: Compaction-Safe Localization (100% File@1, 0% Footer Truncation)
[████████████████████] 100% Phase 4: S54 Short-Issue Instant Edit, Scratch Auto-Prune & Fast Finalize
[████████░░░░░░░░░░░░]  40% Phase 5: v20 Inner-Loop Defect Closure (F-01, F-04, F-05, F-07, F-11, F-12) -> S55
[████░░░░░░░░░░░░░░░░]  20% Phase 6: Decorrelated Track B Deep Generalizer (T=0.4, think=3072, 6.0m) -> S56 + 4xL4 Panel
[██████░░░░░░░░░░░░░░]  30% Phase 7: Live Kaggle 5-Slot Dispatch Cadence (S54 In-Flight -> S55 -> S56 -> S57 -> Hedge)
[████░░░░░░░░░░░░░░░░]  20% Phase 8: Control-Plane Alignment (F-02 Best-of-2 Math, F-03 Budget Gate, F-09 Sync)
[░░░░░░░░░░░░░░░░░░░░]   0% Phase 9: Final 2-Submission Freeze & Kaggle UI Selection (Before Dec 2, 23:59 UTC)
```

---

## 6. Quantitative Performance Trajectory & Top-50 Targets

| Metric / Dimension | Baseline (`S1`) | Previous (`S48`) | Certified (`S49`) | In-Flight (`S54`) | Next Track A (`S55`) | Next Track B (`S56`) | Top-50 Target |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Public LB Score** | `0.15` (`9/58`) | `0.12` (`7/58`) | **`0.18` (`11/58`)** | *PENDING (`58932233`)* | *Target `0.24` (`14/58`)* | *Target `0.24+`* | **`>= 0.24` (Public) / `>= 0.22–0.24` (Private)** |
| **4xL4 Solvable Panel** | `16/21 (76.2%)` | `16/21 (76.2%)` | **`18/21 (85.7%)`** | *Unmeasured* | *Target `20–21/21`* | *Gate `>= 19/21`* | **`>= 19/21 (90.5%)`** |
| **Temperature / Think** | `0.2 / 2048` | `0.2 / 2048` | `0.6 / 2048` | `0.6 / 2048` | **`0.6 / 2048`** | **`0.4 / 3072`** | Decorrelated (`rho ~ 0.58`) |
| **Per-Task Cap / Calls** | `5.0m / 20c` | `5.0m / 24c` | `6.0m / 26c` | `5.0m / 28c` | **`5.0m / 28c`** | **`6.0m / 28c`** | Safe `< 11.5h` / panel `<= 10.5h` |
| **Live `test_run.py` Compression** | No | No | No | No (`F-01` open) | **Yes (`F-01` fixed)** | **Yes (`F-01` fixed)** | Active in prod |
| **Cross-File Companions** | No | No | No | No (`F-05` open) | **Yes (`F-05` fixed)** | **Yes (`F-05` fixed)** | Active in prod |
| **120s Empty-Patch Alarm** | No | No | No | No (`F-07` open) | **Yes (`F-07` fixed)** | **Yes (`F-07` fixed)** | Zero 0B timeouts |
| **Scratch Auto-Prune** | No | No | No | **Yes (`F-06` fixed)** | **Yes** | **Yes** | 0% patch contamination |

---

## 7. Risk Assessment & Mitigation Matrix

| Risk Factor | Likelihood | Impact | Root Cause / Trigger | Concrete Mitigation |
| :--- | :---: | :---: | :--- | :--- |
| **Public LB `0.22` Tie-Break Lockout** | High | High | 49+ teams already hold `>= 0.22`; Rules §7b awards ties to earlier submissions | Target `0.24` (`14/58`) via `S55`/`S56`, and reserve Slot 5 for a variance-hedge rerun if best run lands at `0.22`. |
| **12-Hour Scorer Timeout** | Medium | Critical | Slow multi-turn tasks exceed 12h across 120 sequential tasks | Track A (`S55`) hard-capped at `5.0m` (`11.25h <= 11.5h`). Track B (`S56`, `6.0m`) strictly requires 4xL4 panel confirmation `<= 10.5h` before dispatch; fix `check_submission.py` (`F-03`). |
| **`vllm 0.19.1` Tool-Parser Hang** | Medium | Critical | Square brackets `[ ]` in `run_skill_script` `args` (e.g., `Json[list[str]]`) hang tool parsing | Fix `F-11` in `system.md` (strip brackets rule + remove `list[str]` literal). |
| **ADK 1.36.1 Compaction Cliff** | Medium | High | Raw pytest tracebacks blow past 14,336 tokens; `[RECAP]` fires too late (`calls >= 4`) | Fix `F-01` (`test_run.py` traceback compression) + `F-04` (early `[RECAP]` at `calls >= 2` or `elapsed >= 90s`). |
| **Correlated Private Portfolio** | High | High | Selecting `S54` + `S49` (both `T=0.6, think=2048`) wastes Slot 2 (`rho ~ 0.80+`) | Build, panel-gate, and dispatch orthogonal `S56` (`T=0.4, think=3072, 6.0m`) in Slot 3. |
| **Unmerged 31B LoRA Throughput Hit** | Low (Avoided) | Critical | Unmerged W4A16 LoRA slows decode 27%–45% at `batch_size=1` | Keep 31B pure fused-W4A16 base for all Top-50 submissions. |

---

## 8. Immediate Next Commands (Priority Order)

```bash
# 1. Check S54 (ref 58932233) status and sync runs.csv / CHAMPION.json once scored
uv run python -m harness.submit --status
uv run python -m harness.sync

# 2. Implement v20 fixes (F-01..F-05, F-07, F-11, F-12) in an isolated git worktree,
#    build S55 (Track A) & S56 (Track B), and verify all gates before merging to main
uv run pytest -q && uv run python check_submission.py && uv run python check_secrets.py && uv run python -m harness.verify

# 3. Dispatch S55 (Track A v20, 11.25h instant gate) as soon as S54 clears the Kaggle queue
uv run python -m harness.submit --tag S55 --dry-run
uv run python -m harness.submit --tag S55 --hypothesis "S55 v20 Top-50 Anchor: live test_run.py traceback compression, cross-file companions, early RECAP, 120s empty-patch alarm, bracket-strip"

# 4. Run 1 bundled 4xL4 panel eval for S56 (Track B v20) while S55 is scoring
uv run python -m harness.eval_candidate --tag S56 --panel solvable --n 21 --push
```
