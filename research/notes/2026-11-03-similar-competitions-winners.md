# Transferable Methods from Similar Agentic-SWE Competitions & Benchmarks — 2026-11-03

Research notes for `gemma-4-developer-agent` (research-only session; no code changes).
Known constraints for applicability ratings: ~8 min/task wall-clock cap on sequential scoring,
28 tool calls, 80 turns, 240 s command timeout, no full-repo pytest, `read_file` 150-line cap,
ADK 1.36 compaction drops tool calls/responses, one base model (31B main / E4B-E2B small track).

---

## 1. SWE-bench family lessons: what actually moves resolve rates

- **SWE-agent (original, GPT-4 Turbo): 12.47% on full SWE-bench / 18% on Lite.** Core findings:
  - Agent-computer interface (ACI) design is worth more than raw retrieval: +10.7 pts vs shell-only baseline; +64% relative over shell-only.
  - Actions should be simple, compact, consolidated (one edit action ≈ full multi-line edit with immediate viewer feedback). Without a proper edit interface: −7.7 pts.
  - **Edit-int guardrails (linter reject + auto-rollback on syntax errors) worth +3.0 pts.** 51.7% of trajectories had ≥1 failed edit; recovery odds drop 90.5%→57.2% after one failed edit. Failed-edit compounding is a top failure axis.
  - File-viewer window size is load-bearing: 30 lines or whole-file views both hurt (−3.7 / −5.3 pts). ~100-line windows work best — matches our 150-line cap being roughly in the good zone.
  - Most successful trajectories: create reproduction script → run python → grep/search broad → zoom in with `goto`. "Repro first, then zoom" is the dominant successful action motif.
  - Sources: https://arxiv.org/html/2405.15793v3 , https://dpsm.github.io/agent-harness-anatomy/swe-agent/

- **Agentless (three-stage, no agent loop): 32-33% on Lite, 38.8% on Verified, $0.70/task.** Decomposition lessons:
  - Hierarchical localization: repo tree + BM25/embedding fusion → top-3 files → class/function skeleton → exact edit locations. File-level localization accuracy between systems: Agentless 69.7% vs Moatless-with-Claude 78.7% — localization quality differs a lot even for top systems.
  - **Multi-candidate repair with verifier-based selection is the highest-leverage cheap add:** 40 patches/bug (1 greedy + 39 sampled). Majority-voting alone: 25.67% → + regression tests: 27.0% → + generated reproduction tests: 32.0%. If *any* of 40 patches counted, 42% would solve — selection overhead is the bottleneck, not generation.
  - Patch selection lexicographic order: fewest regression-test failures → passes reproduction test → majority vote on AST-normalized patches.
  - Generated reproduction tests only reliably validated 94/300 (ground-truth-applied check: only 94/213 reproduce-tests correctly showed "resolved") — self-generated verifiers are noisy; must run them against the *original* repo first (must FAIL on original).
  - Sources: https://arxiv.org/html/2407.01489v2 , https://github.com/OpenAutoCoder/Agentless/blob/main/README_swebench.md , https://www.chriswirz.com/reviews/agentless-llm-software-engineering-without-agents/index.html

- **AutoCodeRover (@1 19% Lite, @3 26%; 46.2% Verified in Nov 2024 with improvements; ~$0.43, 3-4 min/task):**
  - AST/program-structure-aware search APIs (search_method, search_class) beat raw string search for context gathering under tight token budgets (37k tokens/task avg).
  - SBFL (statistical fault localization using pass/fail test spectra) added +3 pts (19%→22%) without prompting changes.
  - Retry loop: patch format errors / non-appliable patches → regenerate up to 3 attempts, with linter check.
  - Explicit pass@k note: 3 runs gives +7 pts over 1 run; verifiers/generate-validate loops are the natural extension under extra time.
  - Sources: https://arxiv.org/html/2404.05427 , https://github.com/autocoderoversg/auto-code-rover

- **RepairAgent: finite-state-machine prompt shaping (Defects4J):** 3-state FSM (Understand → Collect → Fix) plus 14 repair-oriented tools; auto-revert `write_fix` if tests fail; samples up to 30 fix variants and dedupes. Key: LLMs otherwise wander into aimless exploration; the FSM resolves that under limited iteration budgets.
  - Source: https://arxiv.org/html/2403.17134v2

- **CodeR (multi-agent + pre-defined task graphs, 28.33% Lite):** hardcoded task graph plans (Reproducer → Fault Localizer → Editor → Verifier) avoid relying on LLM instruction-following/memory for the plan. Relevance: contradicts our disproven multi-agent-voting arm; the useful residue is *sequential staged prompting* (repro-first, then localize, then edit) inside one agent.
  - Source: https://arxiv.org/html/2406.01304v3

- **Moatless Tools: FSM + search/edit states; 39% on Lite with Claude 3.5 tool-call mode.** Also the SWE-Gym experiments platform (rejection sampling / verifier selection).
  - Sources: https://experiments.moatless.ai/ , https://pypi.org/project/moatless/0.0.2/

