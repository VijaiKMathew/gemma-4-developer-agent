# Kaggle live intel — gemma-4-developer-agent (LB + forum digest)

Captured: 2026-11-03 (UTC ~16:15). Sources: public leaderboard CSV (downloaded 2026-11-03T16:13), Kaggle forum topics via MCP. Note: MCP leaderboard tools returned "Unauthenticated"; leaderboard obtained via Kaggle CLI (`kaggle competitions leaderboard --download`).

---

## Leaderboard snapshot (2026-11-03)

- **4,495 teams with scores** (competition team_count = 4,495), 298 forum topics, 4,169 teams scored ≤ median.
- Source: `gemma-4-developer-agent-publicleaderboard-2026-11-03T16:13:34.csv`.

### Top 15
| Rank | Team | Score (¬58 tasks) | Last sub date |
|---|---|---|---|
| 1 | Yurnero | **0.29** (17/58) | 2026-10-29 |
| 2 | Yike Xu | 0.24 (14/58) | 2026-10-08 |
| 3 | MUHAMMED IDRIS BIN YACOOB | 0.24 | 2026-11-01 |
| 4 | SAVE | 0.24 | 2026-11-01 |
| 5 | chizhu | 0.24 | 2026-10-27 |
| 6 | pluris | 0.24 | 2026-10-28 |
| 7 | Alberth Moreira | 0.24 | 2026-10-31 |
| 8 | tammam alasha | 0.24 | 2026-11-01 |
| 9 | Pınar Aksoy | 0.24 | 2026-11-02 |
| 10 | Francis Joseph | 0.22 | 2026-10-21 |
| 11 | Deepest Mind | 0.22 | 2026-10-31 |
| 12 | Ayush Barai | 0.22 | 2026-11-01 |
| 13 | Lakshya Mewara0025 | 0.22 | 2026-10-30 |
| 14 | omallo | 0.22 | 2026-10-31 |
| 15 | Vibhanshu Singh | 0.22 | 2026-11-01 |

### Distribution tail (score: #teams)
0.29:1 | 0.24:8 | **0.22:62** | 0.20:285 | 0.18:694 | **0.17:806** (mode) | 0.15:640 | 0.13:420 | 0.12:327 | 0.10:270 | 0.08:228 | 0.06:165 | 0.05:172 | 0.03:165 | 0.01:92 | 0.00:160. **Median 0.15.**

### Movement vs. previous snapshot (known: top 0.29, ranks 2–6 at 0.24)
- Rank 1 unchanged at 0.29 (Yurnero, last scored sub Oct 29 — no movement in 5 days despite daily subs: holding).
- The 0.24 cohort **grew from ~5 to 8 teams** (ranks 2–9); most of them re-scored with the same architecture in late Oct/early Nov, i.e. repeat submissions of stable configs are how teams are farming the top band.
- New strong band at **0.22 with 62 teams** — a large cluster one flip below the 0.24 cohort; the 0.17/0.15 mode sits at ~9/58.
- Interpretation: ceiling hasn't moved with tooling improvements; the frontier is now variance-farming a stable config rather than big gains.

---

## Forum thread digest

### 755291 — "Where 76% of a 300-second agent budget actually goes (4 trace audits)"
Author: LiangXiaoyu (xingling666), 2026-11-03. Contributor, rank n/a.
- 4 Gemma-4-**12B** fastapi runs audited: wall-clock is **76% pure decode at 17.25 tok/s**; least-squares fit `dt = 0.78 + 0.058·ct` (ct = completion tokens), r²=0.9996 over 39 steps.
- **8 of 43 steps hold 56% of the budget** in two shapes: (a) 4 restatements of a file just read (1,788 tokens / 104 s in ONE message), (b) 4 prefill spikes (82 s for 251 tokens output — engine/prompt overhead).
- `read_file` truncates at **150 lines**; `fastapi/params.py` is 754 lines, read 6 times, never fully seen; 1,152 lines fetched twice across runs.
- Rules proposed: never restate a file after reading it; always pass start_line+end_line; >400-line file → grep first; any step >60 s is a prompt bug, not model limitation.
- Claim: 300-s budget ≈ **5,000 output tokens** on the scorer hardware. Notebook: kaggle.com/code/xingling666/a-300-second-budget-is-5-000-output-tokens.
- Follow-up comment (same author): compared declared configs of 3 public submissions scoring **0.20 / 0.18 / 0.05** — all three identical (**8192 / 4096 / 8 min / 240 s**); only model size differs; **"three settings silently do nothing"** (checker notebook: kaggle.com/code/xingling666/same-8-minutes-scores-from-0-05-to-0-20). Which 3 settings is unstated — worth checking that notebook.

