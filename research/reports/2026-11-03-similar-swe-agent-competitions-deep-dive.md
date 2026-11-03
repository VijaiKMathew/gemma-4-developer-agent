# Deep Dive: Similar SWE-Agent Competitions, Benchmarks & Winning Methods

**Competition:** [gemma-4-developer-agent](https://www.kaggle.com/competitions/gemma-4-developer-agent) — Featured, $75k, final deadline 2026-12-02
**Metric:** SWE-bench-style resolution rate (patch applies + targeted pytest passes), public = solved/58 (~120 hidden tasks, sequential, 12 h total)
**Our constraints:** ~8 min/task wall-clock, 28 tool calls / 80 turns / 240 s command cap, `read_file` 150-line cap, no full-repo pytest, ADK 1.36 (compaction drops tool calls/responses, `ParallelAgent` broken), single base model (31B main / E4B-E2B small track).
**Full raw findings with source URLs:** `research/notes/2026-11-03-similar-competitions-winners.md`

---

## 1. Cross-ecosystem mapping to our harness

| System / Event | Core proven lever | How it maps to our bundle |
|---|---|---|
| **SWE-agent** (12.5% Verified GPT-4 era) | ACI design beats retrieval: edit-guardrails +3 pts; 100-line file views optimal | Our 150-line read cap is in the good zone; add a lint/compile gate on edits (editor already compiles — keep it as non-negotiable) |
| **Agentless** (32% Lite →38.8% Verified) | Multi-candidate repair + verifier selection: 25.7→27.0→32.0% via regression + repro tests | Feasible residue: one targeted FAIL→PASS pytest run before `submit_patch` (~1 call) |
| **Warp** (71% Verified, top-5; #1 Terminal-Bench) | **Single-agent, single-attempt was their most reliable config**; edit fallback chain exact → indentation-agnostic → Jaro-Winkler; machine-readable edit-failure reasons | Directly adoptable at the tool layer; matches our heredoc editor's uniqueness fallback — extend it |
| **Droid** (#1 Terminal-Bench 58.8%) | Simple tool schemas >> rich ones (exponential); short default command timeouts rank *up*; runtime-aware agent | Our 4-tool set + 60/120 s command caps already follow this; stay terse |
| **Maestro (AI21)** | Fixed 6-step plan (analyze → repro → edit → re-run → edge → submit) beats free ReAct at equal scale | Re-structure system prompt as a fixed stage plan with a hard submit-mode trigger |
| **Mini-SWE-agent** (>74% Verified, 100-line bash harness) | Radical simplicity ≈ frontier performance | Validates our minimal 4-tool line; invest in prompts/decision rules, not exotic tooling |
| **Konwinski Prize** (closest Kaggle analog: 120 tasks, ~10 min each) | Heavy-tailed solve curve — most tasks resolve <2 min or never; cheap deterministic fallback beats agonizing | Supports early-abort + "accept best patch" discipline and 2 decorrelated finals |
| **SWE-Protégé** (Qwen2.5-7B 42.4%) | Small models fail via degenerate loops (31% of trajectories had ≥10-repeat runs); thinking+summaries are required infrastructure | Locks `include_thoughts: true` + a stagnation-abort rule for the E4B/E2B track |
| **AutoCodeRover / Orchid-line** | AST/search API localization + SBFL +3 pts; patch-format retry ≤3 with linter | Our `localize.py` (AST+BM25+RRF) is competitive; keep retries bounded |

## 2. Quantified anchors for expectation-setting

- Teachers barely beat us **in-harness**: DeepSeek V4 Pro 58/124, Qwen3.6-27B 59/123 vs Gemma-4-31B 54/124 (25 min/50 calls) — the harness, not model strength, is the ceiling (thread 747168).
- **15% flip rate** between two identical passes; union of 4 runs 73/123 → treat LB deltas <2 tasks as noise.
- Localization: single-identifier grep hits gold file 30%; **grep+BM25 fusion 61% top-5 / 74% top-10**; 35/128 issues have no code identifier at all.
- **First-edit timing**: solved runs edit at ~106 s vs ~183 s failed (163-run study, thread 752848) — prompt rules to "edit early" are ignored; this is structural, not motivational.
- Function-level context (whole function span, not 2 lines) gives the highest repair rate under budget (Fujitsu granularity study).
- Infra noise alone swings agentic evals ~6 pts (Anthropic) → our 3-run/CI-excluding-zero promotion rule is mandatory, not optional.
- Repro-test overfitting is 18–30% in agent harnesses (passes repro, still unresolved) — any repro gate must verify the test FAILS on the original repo first.

## 3. Top 10 transferable techniques, ranked by expected +tasks (52-task panel)

| Rank | Technique | Expected +tasks | Confidence | One-line implementation in our bundle |
|---|---|---|---|---|
| 1 | **Structural early-edit stage** | +2–4 | High (measured 106 s vs 183 s) | Harness-inserted "make best-guess edit" checkpoint at call ~3–10, not a prompt plea |
| 2 | **Trace filesystem** (write-through grep-able tool-result buffer) | +1–3 | Medium | Skill writes tool outputs to `.traces/`; free recovery vs ADK compaction loss |
| 3 | **Edit-application robustness** (fuzzy chain + failure reason + identical-call retry guard) | +1–4 | Med-High | Extend `edit.py` fallbacks; reject identical failed call (parser bug resends up to 27×) |
| 4 | **Fixed stage plan + hard submit-mode trigger** (think→edit→test→submit) | +1–2 | Medium | Rewrite system.md as 6 steps; T−90 s forces finalize+submit |
| 5 | **Targeted regression+repro pre-submit validation** *(verify repro fails pre-edit)* | +1–2 | Medium | 1 call: FAIL→PASS targeted pytest before `submit_patch`; abort if out of calls |
| 6 | **Stagnation abort** (≥3 identical canonical actions → pivot or submit) | +0.5–1.5 | Med-High | Call counter in prompt/skill; alternate-hypothesis instruction |
| 7 | **Grep+BM25 fused localization map** before file reads | +0.5–1.5 | Medium | `localize.py` already does this — ensure the agent runs it as step 1 in every session |
| 8 | **Runtime-aware hints + clamped call timeouts** | +0.5–1.5 | Medium | Per-call timeout = min(240 s, remaining budget); deadline check in loop |
| 9 | **Function-span reads** after key grep hits | +0.5–1 | Medium | Lesson in system.md: read the whole function range, not line-window probes |
| 10 | **Multi-run promotion hygiene** (3+ runs, identical 4xL4 config) | protects 1–2 | Process | Already codified in AGENTS.md — enforcement is the gap |

**Batching guidance:** ranks 1–3 are the only plausible +2-task cluster — test them as one arm, don't micro-ablate (panel SD ~1.5–2.2 tasks makes single-lever arms unresolvable). Ranks 4–10 batch as a second arm or fold into the first submission.