- **SWE-Search (MCTS over agent trajectories):** Monte-Carlo Tree Search + iterative refinement for SWE agents; useful only when per-task time allows multiple rollouts — not at 8 min/task.
  - Source: https://arxiv.org/html/2410.20285v6

- **Localization-only study (SWE-bench Verified, 2026):** 33M-embedding retriever gets recall@1=45.8% (floor 1%), recall@50=95.4%; gold file in top-50 for 95.4% of instances. **The floor comparison matters: at k=50 signal-to-chance is only 3.9×.** Also: promoting candidates whose filename stem appears in the issue *reduced* rank-1 hits (counterintuitive, tested). Confirms "list candidates before reading" style stages.
  - Source: https://huggingface.co/blog/RiverRider/finding-the-file-localisation-on-swe-bench-verifie

- **Multi-file analysis (Verified): 85.8% of tasks are single-file;** top-10 systems' scores drop hard on multi-file; 20 of 29 multi-file-resolved instances were actually solved with single-file edits. Goal patches usually touch 1-2 files; prioritize single-file hypotheses and targeted neighborhood greps over repo-wide exploration.
  - Source: https://jatinganhotra.dev/blog/swe-agents/2025/01/05/swe-bench-mutliple-files.html

- **Failure taxonomy (Empirical Study on Failures in Automated Issue Solving, 2025):** agent-based systems' failures concentrate in Iteration & Validation (dead loops, invalid edits, wrong validation), while non-agent systems fail earlier (localization/reasoning). I.e., agents waste effort post-localization — matching our earlier-edit finding.
  - Source: https://www.alphaxiv.org/abs/2509.13941

- **Warp on SWE-bench Verified (71%, top-5, June 2025): a single-agent single-attempt architecture was their most reliable configuration** for *both* bench and product; multi-agent/best@k explored and rejected. Key product detail: `edit_files` multi-file search/replace in one call; edit application fallback chain (exact match → indentation-agnostic match → Jaro-Winkler similarity); explicit edit-failure reasons returned to the model; earlier versions used XML over function-calls to dodge escaping bugs.
  - Source: https://www.warp.dev/blog/swe-bench-verified

- **Aider edit-format lessons (polyglot benchmark):** diff (search/replace block) format is far cheaper and slightly better than `whole` for capable models; `whole` is the fallback when models mangle diffs. For a small-model target, "easiest format the model can reliably emit" (often search/replace with generous matching) beats token-optimal formats. Also: reasoning-heavy models do worse at precise string matching (whole-file better in their testing for some).
  - Sources: https://aider.chat/docs/leaderboards/edit.html , https://github.com/Aider-AI/aider/blob/main/aider/website/docs/more/edit-formats.md , https://aider.chat/docs/benchmarks.html

---

## 2. Small/economy-model SWE agents

- **SWE-Protégé (Feb 2026, Qwen2.5-7B, 42.4% Verified Pass@1 under SWE-agent):** small models trained via SFT+RL with rare expert calls. Relevant non-training observations: SLM failure mode is *degenerative action loops* (31% of trajectories had ≥10-step repeated action runs); loop-aware interventions matter more than raw capability for small models. Our E17-equivalent: thinking disabled dropped 39.5%→17.8% — thinking+thinking-summaries are required infrastructure for usable small-model agentic behavior.
  - Source: https://arxiv.org/html/2602.22124v1

- **SWE-Gym (OpenHands trajectories): 7.0%→20.6% on Verified with 32B fine-tune on just 491 trajectories; verifier with best-of-16 selection → 32%;** selection-via-verifier gives more than +1 rollouts of raw sampling. For us: a *heuristic* verifier (regression tests + repro test) is the no-training version of this. On-policy trajectories improved over off-policy — our own public/failed-trajectory pool can seed cheap "what-not-to-do" context or SFT data.
  - Source: https://atlas.scime.ai/paper/46530/training-software-engineering-agents-and-verifiers-with-swe-gym , https://arxiv.org/abs/2412.01993

- **SWE-smith / SWE-agent-LM (32B → 40.2% Verified, 7B → 17-18%):** environment-first synthetic task generation (bug-injection by LM modify/rewrite, AST transforms, combining bugs, PR reverts; keep bugs that break ≥1 test). Applied to us: the same machinery can generate *practice* tasks from the public 129-task repos for local eval tuning — task-difficulty classifier ("easy/medium/hard") is available off-the-shelf.
  - Sources: https://arxiv.org/html/2504.21798 , https://github.com/SWE-bench/SWE-smith , https://john-b-yang.github.io/swe-smith/

- **R2E-Gym (32B → 34.4% Verified):** procedural environments + **agentic test generation** (runtime tests woven into environments); evidence that *test-time test generation* improves agent self-checking without a full verifier model.
  - Source: https://arxiv.org/html/2504.07164

