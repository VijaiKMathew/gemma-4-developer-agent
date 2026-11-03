# Harness Tech-Stack Edge Guide — gemma-4-developer-agent

**Written:** 2026-11-03. The serving/eval stack decoded from scorer + forum forensics, so budget math and gotchas stop being rediscovered. Analogs: KAGGLE_NLP_KERNEL_AND_TECH_STACK_EDGE_GUIDE. Sources: `research/notes/2026-11-03-kaggle-lb-forum-intel.md` plus repo manifests.

---

## 1. The serving stack (what the scorer actually runs)

- **Hardware:** 4× L4 96GB (per host-stated serving env; forum references).
- **vLLM 0.19.1**, `max_model_len 32768`, tensor parallel **TP=4** (thread notes in research/notes/2026-11-03-kaggle-lb-forum-intel.md §748287).
- **Model aliases:** `gemma-4-{31b,12b,e4b,e2b}-it-qat-w4a16-ct` (thread 751104 comment). QAT W4A16 checkpoints.
- **12B quirk:** checkpoint is `Gemma4UnifiedForConditionalGeneration`; vLLM needs `--hf-overrides architectures: Gemma4ForCausalLM`, `model_type: gemma4` (thread 748287). **"The scorer has this update already"** (Ryan) — never add it to a submission bundle yourself; also never mix model variants in one bundle (a real self-inflicted failure, thread 747248/748287 note Oct 30).
- **Wheelhouse V31 pinned to Python 3.12.13** (env pin 2026-07-01); **nine V31 wheels are cp312-tagged and fail on Py 3.13.15 local rigs** — the scorer's Docker sandbox is Python 3.13 (thread 748287 GOSS; scorer-sandbox Py 3.13.16 per thread 747248 comment). Local V31 runs are scorer-like only.

## 2. Decode-cost model for budget math

From 4-trace audits of 12B fastapi runs (thread 755291):

- Wall-clock decomposition: **76% pure decode at 17.25 tok/s**.
- Least-squares fit: `dt = 0.78 + 0.058·ct` (ct = completion tokens), r²=0.9996 over 39 steps.
- ⇒ **300 s budget ≈ 5,000 output tokens** on scorer hardware (xingling666 notebook: "a 300-second budget is 5,000 output tokens").
- ⋆ of 43 steps, 8 held 56% of budget: 4 file restatements (1,788 tokens / 104 s in one message) + 4 prefill spikes (82 s for 251 output tokens).
- **A step >60 s is a prompt bug, not model limitation** (thread 755291).

Use this to pre-size: output-token budgets × 0.058 s/token must fit under the task cap with thinking tokens included.

## 2A. Worked budget examples (decode-cost model applied)

- A 5-min (300 s) lean task: per thread 755291, ≈5,000 output tokens total across steps is the ceiling on scorer hardware (17.25 tok/s decode). With thinking 2048 in play, actual task-writable output is far less — pre-size prompts accordingly.
- A 60-s step budget at 0.058 s/token ≈ 1,030 output tokens in one step; the observed worst single step burned 1,788 tokens / 104 s in a restatement — more than a whole lean task's step budget gone on echo output.
- Prefill spikes are structural: 82 s for 251 output tokens means input size, not output, dominated — check what the step stuffed into context (restated files, giant paste).
- 12B "1.9× decode advantage" offset: 233 vs 127 median tokens/write and ~12.4k vs ~8.1k tokens per task (thread 750974 comment) — the same task costs ~3× output tokens on 12B; small-model budget math must use these rates, not the 31B ones.

## 3. ADK gotchas ledger (1.36.1, pinned via official_check)