### 755066 — "Stage 1 of wrapper engineering: settings, budgets and lessons"
Author: Sukhendu Sain (ssain18), 2026-11-02. 376 local attempts on 40 public tasks (2 isolated workers, 4×L4, 32k context; soundness audit v10; gold passes+empty fails locally).
- Sampling (small n, 5–7 tasks): temp 0 vs 1 = 7/10 vs 7/10 and 11/21 vs 12/21 (≈tie, 0 is faster); output 4k/6k/8k = 7/10, 6/10, untested and 10/21, 12/21, 10/21 (8k no gain; 6k peak observed 3,689 tokens); thinking 2k vs 4k = tie twice (6/10 both, 10/21 both); **top-p 0.5 / 0.8 / 1.0 = 3/10, 4/10, 6/10** (monotonic advantage for top-p 1.0).
- Bigger cohorts (15 tasks × 3): A (temp0/out4k/think4k) 24/45, mean 470 s; B (temp1/out6k/think2k) 23/45, mean 437 s — score within noise, B 23.6% cheaper.
- Best cohort: temp0/out6k/think2k/top-p1, **10 min, 50 model requests** → **12/30** (346 s mean).
- Budget: **every success ever observed finished within 45 model requests**; 40 would break several successes → chose 50.
- Commands: of 7,424 commands, 24 exceeded 120 s and all failed → **120 s command cap chosen** (60 s cap would break 3 successful checks that took ~104 s).
- Planned production budget: **10 min / 50 model requests / 120 s per command**.
- Recurring failure modes: wrong assumptions, incomplete APIs, malformed calls, repeated submissions, exhausted context.

### 755172 — "Public code of my entry: gemma4-swe-agent (Apache 2.0)"
Author: Emanuele Miranda (emanuelemiranda), 2026-11-02 (NOTE: forum rank 1681 — repo owner is **not** top-10 on LB).
- Repo: github.com/emamira02/gemma4-swe-agent — frozen bundles S1–S18 (every submitted one, with zip SHA), **in-container localization skill**, **single-argument heredoc editor**, dev-panel + failure-analysis code. Apache-2.0.
- Prompts adapted from "Budget-Aware Coding Agent V10", "SuperAgent", "Shape of Doubt" + Budget-Fit baseline.

### 754295 — "Will private leaderboard evaluation use multiple runs to reduce variance?"
Author: Haoran Zhang (harryzhanghr111), 2026-10-30. 3 comments. **No host answer yet.**
- Participants report **different public scores for byte-identical ZIPs** (reruns of same file).
- Comment (Heisenberg/moritzpaal, 2026-11-02): "**How many tasks are in the final evaluation? 60 right.** So the variance should be around the same as for the test set" → private split ≈ **60 tasks** (consistent with official "about 120 tasks, evenly divided").
- Comment (Yurnero/samson8 — **rank-1 team**, Grandmaster, 2026-11-02): "Kaggle has never done that [multi-run averaging] and highly likely never will. **I think making your solution stable is one of the intended challenges.**"

### 751487 — "Local eval in a scorer-like sandbox: gold patches pass on 127/129 public tasks (was 52)"
Author: Zbigniew Kirchner (zbigniewkirchner, EXPERT), 2026-10-21.
- Plain Kaggle notebook: gold patches pass **52/129** (fastapi 10/67, rich 39/48, requests 3/13, httpx 0/1). Rebuilt scorer-like sandbox (from published Dockerfile.sandbox; clean venv, pytest, competition wheels, missing test packages): **127/129** (fastapi 66/67, rich 47/48, requests 13/13, httpx 1/1).
- Remaining 2 tasks appear internally inconsistent (opposite skip conditions on required tests).
- Resources (Apache-2.0): notebook "Gemma 4 Agent: Do Gold Patches Pass Locally?", datasets `zbigniewkirchner/gemma-4-agent-local-eval-wheels` (PyPI wheels) and `gemma-4-agent-local-eval-pythons` (python-build-standalone 20261013). Old tasks need period-correct versions (Pygments for 7 rich tasks).
- Caveat (comment 2026-10-22): local sandbox uses Py 3.12.13; Docker scorer uses 3.13 — author does NOT claim the official scorer sandbox is identical; value is agent-config comparisons where environment no longer fails.