- **DeepSWE-Preview & ENTROPO-KTO, SWE-AGILE on Qwen3-8B/14B:** those all land 15-30% on Verified while plain `Qwen2.5-Coder-7B-Instruct` scores ~0 out-of-the-box in bench contexts; published equivalent numbers for Gemma-4 org models do not exist publicly. Main lesson: **the hoop is harness-level: 7B-class non-RL models fail from looping + edit-format errors, not from knowledge.**
  - Source: https://www.sota2.com/research/sota/software-engineering-on-swe-bench-verified-success-rate-percent

- **Same model, different harness (Oct 2026 study):** scores mostly held across three harnesses on 447 tasks but *cost	wall-clock moved 3×; on a 45-task hard subset switching harness flipped ~13% of task outcomes* — i.e., harness-level gains are small-aggregate but task-flipping real; be careful comparing identical-score prompts across harnesses.
  - Source: https://dev.to/gabrielanhaia/same-model-different-coding-agent-harness-scores-mostly-held-cost-moved-up-to-3x-31o1

---

## 3. Kaggle `gemma-4-developer-agent` competition specifics (public threads, Oct 2026)

- **ayuraj's 32-B40 sweep (thread 746250), 129-task local eval:**
  - Temperature 0.4 and 1.0 tied with 51/129; reference (T=0.2) 48; T=0 worst. Thinking budget 2048 (+2), 4096 baseline, 6144 no gain.
  - **Thinking disabled: 23/129 (vs 48-51) — biggest single knob on tempo (17.8% vs ~39%).** Thought summaries disabled also loses ~11-14 tasks (35 vs 51 at T=1.0).
  - Time-cap sweep: 15 min→54, 20 min→49, 60 min→51, 10 min→46, 6 min→37 — diminishing returns above ~10-15 min; on Kaggle ~5.5 min/task budget, expect the low end of that curve.
  - Graph tools (semantic search, neighbors, subgraph): all 21 semantic searches returned empty; no gold-file hit before first edit; cost +0.76 min median runtime, −5 tasks. Local graph-localization study: exact-symbol seeds + 2-hop expansion covers edit-site within 2 hops for 47.9% of tasks vs 14.5% Hit@5 TF-IDF — but the useful signal was exact identifier strings from grep, not free-text semantics.
  - Lexical grep-on-issue-text study (thread 746250 comment): single-identifier grep hits a gold-edited file 30% of the time; grep+BM25 fusion 61% top-5 / 74% top-10; **35 of 128 issues contain no code identifier at all** (just merged-PR titles).
  - Halving tool budget 50→25 calls: −29% runtime, −14 tasks. Tool budget matters proportionally.
  - Sources: https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/746250 , /747857 , https://www.kaggle.com/code/hitarthjain0/gemma-4-agent-can-grep-find-the-bug , https://www.kaggle.com/code/alikalwar/code-graph-bug-localization-benchmark-gemma-4-pap

- **Teacher comparison (thread 747168, 124 public tasks, gold-fixable setup):**
  - GPT-4/5-class teachers (DeepSeek V4 Pro, Qwen3.6-27B) only +4-5 tasks over Gemma 4 31B *in the same harness*.
  - 19 of 123 tasks (15%) flip between two identical passes of the same config. 60 tasks fail both Gemma passes; teachers combined solve just 10 of them; **48 solved by nobody**. Union of all 4 runs: 73/123.
  - Interpretation: ceiling set by harness/context/budget/task-description quality, not model strength; teacher distillation offers few extra solves.
  - **Variance + ablation budget answer: spend submissions on expected multi-task effects (thinking on/off, time cap, tool budget, top-level tool selection), not prompt micro-tweaks; resubmit identical configs occasionally to measure own noise.**
  - Sources: https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/747168

- **YT-frame timing study (comment in thread 752848, 163 runs):** gold file opened by call 2-3 in ~84% of runs, but **first edit lands at ~106 s in solved runs vs ~183 s in failed runs; post-edit time ~80 s in both.** Prompt rules to edit earlier are mostly ignored → this is a *structural* harness problem (adjacent EDI/spec prompt layer), matching the "known lever" of early best-guess edits.
  - Source: https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/752848