- **Compaction at 14,336 tokens drops tool calls/responses** from context — long trajectories silently lose their own evidence (gap audit; threads 744272/746250). Keep trajectories short enough to avoid compaction; `.traces/` write-through is the designed hedge.
- **`ParallelAgent` broken with tool calls** (github.com/google/adk-python#7324; host: migration to v2 "too risky") — never use it (AGENTS.md disproven arm).
- **Per-agent budgets unsupported:** `EvaluationBudget` covers ONE clock + ONE call counter + ONE turn counter for the whole bundle; no per-agent `max_tool_calls`/`max_time_minutes` (thread 747519 mega-comment).
- **`exit_loop` not visible in the tool registry** → LoopAgent stages can only stop at `max_iterations`; in a 2-stage test, 7/8 timeouts came from stage 1 (thread 747519).
- **`run_command` is synchronous** — blocks the event loop; concurrent tasks in one process freeze each other while clocks tick (thread 747168). **One task per process.**

## 4. Tool-call parser quirks (gemma4 parser, vLLM-side)

- **Arg-splitting on trailing backtick:** a string value ending in a backtick splits the call — received args become garbage keys like `'# Python 3.10+ union syntax': 'list[str'` (thread 747519). Measured: `edit_file` 60/234 calls and `write_file` 20/255 rejected with "mandatory input parameters are not present" vs 0/1,135 `run_command`.
- **`"""` mangling** in `old_string` → mangled arg keys (`<|">,filepath`) (thread 747168).
- **Identical-call retry loops up to 27×** — the error names only the missing param, so the model resends the identical call (thread 747168/747519); **rejected calls are uncounted by the tool-call cap but cost real time**.
- Defensive rules already in prompt: name every argument explicitly; heredoc editor via skill scripts avoids raw `edit_file` string matching on trailing backticks.

## 5. `read_file` 150-line / 10k cap doctrine

- `read_file` truncates at **150 lines** (measured against a 754-line file read 6 times, never fully seen; 1,152 lines fetched twice across runs — thread 755291).
- Doctrine: **always pass `start_line`+`end_line`**; **>400-line file → grep first**; **never restate a file after reading it** (the 1,788-token restatement burned 104 s in one step).

## 6. Wheelhouse facts

- V31 works unchanged on L4×4 with Python 3.12.13; nine wheels cp312-only → break on Py 3.13 local rigs (thread 748287). `wheels/` in the public container unchanged since Oct 13 with 5 missing test packages (`inline_snapshot`, `dirty_equals`, `annotated_doc`, `typing_inspection`, `pytest-httpbin`) as of Oct 22 (thread 747519). See `SOLVABLE_POOL_AND_ENV_BREAKTHROUGH_PLAYBOOK.md` for pool consequences.

## 6A. Skill-script layer (why the bundle leans on skills over raw tools)

- `localize.py` (21 KB): AST symbol index + BM25 + identifier/literal resolution with RRF ranking and related-tests backlinks; installs the editor; k up to 40 (gap audit). This encodes the "grep+BM25 fusion before reads" finding (74% top-10 file recall vs 30% single-grep; issue texts often have no identifier at all — 35/128) (`research/reports/2026-11-03-similar-competitions-winners.md` §3).
- `edit.py` (30 KB): heredoc SEARCH/REPLACE with uniqueness fallback, line-range replace, file creation, compile check. Deliberately routes around raw `edit_file` parser quirks (§4).
- `finalize.py` (11 KB): reverts protected test/config files, removes scratch, compile/import check, diff stat — enforces "never edit tests" + "submit_patch last, non-empty" mechanically.

## 6B. Never-do list (each one cost measured points)

- Never restate a file you just read (1,788 tokens / 104 s in one step; thread 755291).
- Never issue a tool call with an unnamed argument or a string ending in a backtick (§4).
- Never run full-repo pytest (time-cost; disproven arm).
- Never run concurrent tasks in one process (synchronous `run_command`, §3).
- Never enable compaction-by-design trajectories; keep them short enough that 14,336-token compaction never fires (§3).
- Never ship `thinking` disabled or summaries off (measured −25 / −16 of /129 class effects; gap audit ablations).
- Never trust a public-task-derived config change without a fresh 4xL4 gold-solvable panel (§7.7 and pool playbook).

## 7. Sampler settings evidence (what ablations say, so you don't re-sweep)

- Thread 755066 (376 attempts, 40 public tasks): temp 0 vs 1 ≈ tie (11/21 vs 12/21, 7/10 vs 7/10); output 8k no gain (6 k peak observed 3,689 tokens); thinking 2k vs 4k tie twice; **top-p 0.5/0.8/1.0 = 3/10, 4/10, 6/10** (monotonic advantage for 1.0). Every success ever observed finished within **45 model requests** → budget 50.
- Command cap: of 7,424 commands, 24 exceeded 120 s and all failed → **120 s cap** (60 s would break 3 successful checks ~104 s).
- From the repo's own ablation note (gap audit): thinking-off 23 vs 48 (/129); thought-summaries-off 35 vs 51; 25 vs 50 calls → 36 vs 50; time caps 6/10/15 min → 37/46/54; thinking 2048/4096/6144 → 50/48/48.
- Confirmed identical-config variance: byte-identical ZIPs scored differently on reruns (threads 751339/743683); 15% flip rate between two identical 31B passes (thread 747168).

## 8. Submission-infra facts (budgeting includes the queue)

- One scoring submission at a time (new pending limit, Oct 8) + 1/day; queue 14–61 h (`research/notes/2026-11-03-competition-intel.md:47`).
- Scorer-failure wave: byte-identical bundles scored 0.13→blank repeatedly (Oct 13–27 window); host confirmed scorer-side failures Oct 22 with failed submissions to be rerun (thread 751339) — **resubmit an identical zip once before diagnosing any bundle.**
- The 12 h wall = 120 × (cap + ~0.5 min setup/verify) + ~15 min overhead (thread 746250 comment); the published 8-min Budget-Fit family computes to 17.25 h and does NOT fit (gap audit). Only lean families fit unless per-task throughput is measured.

## 9. Checklist: what to verify before any bundle change

1. `uv run pytest -q` green (24 unit tests — build/grade/ledger mechanics).
2. `uv run python -m harness.build_submission --tag <tag>`: structure/size/extension/model/sampling/skill/budget gates pass; freeze sha unchanged if tag existed.
3. Official compile green (`harness/official_check.py`: adk_submission 0.2.13, swegemma 0.2.11, google_adk 1.36.1).
4. 12 h arithmetic gate: 120 × (cap + 0.5) + 15 ≤ 11.5 h; PROVEN 8-min only with a measured per-task time (gap audit BUDGET CONTRADICTION entry).
5. Sampling schema: revision of `configs/sampling.json` matches shipped `submission/configs/sampling.yaml` (known divergence: `include_thoughts` false vs shipped true — resolve deliberately, not by accident).
6. One model only, one pending submission only; runs.csv row appended.
7. Re-run `--gold-only` on the panel if the env/wheel/kernel changed; only then interpret `resolved_on_solvable`.