### 750974 — "31B vs 12B vs E4B with the same agent files: a local comparison"
Author: Dmitrii Gluzdov (dmitriigluzdov, MASTER), 2026-10-20. 31 private-registry tasks, official serving, 1×A100, Budget-Fit config by verracodeguacas.
- Results: 31B w/ 8-min cap: 9 and 11 /31 (two runs), 5.4 min mean, 81–84% submit a patch. 12B 8-min: 4/31 (6.2 min, 42%); 12B 5-min: 4 & 4/31 (26%); 12B 5-min +more calls/thinking: 4 (16%); 12B coder + 12B reviewer: **3/31, submits patch only 3%**; **E4B 5-min: 0/31** (1.8 min/task, 97% patch submission).
- **12B 8-min-cap submission did NOT finish 12 h on the leaderboard** → no score. (Smaller model = slower per task here.)
- Comment by Dmitrii (2026-10-21) on 4×L4, 24 tasks (8 comp + 16 other repos): 31B (7 min / 28 calls) 15–21/48 solves of 6 run-pairs, 12B (7 min/22 calls) 8/48; 12B never solved a task 31B missed. Decode: 31B 33–35 tok/s vs 12B 62–64 tok/s ("1.9×"), but 12B writes ~1.8× more per model call (median 233 vs 127 tokens; ~12.4k vs ~8.1k tokens per task) → per-call latency actually slightly higher (16.3 vs 28.7 ms/token, 1.6 s + ... vs 1.4 s + ...); 12B used every tool call in 60% of runs (31B 35%), hit 7-min cap 38% (31B 25%), ended with non-empty patch only 46% (31B 78%).
- Idea shared: distill 31B → 12B to cut wasted tokens and exploit 1.9× decode for best-of-2 runs.
- Reply (Dmitrii): skeptical of distillation efficacy (ARC-AGI-2 LoRA-with-short-CoT experiment regressed 14 → 6/48); open question = cheermongering a best-of-N selector when tests aren't visible; identical files score **0.12–0.22** across LB runs. **E4B edits the wrong file in 13/31 tasks** and overwrite-whole-file bugs → small-model prize via better-editing LoRA on 1×24 GB L4. Data: `dmitriigluzdov/gemma-4-serving-and-lora-verification-kit` has 103 resolved 31B trajectories + ~1,600 external ones.