- **Leaderboard reality (threads 748051, 752848, LB ask):** public best ~0.24-0.29; one GM (#1 PM-ish) notes nobody has broken 0.24 reliably for weeks. Forum consensus: same-config submissions flip 13-15%; multiple LB distributions explainable as binomial noise around a couple of means. LoRA/post-training suspected as what separates 0.18→0.29; several high-rank users report failing to get gains from skills, subagents, or prompt repos.
  - Claimed rotation: Konwinski Prize Kaggle 2025 winning 9/120 (<8%) puts ours in similar territory and "0.31 reachable".
  - Sources: https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/748051 , /752848 , https://www.kaggle.com/competitions/konwinski-prize

- **Harness gotchas (refs across threads):**
  - `run_command` blocking event loop under concurrent multi-task eval processes; run one task per process.
  - `edit_file` with `"""` in `old_string` sometimes mangled by vLLM gemma4 tool-call parser → 27×-identical retry loops; rejected calls don't hit the tool-call cap but can cost the whole time budget.
  - Tool results double-JSON-encoded, wall of backslashes; read_file 150-line cap; known compaction drops tool calls/responses.
  - Sources: https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/744272 , /744354 , /746480 , /746250

---

## 4. Terminal-Bench style agentic contests (closest analog to "sequential tasks under wall-clock")

- **Warp #1 on Terminal-Bench 0.1.1 (52%, +9 pts over next):** model fallback chain on malformed tool calls; long-running subprocess control so the agent never burns wall-clock waiting on a *"hung* pty"; **`todo_write/edit` forced into every plan** ("forces more initial reasoning; updated as assumptions change"). Single-agent architecture emphasized.
  - Source: https://www.warp.dev/blog/terminal-bench

- **Droid #1 on Terminal-Bench (58.8%, Sep 2025):**
  - Three-tier prompting: tool descriptions (high-level) / system prompts (behavioral constraints) / runtime hints (near-turn instructions).
  - **Tool reliability is the #1 bottleneck: complex tool schemas exponentially increase error rates** — trimming to essential tools with simple schemas gave multiplicative gains (matches our known lever of native tools; matches our 28-call cap environment).
  - **Make the LLM aware of tool/session runtime; short default timeouts rank *up*, not down;** agent explicitly opts into long timeouts when a command needs them. Better performance from failing fast (matches our 240 s sub-cost cap).
  - State-mutation-in-context: "todo hook" writes accumulated state so reminders at the "newest position in context window" are auto-refreshed (called out as a binding issue for long sessions — modeled on the "LLMs pay attention at end of context" finding).
  - Ripgrep-backed grep tool implementation.
  - Source: https://factory.com/news/terminal-bench

- **TODO-for-AI on Terminal-Bench 2.1 (91.0%, Sep 2026)** beats Claude Code / Codex runs on the *same* model (Opus 5.5) at the same machine: minimal tool surface (one bash + one cat-image tool), tiny first-call prompt (~1.4k tokens), rerun variance σ≈3 tasks.
  - Source: https://todofor.ai/blog/terminal-bench-2-1-methodology

- **Custom GLM harness on local TerminalBench subset (blog, 2026):** 5 layers worth copying:
  1. Entry-point discovery pass (cheap sub-agent or scripted) before main agent — 3-4 files that matter; save the expensive first turn.
  2. Runtime-controlled thinking budget: big at start, floor during execution, spike on test-failure events.
  3. Todo-write enforcement in the harness — refuse tool if no state update (context-loss killer).
  4. Full trace filesystem (uncompressed buffer of all tool results; agent can `grep .traces/`) — recovery from lost context/compaction.
  5. Subagent parallelization for cheap verifications.
  - Source: https://pragnyanramtha.dev/blogs/how-i-built-a-custom-harness-to-beat-the-terminalbench-leaderboard-using-glm

- **Terminal-Bench 2.0 harness sensitivity: 31% of v2.0 tasks were defective; task fixes alone moved a model +12 pts.** Task-pool defects and scorer variance are real: confirm our local gold-solvable panel before any attribution of harness improvements.
  - Sources: https://codepress.dev/benchmarks/terminal-bench-2 , https://blog.primeradiant.com/terminal-bench/

- **Antigma comment (Terminal-Bench ranking row):** documented reasoning-effort-downgrading when the trajectory is already known — evidence that reasoning effort is a resource knob that strong players modulate rather than fix.
  - Source: https://antigma.ai/blog/2026/03/13/terminal-bench

---

## 5. Time allocation / budget strategy under sequential per-task caps

- **Konwinski Prize (Kaggle 2025, 120 single-PR tasks, ~10-min each):** winning agent solved 9/120; in all top entries the limiting factor was per-task wall-clock; community lesson: **"resolve-rate vs time" curves are heavy-tailed — most tasks are solved either <2 min or not at all;** cheap deterministic submission beats agonizing on a task.
  - Source: https://www.kaggle.com/competitions/konwinski-prize

- **Anytime-algorithm theory framing (sequential redistribution of solving phases under a fixed budget):** core takeaways that transfer:
  - F²IRS-style phase ordering (cheap accurate steps early, e.g., BM25/embedding localization *before* any expensive reasoning).
  - **Racing/capping pattern (SPC, "Procrastinating with Confidence"): try at a small cap; if a task exceeds its cap at deadline "d", defer and pivot (like solver run-time caps)**. Applied to us: a per-task "first-attempt cap" ~5-6 min with any remaining budget going to a second cheap pass only on tasks that "always fail fast" classifiers say are easy.
  - Sources: https://hochbaum.ieor.berkeley.edu/html/pub/PBO-anytime-CAOR2024.pdf , https://lacuna.tiptreesystems.com/work/procrastinating-with-confidence-near-optimal-anytime-n6z3 , https://adbjesus.com/publications/jesus2020algorithm.pdf

- **"Failures in automated issue solving" (2509.13941) framing:** agents spend failing-iterations on the wrong abstraction — fix via spec-level guidance (issue→hypothesis/steps) and abandoning invalid edit loops (~same lever as our known "early best-guess edits + budget discipline").
  - Source: https://www.alphaxiv.org/abs/2509.13941

- **Generate-and-validate with cap discipline (Agentless):** when a patch fails validation, restarting with a *different localization hypothesis* beats retrying the same hypothesis with more samples. Under 8 min this translates to: give up on a failed hypothesis fast (no third same-fix retry) and instead change the edit site.
  - Source: https://arxiv.org/html/2407.01489v2

- **Patch-apply failures are a top score killer** from multiple independent sources: SWE-agent (linter gate, +3 pts), Warp (fallback match chain: exact → indentation-agnostic → Jaro-Winkler; tool_*-error messages returned to model), Aider ("Well-formed edit %: 100%" as the top metric to protect), and our own gemma4 tool-call parser mangling `"""`. If the tool-call goes out but doesn't apply, the *whole budget* is lost, not one call.
  - Sources: above, plus https://www.warp.dev/blog/swe-bench-verified

---

## 6. Technique → applicability to our harness

Ratings: **High** = likely +tasks with our constraints; **Medium** = worth a panel arm; **Low** = blocked or already-disproven. Our disproved arms (multi-agent voting, generic trajectory SFT, disabling thinking, full-repo pytest, graph-only navigation, ParallelAgent) are excluded from promotion by rule; noted where relevant.

| # | Technique | Source | Applicability | One-line reason |
|---|---|---|---|---|
| 1 | Structural/forced early-edit stage (fail→default best-guess edit early; fail≈go) | internal 163-run data | **High** | Biggest measured differentiator (~106 s vs ~183 s first-edit) and prompt-only rules are being ignored |
| 2 | Trace filesystem / write-through scratch notes (agent can grep its own trace) | terminal-bench custom harness | **High** | Directly addresses ADK 1.36 compaction dropping tool calls/responses; cheap and additive |
| 3 | Edit-failure machinery (failure reason, indentation-agnostic / fuzzy match fallback, guided retry) | Warp, SWE-agent lint gate | **High** | Our emitted-but-mangled edit calls (e.g. vLLM gemma4 parser bug on `"""`) are a documented score killer; needs tool-layer wrapper, not prompt |
| 4 | Runtime-aware budget hints + short-default timeouts + fail-fast | Droid | **High** | We are wall-clock-bound; runtime hints are pure prompt/tool-output changes |
| 5 | Todo/state-write enforcement (only refreshes tail context) | Warp/Droid/GLM harness | **High** | Cheap insurance vs context loss; small models degenerate faster without state renewal |
| 6 | Diff/search-replace edit format for small models (easiest reliable emit, not token-optimal) | Aider | **Medium** | Overlap with (3); no measured evidence which format wins for our 28-call budget |
| 7 | Regression + repro-test verifier on candidate patch before submit | Agentless | **Medium** | Respects our "no full-repo pytest" rule: a targeted FAIL-PASS file + curated unittest sets are cheap (~1 call) and prevent zero-patch submissions |
| 8 | 2048-4096 thinking budget + summaries (never off) | ayuraj E15/E17/E18 | Already known | Internal validation; lock in config (keep as regression test in submissions) |
| 9 | Two-attempt-per-task split (attempt1 ~5-6 min cap; attempt2 only on easy-classified leftovers) | Anytime algorithm theory / SPC | **Medium** | Given 8-min single cap, re-attempt is often dominated by budget; classifiers unreliable at this N |
| 10 | Localization-first grep/BM25 fusion before file reads (grep+issue BM25) | hitarthjain0 study, Agentless, AutoCodeRover | **Medium** | We have grep but not reusable ranking; worth one extra tool call per task |
| 11 | Tool-schema simplification (fewer args, terse docs, drop marginal tools) | Droid | **Medium** | Directly aligned with our evidence that removing get_code_subgraph helped |
| 12 | Test-first patch validation inside the session (write FAIL→[repro] then patch to PASS) | CodeR Plan D, SWE-bench F2P | **Medium** | High value but eats 2-4 calls; automate: repro single-file generated test, targeted pytest (not repo) |
| 13 | Per-repo entry-point discovery (one tool ls pass at start, not thinking) | GLM custom harness | **Medium** | Neutral; may cost a call but rarely saves wall-clock at our scale |
| 14 | Reasoning-effort modulation (hard→xhigh, easy→low) | Antigma | **Low** | No measured evidence at our task N; single model enforced |
| 15 | MCTS / best@k / verifier voting over trajectories | SWE-Search, SWE-Gym | **Low** | Blocked: 8-min cap fits one attempt; verifier model not available (one base model) |
| 16 | Graph-only navigation | Disproven | **Low** | Already in failure log; expensive, useless for our tool set |
| 17 | Full-repo pytest | Disproven | **Low** | Time-cost and our failure log |
| 18 | Multi-agent voting / ParallelAgent | Disproven | **Low** | Already in failure log |
| 19 | LoRA SFT on trajectories | Ayush/others | **High (as separate research arm)** | Separate from harness work; bounded by local 4xL4 GPU budget; top ranks likely post-trained |

---

## 7. Competition-specific environment cautions (do-not-break list, transferable pattern)

- **swebench `-wheelhouse` and hidden-dependency pitfalls** are a mechanical score killer across datasets (we see `inline_snapshot`, `rich`, FastAPI deps). Evaluator-side: always run a `--gold-only` pass and compare only the gold-solvable pool (internal rule already).
  - Sources: https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/751487 , /747248 , /745775

- **12 h wall-clock = 120 × (cap + ~0.5 min setup/verify) + ~15 min; submissions going over "error" the whole run.** Treat gallery/cap as a *hard* runtime obligation, not an accuracy knob to tune upward on the scorer.
  - Source: https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/746250 (Oleksii Zhukov comment)

- **Smoke-check mechanism before any LB submission** (already in AGENTS.md: build_submission + official compile; proven budget 8/28/80/240).
  - Sources: our AGENTS.md + thread 747740 (submission queue mechanics)

---

## 8. Top 10 transferable techniques ranked by expected +tasks (our judgment, not measured)

| Rank | Technique | Expected +tasks (52-panel) | Confidence | Notes |
|---|---|---|---|---|
| 1 | **Structural early-edit stage** (harness/tooling-first edit trigger, not prompt-only; fail → auto best-guess edit near gold file) | +2 to +4 | High (measured internally: 106 s vs 183 s gap) | Endpoint = solve "already localized but didn't edit" tasks |
| 2 | **Trace filesystem** (write-through notes + grep-able trace dir) | +1 to +3 | Medium | Directly chips at compaction damage; cheap |
| 3 | **Edit application robustness** (fuzzy match chain, machine-readable failure reasons, dedupe/retry-loop guard on identical failed calls) | +1 to +4 | Medium-High | Empirically our emitted-but-not-applied edit losses are significant (vLLM gemma4 parser bug + failed-edit compounding) |
| 4 | **Runtime-aware hints + short default timeouts + fail-fast guidance in prompt & tool docs** | +0.5 to +1.5 | Medium | Wall-clock is the binding constraint; Droid documented this as a top lever |
| 5 | **State-refresh "todo" hook** (visible reminder in context tail) | +0.5 to +2 | Medium | Cheap; small-model-loop mitigation; complements traces |
| 6 | **Grep+BM25 fused localization map** (single tiny pre-step before reading files) | +0.5 to +1.5 | Medium | Internal study: 74% top-10 file recall vs 30% first-grep; format as tool output |
| 7 | **Targeted regression + repro verification pre-submit** (only targeted FAIL→PASS file, not full-repo) | +1 to +2 | Medium | Only if added calls fit the 28-call budget; abort mid-way if not |
| 8 | **Tool-schema pruning & prompt simplification** (fewer args, terse docs, no graph tools) | +0.5 to +2 | Medium-High | Matches our own "remove get_code_subgraph" arm and Droid's core claim |
| 9 | **Drop-abort heuristics** (no third same-hypothesis edit retry; instead re-localize once, then accept-best patch) | +0.5 to +1.5 | Medium | tied to why-Agents-fail in (2509.13941) |
| 10 | **Budgeted 2-pass fallback on same task** (5-6 min first pass, ~2-3 min cheap second pass only on classifier-identified easy-leftover tasks) | +0.5 to +1 | Low-Medium | Uncertain; only worth it if pass-1 median is below cap (measure!) |

Note on expected value: run-to-run SD of our own 52-task panel is ~1.5-2.2 tasks (AY benchmark thread-level noise). Ranks 1-3 are the only ones with a plausible 2-4 task gap; ranks 4-8 should be batched as a single submission arm rather than micro-ablated (1 call budget matters more than her).

---

## 9. Addendum — fresh web sweep 2026-11-03 (18 searches; validates and extends sections 1-5)

### Ecosystem / localization / edit formats
- **AutoCodeRover transcript analysis (2026 traceability study):** SWE-agent writes reproducers on 82-93% of tasks vs Agentless 98-99%; **reproducer overfitting (passes repro, still unresolved) is 18-30% for SWE-agent vs 4-5% for Agentless** — reproducers can actively mislead both agents and pipeline selection. Repro-trigger rate only 41-57%. Caveat before promoting a generated-repro-test gate: verify the repro fails on the ORIGINAL repo and passes only after the edit.
  - Source: https://arxiv.org/html/2506.08311
- **Localization granularity study (Fujitsu, 2026, Qwen3-Coder-30B repair):** under *perfect* localization, function-level granularity beats line-level and file-level (43.6% vs lower rates at other granularities), and even perfect localization does not guarantee repair — task-dependent. Maps to our grep+read protocol: pull the whole function span around hits, not 2-line context.
  - Source: https://arxiv.org/pdf/2604.00167v1
- **OrcaLoca (issue-localization agent):** improved localization alone (with Agentless-1.5 repair reused) lifted resolve rate from ~34.7% to 41% on Lite; file/function match rates correlate strongly with resolve rate — localization is the multiplier.
  - Source: https://arxiv.org/pdf/2502.00350
- **SWE-Edit (EMNLP 2026): edit-format failures are a first-order, overlooked score killer** — even frontier models show non-trivial format-error rates on Aider Polyglot; GRPO-on-Qwen3-8B adaptive find-replace/whole-file-rewrite selection cut agent cost 11.8%; an adaptive "choose edit format per situation" policy is learnable and valuable for small models.
  - Source: https://aclanthology.org/2026.findings-emnlp.485.pdf
- **Aider principles (re-confirmed):** choose a *familiar* format (training-data prevalence), *simple* (no escaping/line-numbers/counts); udiff fixed GPT-4-Turbo "lazy coding" (20%→61% on laziness bench); search/replace blocks are the practical default; `whole` fallback for small models.
  - Sources: https://aider.chat/docs/unified-diffs.html , https://aider.chat/docs/benchmarks.html
- **Architect/editor split (aider):** separating reasoning from editing raised SOTA on their editing bench (o1-preview + DeepSeek editor 85.0% vs 79.7% baseline). Residue for us under commit-to-internal-thinking: a two-turn prompt structure (plan turn → edit turn) inside one agent session is legal and cheap.
  - Source: https://aider.chat/2024/09/26/architect.html
- **Mini-SWE-agent (100-line, bash-only, no tool-calling API): >74% Verified with frontier models.** Radically simple harness ≈ frontier performance; tool-calling schemas are NOT required. Validates our minimal text-protocol direction; invest in decision rules/prompts, not exotic tooling.
  - Source: https://github.com/SWE-agent/mini-SWE-agent
- **SWE-bench Live:** SWE-agent GPT-4.1 pass@1 16.2% avg vs pass@3 21.7%; resolves flip run-to-run — resample/accept-variance logic matters even at frontier.

### Small-model resolve-rate anchors (for expectation-setting, not copy-paste)
- SWE-bench Verified open-model anchors (2025-2026): Qwen2.5-Coder-32B raw in OpenHands = 6.2%; after targeted SWE-SFT/RL the *same base* reaches 20.6% (SWE-Gym) → 61.4% (SWE-Master-32B, R2E-Gym harness, +TTS@8 = 70.8%). Qwen3-Coder-30B-A3B ≈ 60.4-61.7%. DeepSWE-32B 42-58%. Devstral-Small-24B ≈ 46.8-56.4%.
- **Gemma-3-27B agentic anchor: 11.4% SWE-bench Pro, 4.9% Aider Polyglot, ~0 on Verified from public sources** — Gemma-family agentic-SWE data is nearly nonexistent; our published "SWE-agent-LM-7B→17-18%" style numbers are the closest proxy. E4B/E2B expectations must be set from harness work, not model cards.
- Sources: https://www.swebench.com/verified.html , https://llmrun.dev/benchmark/swe-bench-verified , https://arxiv.org/html/2602.03411v1 (SWE-Master), https://modeligent.com/models/gemma-3-27b-it , https://huggingface.co/google/gemma-3-27b-it

### Test-time scaling / resampling (bounds what 8-min × 28-calls can buy)
- SWE-Master 32B: pass@1 61.4% → TTS@8 70.8% → pass@8 76.2% (Verified): verifier-selected resampling is worth roughly a +9pt→+15pt *upper bound* on our panel but costs a full extra rollout per sample — infeasible per task under sequential scoring; feasible only as 1 cheap second localization hypothesis per task.
- Agentic Rubrics best@16 with an execution-free rubric verifier: 40.6% (generator 33.6% random) — a *judge* adds ~7pt at 16 rollouts; not available to us (one base model), but a lightweight self-rubric in thinking text is free.
- SWE-Replay: naive best-of-10 → +3.8% at −17.4% cost via replay/step-selection; random patch choice among 10 rollouts keeps 56% — i.e., most sampling value is destroyed by poor selection. Under our budget the lever is *not sampling*, it is *not wasting* the first rollout.
- Sources: https://arxiv.org/html/2602.03411v1 , https://arxiv.org/pdf/2610.09633 (SWE-Review), https://arxiv.org/pdf/2601.22129 , https://aclanthology.org/2026.acl-long.697.pdf

### Competitions / wall-clock / time allocation
- **Anthropic "Quantifying infrastructure noise" (Feb 2026): agentic coding evals swing several percentage points from infra config alone** (6pt gap on Terminal-Bench 2.0 max-vs-min resources; temporal/day-of-day noise on top; per-run binomial CI 1-2pt even before infra). Directly validates our AGENTS.md evidence rules: 3+ runs, identical 4xL4 config for promote/demote decisions, never a single-LB-draw promotion.
  - Source: https://www.anthropic.com/engineering/infrastructure-noise
- **Long-Horizon-Terminal-Bench: timeouts dominate — 79% of all unresolved runs were budget expiries** (vs ~6% harness errors); and among early exits, "false finishes" (stopping before verifier-satisfied) at high reward are common. Our analogous failure shapes: run out of 8 min with no patch, or submit_patch early without targeted-test verification. Both should be instrumented per-task in trajectory logs.
  - Source: https://arxiv.org/html/2607.08964v2
- **Terminal-Bench timeout-integrity episode:** a top submission had silently raised per-task timeouts, which changed task difficulty; leaderboard required resubmission. Correct time budget discipline is graded invisibly — keep the proven 8-min cap; never bake extra seconds into the artifact, only into local eval.
  - Source: https://www.tbench.ai/news/leaderboard-integrity-and-timeouts
- **TimeSeriesGym finding: giving agents wall-clock *reminders* made submissions worse** — they rush toward solutions at the end; extra resources (12h, 150 steps) did NOT improve success on hard tasks. Transfer: do not spend calls on time-awareness prompting; spend on a *staged* plan with a hard "switch to submit-mode" trigger.
  - Source: https://arxiv.org/pdf/2505.13291
- **AI21 budget-aware execution:** ~50% of SWE-rebench tasks resolve at low effort (heavy-tailed difficulty); "Cascade with early stopping" saved 44% compute and a Resolve-Now/Resolve-Later classifier gates extra rollouts. Under our fixed per-task envelope the transferable residue is: detect "resolved-quickly" trajectories fast and redirect leftover seconds to the *next* most-likely-failing hypothesis rather than meandering.
  - Source: https://www.ai21.com/blog/improving-best-of-n-with-budget-aware-execution-for-swe-agents
- **AI21 Maestro structured plans:** replacing free-form ReAct with a fixed step-plan (analyze → repro script → edit → re-run script → edge cases → submit) beat ReAct at equal horizontal scale. Word-for-word matchable to our known levers (fixed 6-step plan, submit_patch last).
  - Source: https://www.ai21.com/blog/test-time-compute-swe-bench
- **SWE-Effi (resource-constrained effectiveness):** agent "token snowballs" (cost grows while resolve does not) — the top recommendation is explicit budget-management / early stopping when stuck, and AUC-of-resolve-vs-budget scoring as the honest metric for agent AB tests (closer to what the 52-task panel + 12h envelope actually measures than plain resolve rate).
  - Source: https://arxiv.org/abs/2509.09853
- **Wall-clock budget mechanics (agent-loop engineering):** with hard wall-clocks, tool/child timeouts must be *clamped to remaining budget* so one late command cannot consume the deadline after the budget has essentially passed; deadlines should be absolute, not per-call. Our 240 s command cap independently bounds this, but the per-task wall-clock check must live in the harness loop, not only at the cap.
  - Source: https://woop-code.vercel.app/docs/adr/0001-wall-clock-budget-for-the-agent-loop
- **Hermes-agent issue (tool-deadline clipping):** a generic 420 s tool deadline silently truncated implausible long commands and the agent re-issued them 3-4×, wasting ~28 min with no work done — retry-with-longer-timeout loops are a real under-timeout-budget failure mode seen in the wild.
  - Source: https://github.com/NousResearch/hermes-agent/issues/117906

### Addendum deltas to the applicability table (section 6)
| # | New / updated technique | Applicability | Reason |
|---|---|---|---|
| A1 | Repro-test caution: verify repro FAILS on original repo before trusting its pass signal | **High** | Overfitting-to-repro is 18-30% in agent harnesses; ours would silently zero tasks |
| A2 | Abrasive "switch to submit-mode" trigger (fixed think→edit→test→submit stage plan, Maestro style) | **High** | Direct match to our early-best-guess lever and 106s/183s first-edit gap; pure prompt/scaffold |
| A3 | Stagnation abort (same canonical action ≥3×/8 calls → forced pivot to alternate hypothesis or early submit) | **High** | SWE-Protégé: 31% of small-model trajectories = degenerate loops; exactly our E-track risk |
| A4 | Clamp per-call timeout to remaining wall-clock; harness-side deadline check each turn | **Medium** | Protects the 8-min envelope from single-command overruns; tiny code change |
| A5 | Function-span reads after key grep hits (whole function, not 2-line context) | **Medium** | Fujitsu granularity study: function-level context gives highest repair rate |
| A6 | Single cheap second hypothesis per task only if first targeted test fails fast (<2 min in) | **Medium** | 1/1.5±0.6 tasks = SWE-Master TTS delta truncated to one extra attempt |
| A7 | Time-awareness prompting | **Low** | TimeSeriesGym: time reminders make agents rush and stop earlier without gains |
| A8 | Best-of-N sampling / judge | **Low** | Blocked by sequential scoring + single-base-model rule; 8-min cap fits one rollout |
| A9 | Multi-run AB promotion hygiene (infra-noise aware) | **Process** | Confirms 3-run/CI-excluding-zero promotion rule; identical infra for all arms |