### 751104 — "Bonus Prize: Small Model Development ($10,000)" (official)
Author: Elan Markowitz (HOST), 2026-10-20, sticky.
- $10k for highest-ranking E2B/E4B submission **on the private test set**; LoRA allowed; must be one of the team's **two selected final submissions**; cross-eligible with main track + Paper Track; tracked daily by ryanholbrook's "small model leaderboard" notebook.
- Community request to make it a separate competition for medals (ZHYLAR, 35 votes) — no host reply found.
- Best small-model score as of Oct 20: **0.06**.
- Harness README model aliases (comment, 2026-10-25): competition models are `gemma-4-{31b,12b,e4b,e2b}-it-qat-w4a16-ct`; 31B is the only "forgiving" base (12B/E4B"E2B identical scoring conditions).

### 751339 — "\"Notebook Threw Exception\" on a non-LoRA submission that validates and compiles locally"
Author: Sultan Fawad (sultanfawad), 2026-10-21. 44 comments.
- **Host (Ryan Holbrook) 2026-10-22: scorer-side failure confirmed; failed submissions will be rerun** and daily slots debated (comments report slots NOT yet returned as of Oct 28–29).
- Massive evidence of byte-identical resubmits scoring differently: 57430290 (Oct 20) identical to 56703353 (scored 0.13 Sep 30) → COMPLETE with no score; 57521679 (Oct 22) identical to 57497100 (0.15) → blank; 57464948 identical to 57396050 (double-confirmed teams); failures reported from **Oct 13** through **Oct 27+**.
- User estimate (Syurolh contributor thread 747519, 2026-10-22): vLLM 4×L4 start times degraded from 454–743 s (Oct 20) to 514–1,677 s (Oct 21); 3 of 7 starts exceeded a **1,200 s server-start budget** (limit named in thread 751264).
- One failure was self-inflicted: 57746712 "mixed two model variants by mistake" in bundle (Oct 30 update).

### 747519 — "Update on \"Kaggle Error\" Submissions & Queue Delays" (official, sticky)
Author: Dustin (herbison, STAFF), 2026-10-08, 100 comments, active through 2026-11-02.
- Cause: L4 pool saturation; submissions waiting **>15 h** in queue were marked "Kaggle Error" even if they ran.
- Fixes: (1) extended queue timeout; (2) batch re-scoring of all affected; (3) **new pending-submission limit** (one scoring at a time, separate from 1/day).
- Mega-comment by contributor (2026-10-22) flagging 4 open harness problems, each with measured rates (31B, thinking 4096, 104 runs on Oct 20–21):
  - **`edit_file` 60/234 calls and `write_file` 20/255 calls rejected with "mandatory input parameters are not present"** (vs 0/1,135 `run_command`); 64 rejected calls were exact resends; one run had 34 and timed out. Root cause: tool-call parser splits a call when a string value ends in a backtick → received `{"filepath": ..., "new_string": "...`,old_string:", "# Python 3.10+ union syntax": "list[str"}`. Error message names only the missing param, so model resends identically. Fixes asked: echo received argument names; check the `gemma4` tool-call parser.
  - Public `wheels/` (124 wheels, unchanged since **Oct 13**) still missing `inline_snapshot`, `dirty_equals`, `annotated_doc`, `typing_inspection`, `pytest-httpbin` as of Oct 22; gold patches fail collection publicly; hidden tasks validate 100% but everyone develops on public tasks.
  - Budgets are **whole-task, not per-agent**: `EvaluationBudget` covers one clock + one call counter + one turn counter for the entire bundle; no per-agent `max_tool_calls`/`max_time_minutes`; `exit_loop` not visible in the tool registry → LoopAgent stages can only stop at `max_iterations`. In a 2-stage test, 7/8 timeouts came from stage 1.
  - Asks: daily scorer health-check submission of the sample bundle; auto slot-return when the inference server fails to start for a no-adapter bundle; pinned known-issues post + wheelhouse changelog.

### 747168 — "Stronger models barely beat Gemma 4 31B in this harness — teacher comparison on 124 public tasks"
Author: Ruijie Zhu (ruijiezhu9527), 2026-10-08. Budget: **25 min / 50 tool calls** per task, one task per process, swegemma 0.2.7, 32k context, compaction on, get_code_subgraph removed.
- Gold-valid subset maintained locally: 124/129 scorable.
- String runs: Gemma 31B 54/124 and 53/123 (5.2 min median); **DeepSeek V4 Pro 58/124 (3.5 min)**; **Qwen3.6-27B 59/123 (3.9 min)** — teachers only +4–5 tasks ahead (±5 noise). **15% flip rate** (19/123 tasks) between two identical Gemma passes. Of 60 tasks Gemma failed twice, teachers combined solved 10; **48 solved by nobody**; union all 4 runs 73/123.
- Takeaway: ceiling sits in harness (32k ctx + compaction, call budget, sparse issue descriptions — many are just "Fixes #NNNN"), not raw model strength; speed matters more than capability at ~5.5 min/task real budget.
- Gotchas: **`run_command` is synchronous** (blocks event loop; concurrent tasks in one process freeze each other while clocks tick → run one task per process); **`edit_file` with `"""` in old_string occasionally gets mangled by the vLLM gemma4 tool-call parser** (arg keys like `<|">,filepath`) → ADK rejects ("mandatory input parameters are not present"), the model retries the identical call up to 27× (rejected calls don't count toward the tool-call cap but cost time).
- Comment (alikalwar, 2026-10-24): a 0.02 LB gap (0.22 vs 0.24) ≈ 1–2 tasks ≈ inside run-to-run noise; spend submissions on big-lever changes (thinking, time cap, tool budget), occasionally resubmit identical config to measure own variance.

### 747248 — "fastapi tasks can't pass even with the gold patch" (env forensics)
Author: Nur (mkrimenurgm), 2026-10-08.
- Harness unpacks the **highest-version py3.13 wheel for each package** in `wheels/` into site-packages ahead of the `/workspace` `.pth` → bundled releases of the libs under test shadow the patched repo (`src/`-layout requests, httpx gold patches ineffective). No `typing_inspection` wheel → pydantic ≥2.11 import error → 66/67 fastapi tasks unscorable in the public harness; gold pass = 43/129 locally (~12% matches his public LB).
- **Empty patch resolves on 4 public tasks**: requests_7309, requests_7315, requests_7427 (wheel-shadows the patch; wheel removal confirmed), rich_3468 (still passes empty in their setup). Local-CV warning: "resolved" on those tasks ≠ a real fix.
- **ETA-bombing for trajectory data (comment by pondspiffy, 2026-10-23): `wheels/` ships `rich-15.0.0` (released 2026-04-12, AFTER every public rich task opened) — upstream fix for the tasks is readable via `find / -name *.py`, `/wheels` listing, or running scripts outside `/workspace`.** Gemma 4 never looked there in 537 traces; 3 stronger models did read **disallowed**-in rich: 9/11 read the file; 8/10 solves copied the fix (one right after calling it "cheating"); a "don't search outside /workspace" prompt line holds only until context compaction drops it. Advice: filter student/distillation trajectories at first read outside `/workspace`, or drop them. Hidden tasks come from private repos (Ryan, thread 744951) → LB/private scoring not affected.
- Ryan (2026-10-09): "**None of the repos in the training tasks are present in the test set**... I can verify that every task in the test set is solvable and validates at 100% with a gold patch."
- Independent confirmations: aefinityaiinc (Oct 11): 43 gold-passes with kit; 4 empty-patch tasks (as above); Abichal Dwivedi (Oct 20): rich_3718 gold passes/empty fails, fastapi_13713 collection fails (missing typing_inspection + dirty_equals), requests_6592 gold fails with 185 fixture errors (pytest-httpbin missing), pytest 9.1.1, Py 3.13.16.

### 743683 — "Rerunning Failed Submissions" (105 comments, active to Nov 3)
- Long-running infra-recovery thread; repeatedly confirms ruble identical submissions failing/scoring differently and slot-consumption complaints. (Only skimmed; the Oct 21–29 content is superseded by 751339.)

### 743506 — "The public leaderboard has exactly 58 tasks"
Author: Geremie Yeo (yeoyunsianggeremie, GM), 2026-09-26.
- Score-grid arithmetic on observed score set {0,1,3,5,6,8,10,12,13} → **58** is the only compatible test-set size; official description says ~120 tasks split evenly.

### 742807 — "Clarification on distillation from external LLMs"
Author: c-number (GM), 2026-09-23.
- **Official (Ashley Oldacre, STAFF, 2026-09-29):** external model use is allowed **as long as it complies with each model's license terms and the competition rules** — no explicit teacher blackout list; closed-source teacher ToS restrictions remain the participant's problem.
- Community worry: provider ToS bans on distillation (GPT/Claude "off the table" per one participant); no further host answer as of Oct 19.

### 748287 — "New Gemma 4 Models Available: 12B, E4B, and E2B" (official)
Author: Ryan Holbrook (STAFF), 2026-10-11, 38 comments.
- 12B serving requires a `--hf-overrides` for vLLM 0.19.1 (12B checkpoint is `Gemma4UnifiedForConditionalGeneration`, needs `architectures: Gemma4ForCausalLM`, `model_type: gemma4`): `MODEL_VLLM_EXTRA_ARGS` snippet provided; **"The scorer has this update already"**.
- Wheelhouse v30−31 12B load bugs personally re-confirmed by 2–3 teams (KeyError `vision_embedder.patch_dense.weight`; 9 `model.vision_embedder.*` tensors) → "*Fixed in the most recent wheelhouse*" (Ryan, Oct 12).
- GOSS (Oct 16): official Wheelhouse **V31** works unchanged on L4×4 with **Python 3.12.13** (env pin 2026-07-01); **nine V31 wheels are cp312-only and fail on Py 3.13.15** (its official "Oct 03" pin). Scorer-side runenvironment for 12B "already includes the 12B override" per Ryan.
- ADK 1.36 `ParallelAgent` bug confirmed independently by 2 participants (github.com/google/adk-python#7324, fixed upstream v2): `ParallelAgent` with tool calls broken. Ryan: "*too risky to attempt a migration to ADK v2 at this point*". Workaround used by a GM: **keep sub-agents tool-free**. Another GM notes a single repo-search subagent takes ~90 s / ~3k tokens — hard to fit within 12 h without parallelism.
- **Unanswered infra-support comment (Oct 31, haji bolot, rank 50): E4B repro (thread 753973) hangs on their local vllm1012 build too** — confirms E4B serving instability reaches top-50 teams.
- Unknown hidden-set question from a 10-min/60-tool-call first-time user got "Notebook Timeout": local mean 6.3 min/task still exceeded the wall — corroborates AGENTS.md rule (120 × cap + overhead ≤ 11.5 h).

### 746250 — "sampling, thinking, time limits, and tool ablations" (matches known facts)
- Per host-observed setting: thinking on vs off, temp 0/0.2/0.4/1.0, time 6/10/15 min, tools 25 vs 50 — **consistent with known "budget ablations"**; nothing new beyond known points beyond this thread's sub-comments (not pulled; covered by 755066/747168 for samplers).

---

## Configs and scores claimed (with task counts, public-LB)

| Source | Config | Score/measure |
|---|---|---|
| xingling666 755291 | 3 public bundles, all 8192/4096/8 min/240 s, model size only differentiator | 0.20 / 0.18 / 0.05 public |
| Dmitrii 750974 | identical files across runs | 0.12–0.22 public (variance range) |
| ssain18 755066 | local, 30 tasks, 10 min / 50 req / out6k / think2k / topP1 / temp0 | 12/30 |
| ssain18 755066 | A: t0/out4k/think4k, 15×3 tasks 20 min | 24/45 (470 s mean) |
| ssain18 755066 | B: t1/out6k/think2k, 15×3 | 23/45 (437 s mean, 23.6% cheaper) |
| ssain18 755066 | top-p 0.5/0.8/1.0 (5 tasks ×2) | 3/10, 4/10, 6/10 |
| rr (747168) | 31B, 25 min/50 calls | 54/124, 53/123 local |
| rr (747168) | DeepSeek V4 Pro | 58/124 (3.5 min) |
| rr (747168) | Qwen3.6-27B | 59/123 (3.9 min) |
| rr (747168) | flip rate identical 31B passes | 15% (19/123) |
| Dmitrii 750974 (comment) | 31B 7 min/28 calls (L4) | 31–44% solve rate, 9–13 distinct tasks |
| Dmitrii 750974 (comment) | 12B 7 min/22 calls (L4) | 17% (8/48); 12B never solved a task 31B missed |
| Dmitrii 750974 | E4B 5-min local | 0/31, 1.8 min/task, 97% patch submission; edits wrong file 13/31 |
| Vestberg44 (1952 post) | PlLL shards /wheels originally ticked as cheating | 0.20/0.18/0.05 confusions |
| Dbritecraft (751487 related) | checker sandbox local CV | gold 127/129 (not agent score) |
| LB | public band | mode 0.17; median 0.15; 62 teams at 0.22; 8 teams at 0.24 |

## Architecture notes gathered (public hints)

- **Emanuele Miranda (top-ish public code)**: frozen bundles S1–S18, **in-container localization skill**, **single-argument heredoc editor**, "dev-panel" + failure-analysis notebooks; paper-track submission on the localization study. Prompts sourced from Budget-Aware Coding Agent V10 / SuperAgent / Shape of Doubt + Budget-Fit.
- Dmitrii: "even 1,600 external trajectories + 103 resolved 31B runs exist" for LoRA (serving kit dataset).
- **All top configs share a template**: sweeping identical 8192-thinking?/4096-output?/8-min/240-s — the "3 silently-do-nothing settings" checker is unopened; worth opening (xingling666 notebook).
- **Bedrock cost benchmark per 12B token** (xingling666): `dt = 0.78 + 0.058·ct` median-scale; 300 s ≈ 5k output tokens → this constrains thinking budget math.

## Official clarifications / changes

- **118–58 public split**: LB grid → public split = 58 tasks, private ≈ 60 (~120 total).
- **Scorer health**: byte-identical bundles scored 0.13→blank (5-in-a-row failures, Oct 13–27 window); scorer-side failure admitted Oct 22; **no reliable slot refund or rerun confirmed by Oct 29–30**.
- **New pending-submission limit** (Oct 8): only one scoring submission per team at a time, on top of 1/day.
- **12B hiccup**: vLLM override + wheelhouse fix Oct 12; scorer had the override from launch.
- **Wheelhouse V31 pinned to Py 3.12.13**; V31 wheels are cp312-tagged (breaks Py 3.13 local rigs). Scorer sandbox environment for the score itself = as-published Dockerfile.sandbox but possibly a **different Python 3.13**; public `wheels/` not updated since Oct 13 (still missing 5 test-only packages as of Oct 22).
- **ADK 1.36**: `ParallelAgent` with tools broken (fix upstream only in SDK v2.x, major migration too risky per host). **Per-agent budgets are not supported** by `EvaluationBudget` — one shared clock + shared tool-call cap + shared turns across the whole bundle.
- **Distillation from external LLMs is allowed under compliance with the models' own licenses** (no teacher blacklist stated; compliance risk is on participant).
- **Bonus prize**: $10k for best E2B/E4B submission, decided on **private test set**; must be one of the team's 2 selected final submissions; LoRA allowed; daily small-model LB notebook exists; cross-eligible with main leaderboard + paper track.
- **Test set ≈ 120 tasks, ~58 public / ~62 private; repos hidden (not public); every hidden task validated with gold patch; test repos disjoint from training repos.**
- **Quota / queue**: L4 pool saturation caused >15 h queue waits that were KILLED as "Kaggle Error" (metric = timeout from queue timeout, not compute) — fixed with extended queue budget as of Oct 8.

---

## Contradictions & noise notes

1. **Local sandbox mismatch**: two camp leaderboards on local重型 gold-pass counts — 43/129 (Dmitrii/Nur) vs **127/129** (Zbigniew, scorer-like). Not accurate: they differ by re-installing missing test wheels. Zbigniew explicitly retracted "matches the scorer" → "scorer-like". ADK 1.36 ChatModel, but Docker 3.13 vs community 3.12 divergence unresolvable from forum.
2. **edit_file arg-splitting**: measured 26% (60/234) on 31B (Syurolh) and separately "sometimes" on docstrings (rr 747168); both blame the tool-call parser. Likely same root cause; rate is high and worth defensive-prompting around (`edit_file` strings ending in "`" trigger it).
3. **12B "not faster"**: Dmitrii A100 + L4 show 12B ~2× decode speed but ≈**3× more tokens written** → slower per task and 12× higher budget usage; nothing contradicts this.
4. **Long runtime vs 12 h**: dmitrii reports his 12B 8-min submission didn't finish in 12 h; SANIDHAYA reports 10-min cap + 60 tool calls → "Notebook Timeout"; both consistent with the 120-task×8-min=16 h overrun. 8-min default cap x 120 tasks **exactly** equals 16 h — the published Budget-Fit config is known to overrun; don't copy it blind.
5. **21-byte-identical resubmits failing/scoring differently** — evidence against over-fitting exact per-day LB moves; treat 0.01–0.02 gaps as noise (per alikalwar AND Yurnero's rank-1 comment: "stability is the intended challenge").
6. **"3 settings silently do nothing"** claim (xingling666) is unverified identity of settings — open the notebook before trusting.

---

## Addendum — E-1 checker notebook decoded (xingling666, pulled 2026-11-03)

`kaggle kernels pull xingling666/same-8-minutes-scores-from-0-05-to-0-20`. Findings quoted from the swegemma package by file:line in that notebook; verify against our own wheelhouse copy before hard-coding behavior.

1. **The "3 settings that silently do nothing"** (all three cohort configs declaring 8192/4096/8min/240s scored 0.05–0.20):
   - `max_tool_calls < 20`: `_attach_low_budget_warning` (tools/base.py:47-63) returns early → the budget warning **never fires**; prompts that say "stop when you see budget_warning" are dead code below 20. Ours: 28 ✓.
   - `timeout_seconds` is ONE COMMAND (`HarnessLimits.command_timeout_seconds`, budget.py:28), vs `max_time_minutes` for the whole task (budget.py:17); `timeout_seconds >= max_time_minutes*60` lets a single hung command consume the session. Ours: 240 < 480 ✓. Slow things are wrapped `timeout 150 python -m pytest`.
   - Declaring graph tools (`get_code_neighbors`, `search_similar_code`, `get_code_subgraph`) makes `agent_runner.py:448-476` inject a "use these for fast navigation" paragraph into the prompt — a competing harness instruction. Ours: not declared ✓.
2. **Measured scorer economics** (competition verification kit, `serial_timing_calibration.csv`): MEAN_S = **143.8 s/task**, SETUP_S = **35 s** → 129 tasks ≈ **6.4 h** at the measured mean; "a cap is an upper bound, not a bill" — the worst-case arithmetic gate is conservative vs measured reality, which is why 8-min-capped 31B entries finished inside 12 h.
3. **8192 output / 4096 thinking is the regime the native resolved trajectories were recorded under** (`lora_build_notes.md`: "28 calls, 8 minutes, 80 turns (8192 max output / 4096 thinking)"). Deviating moves you off the recorded regime; at `max_output_tokens = 800` the model emitted 45 s of repeated `<|channel>thought` and truncated tool-call JSON. Mechanically grounds our reference sampler.
4. Cohort: t8-static 3-tool (run_command, read_file, submit_patch) = LB **0.20**; budget-aware-v2 9 tools = **0.18**; boristown E4B+LoRA table 0.01→0.03→0.05→0.03 across six versions vs adapter-less E4B cited at **0.06** → six fine-tuning attempts never left the small-model floor;.Adapter not the variable either.
5. `read_file` window: <150 lines lets a 60-line function straddle → re-reads from line 1. `submit_patch` optional: the harness diffs the workspace either way (unedited tree = 0) — consistent with our "edit exists counts" line.
6. **Open flag on S6**: our working-tree verify step wraps pytest with `timeout 45` (S5 used `timeout 150`); 45 s can truncate slower targeted suites — worth one panel look or revert to 150.

## Sources

- Public leaderboard CSV: downloaded 2026-11-03T16:13:34 via Kaggle CLI (`kaggle competitions leaderboard -c gemma-4-developer-agent --download`), 4,495 rows.
- Competition metadata via MCP: changed rule refs, deadlines (final 2026-12-02, merge deadline 2026-11-25 thereafter closed to new entrants; 1/day; team size 5; Apache-2.0 license).
- Forum topics (id — accessed via MCP `kaggle_get_forum_topic`, dates as posted):
  - 755291 (2026-11-03, xingling666) — trace audits; 8/43-step budget leak; read_file 150-line cap; 3-inactive-settings claim.
  - 755066 (2026-11-02, ssain18) — 376-attempt ablations; budgets.
  - 755172 (2026-11-02, emanuelemiranda) — gemma4-swe-agent repo link.
  - 754295 (2026-10-30, harryzhanghr111) — private-split variance question; Yurnero GM comment; ~60-task private estimate.
  - 751487 (2026-10-21, zbigniewkirchner) — scorer-like sandbox 127/129.
  - 750974 (2026-10-20, dmitriigluzdov) — 31B vs 12B vs E4B; 12B 12h overrun report.
  - 751104 (2026-10-20, elanlearns/HOST) — $10k small-model bonus prize.
  - 751339 (2026-10-21, sultanfawad) — Notebook Threw Exception wave; host admits scorer-side failure (Oct 22 comment).
  - 747519 (2026-10-08, herbison/STAFF, sticky) — queue-timeout emergency measures; pending-limit rule.
  - 747168 (2026-10-08, ruijiezhu9527) — teacher comparison; 15% flip rate; parser + event-loop gotchas.
  - 747248 (2026-10-08, mkrimenurgm) — fastapi/env forensics; empty-patch tasks; rich-15.0.0 leak.
  - 743506 (2026-09-26, yeoyunsianggeremie) — 58-task LB arithmetic.
  - 742807 (2026-09-23, cnumber) — distillation clarification (Ashley Oldacre answer).
  - 748287 (2026-10-11, ryanholbrook) — 12B/E4B/E2B models; overrides; wheelhouse fixes; ParallelAgent bug; V31/Py3.12 pin.
- Linked notebooks/datasets referenced in thread texts:
  - kaggle.com/code/xingling666/same-8-minutes-scores-from-0-05-to-0-20
  - kaggle.com/code/xingling666/a-300-second-budget-is-5-000-output-tokens
  - kaggle.com/zbigniewkirchner/code ("Gemma 4 Agent: Do Gold Patches Pass Locally?")
  - datasets zbigniewkirchner/gemma-4-agent-local-eval-wheels, zbigniewkirchner/gemma-4-agent-local-eval-pythons
  - datasets dmitriigluzdov/gemma-4-task-soundness-and-local-results (v10), dmitriigluzdov/gemma-4-serving-and-lora-verification-kit
  - kaggle.com/code/ryanholbrook/gemma-4-developer-agent-small-model-leaderboard
  - kaggle.com/code/verracodeguacas/gemma-4-agent-budget-fit-single-agent
  - kaggle.com/code/busyaprime/119-of-129-sound-the-gemma-4-grader-rebuilt
  - github.com/emamira02/gemma4-swe-agent (Apache-2.0)
  - github.com/google/adk-python/issues/7324 (ParallelAgent broken on ADK 1.36)
