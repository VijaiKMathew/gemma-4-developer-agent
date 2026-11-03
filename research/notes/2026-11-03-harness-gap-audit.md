# Harness Gap Audit — Gemma 4 Developer Agent

**Date:** 2026-11-03
**Scope:** read-only audit of the repo state at `/Users/vijaikm/Documents/Other-AI-stuff/kaggle/gemma-4-developer-agent`, grounding the design spec (`docs/superpowers/specs/2026-11-03-gemma4-developer-agent-design.md`) and plan (`docs/superpowers/plans/2026-11-03-gemma4-developer-agent.md`) in what actually exists and runs.

---

## Repo state

The repo is a complete, working submission pipeline built around a declarative single-`LlmAgent` bundle. S1 (31B, lean 5-min budget) has been built, officially compiled, submitted via a frozen CPU notebook (`submission_ref 57951601`), and is PENDING per `runs.csv` and `CHAMPION.json`. Four more frozen candidates exist (S2, S3, E1, E2) but none is validated on the 4xL4 kernel as an actual agent run. Evaluation fidelity is behind the plan: the only agent-on-4xL4 run to date is a 3-task smoke that resolved 0/3 before the gold control fixed it; the 40-task kernel run that just completed was a **gold-only pass** (all 40 agent patches byte-identical to gold), which established the gold-solvable pool but produced no agent quality signal.

Versioned facts:

- **Submitted:** S1, sha `9445ab062e20…`, ref `57951601`, status PENDING, public score null (`runs.csv:2`, `CHAMPION.json:3-7`).
- **Frozen, unscored candidates:** S2 (31B, 8-min proven budget, thinking 4096), S3 (31B, 8-min, T=1.0/top_k=64 decorrelated arm), E1 (E4B four-tool, 8-min), E2 (E4B 6-tool native-`edit_file`/`write_file` variant, 1.3k-char prompt) — all in `candidates/*/MANIFEST.json`.
- **4xL4 kernel runs archived:** `build/kernel_eval_s1` (3-task smoke: resolved 0/3, gold 0/3, missing `inline_snapshot`), `build/kernel_gold_s1` (40-task gold-only pass: 21/40 gold-solvable).
- **Eval panel rewritten** from the spec's 52-task discriminating panel to a 21-task `configs/panel_solvable.json` = the gold-solvable subset (fastapi 9, rich 11, requests 1); `kernels/agent_eval/panel.json` now carries the 21-task S1 panel.
- **Local MLX loop:** only 1 task run (`rich_2725`), resolved 0, mean elapsed 440 s on `gemma-4-e4b-it-4bit` (`build/mlx_eval/summary.json`) — the 12B template loops (`<|channel>thought`), so the local filter loop is effectively not producing signal yet.
- **Data:** `data/raw` (tasks.jsonl 1.98 MB, HARNESS_README 56 KB, LB CSVs), `data/wheels` (4 official wheels), `data/snapshots` (5 snapshot tgzs: fastapi_13207 228 MB, rich_2725 92 MB, requests_7427/7315 ~37 MB each, httpx_3672 1.6 MB — only 5 of 40 panel tasks have local snapshots), `data/reference/soundness` (13 files), `data/envs` (3 pip envs), `data/snapshots/snapshots/` empty.
- **Tests:** 24 unit tests across 8 files (`test_build_submission`, `test_grade`, `test_panel`, `test_official_deps`, `test_fetch_data`, `test_submit`, `test_sync`, `test_report`) — build/grading/ledger mechanics are covered; prompts and skill scripts have no tests.
- `NOTICE` attributes the Apache-2.0 source entry (`emamira02/gemma4-swe-agent`) and the CC BY 4.0 soundness dataset; no competition data in git.
- `archive/` contains two ~109 KB HTML showcase/portfolio files (not code).

## Harness capabilities

**Tools exposed in the manifest (per `official` section of manifests):** `run_command`, `read_file`, `get_status`, `submit_patch` (+ `list_skills`, `load_skill`, `load_skill_resource`, `run_skill_script` auto-added). E2 additionally exposes native `edit_file`/`write_file`.

**Container-side skill (`submission/skills/swe/`, 61 KB scripts):**
- `localize.py` (21 KB): AST symbol index + BM25 + identifier/literal resolution, RRF ranking, related-tests backlinks; installs the editor; k up to 40.
- `edit.py` (30 KB): heredoc SEARCH/REPLACE with uniqueness fallback, line-range replace, file creation, compile check, whitespace scaler.
- `finalize.py` (11 KB): reverts protected test/config files, removes scratch, compile/import check, diff stat.

**Budgets (`configs/budgets.json`):** proven 8 min / 28 calls / 80 turns / 240 s; lean 5 min / 20 calls / 60 turns / 60 s. S1 runs lean; S2/S3/E1/E2 run proven.

**Active prompt rules (`submission/prompts/system.md`, 7,563 chars):** every-argument-named tool calls; edit-by-call-10 checkpoint; never touch tests/never bare pytest; single-file targeted verify ≤2 calls; `run_skill_script finalize.py` before `submit_patch`; never conclude "no change needed"; exact-literal spec extraction.

**Sampler (`submission/configs/sampling.yaml`):** T=0.2, top_p 0.95, max_output 8192, thinking 2048, `include_thoughts: true`. Note: `configs/sampling.json` says `include_thoughts: false`, but every bundle ships `true` — an unabated divergence between repo config and shipped artifact.

**Validation chain (`harness/build_submission.py`):** single root config, extension allowlist, no symlinks/caches/hidden, `!include` escapes, one allowed model, sampling-key schema (rejects `thinking_level`), thinking/output ranges, skill frontmatter, Python compile, eval-key whitelist, 12 h arithmetic gate, official compile via `harness/official_check.py` (wheelhouse `adk_submission 0.2.13`, `swegemma 0.2.11`, `google_adk 1.36.1`), byte-reproducible zip (fixed timestamps, LF), freeze-on-first-sha per tag.

**Operational harness:** `submit.py` (pending-guard, materialize-via-CPU-notebook, byte verification), `ledger.py`/`runs.csv`, `sync.py` (LB → runs.csv), `status.py` (one-screen status), `report.py` (run comparison), `mlx_eval.py` (mechanics filter loop), `kernels/agent_eval/run_agent_eval.py` (agent + gold dual phase, `gold_solvable`/`resolved_on_solvable` summaries, sampling_check), `kernels/submit/submit.ipynb` (frozen-zip materializer, verified in `build/kernel_out/g4-agent-submit.log`).

**Present but unused:** `get_code_neighbors` / `search_similar_code` / `get_code_subgraph` stand-ins exist in `official_check.py` (graph tools), but no bundle advertises them — intentional per intel (graph tools ±1/129). Localizer/editor/finalizer are **all present**; nothing missing.

## Known gaps vs X (as documented)

- **Env fidelity on the fastapi repo:** missing `inline_snapshot` in the eval sandbox killed `fastapi_14791` (and initially the whole 3-task smoke); requests test-runner behavior failed unrelated tests. Mitigation in place = gold-only pass, but the underlying environment mismatch is unfixed — the scorer's environment may have the same missing deps, which changes which hidden tasks are even winnable (`research/reports/2026-11-03-baseline.md:22-27`).
- **No agent quality signal on 4xL4:** the 21-task `panel_solvable` exists but the S1 **agent** has never run against it on the kernel; only the gold pass ran. `resolved_on_solvable` for the real agent is unknown.
- **Small-model track state:** E1/E2 bundles frozen but unmeasured — no kernel run, no MLX quality signal (the single `rich_2725` E4B MLX run: 0 resolved, 440 s elapsed). `configs/sampling.json` schema differs from both E-bundles.
- **MLX local filter effectively broken:** 12B template loops on `<|channel>thought` with long prompts; Qwen2.5-Coder is a mechanical proxy only. There is no fast local loop for prompt/policy iteration.
- **Local snapshots sparse:** 5 of 40 panel tasks have local tgzs → local grading (`harness/grade.py`) can only touch 5 tasks without kernel runs.
- **`include_thoughts` divergence:** `configs/sampling.json` false vs shipped `true` (bundles) — field intel measured thought-summaries-off as −16/129, so this shipped flag is an unexamined lever.
- **docs/superpowers plan checkbox steps are all unchecked** — documents what remains rather than what's done; no `kernels/lora_train/` as the spec's architecture section anticipated.

## Risks & rule constraints

- **BUDGET ARITHMETIC CONTRADICTION (high):** the "proven" 8-min envelope does **not** fit the 12 h scorer limit. `build_submission.py:48-49,173-179` hard-codes PROVEN as the bypass for the gate, so E1/E2/S2/S3 validate with `worst_case_hours: 17.25` in their own manifests. The E4B bundle comment claims "120 x 8.5 + 15 min = 11.25 h" — that math is off by 6 h (correct: 17.25 h). Only S1's lean budget (11.25 h) fits. Any submitted 8-min bundle risks the whole-run overrun error unless E4B prompt throughput is ~2x faster in practice (measured, not assumed).
- One base model per submission, one pending submission at a time, 1/day, queue 14–61 h `research/notes/2026-11-03-competition-intel.md:47`.
- Bundle < 3 GiB, 7 extensions only, no symlinks/caches/hidden (enforced in code, not just policy).
- Frozen tags are immutable (`freeze()` refuses sha changes under the same tag).
- Never repeat disproven arms (voting, generic SFT, thinking-off, full pytest, graph-only nav, ParallelAgent) — documented at `AGENTS.md:25`.
- License/attribution satisfied; competition data gitignored.

## Measured numbers quoted from files

- Public LB frontier: **0.29 (17/58)**; ranks 2–6 at 0.24 (14/58); median config 10/58; granularity = 1 task; run-to-run SD ~1.5–2.2 tasks (`research/notes/2026-11-03-competition-intel.md:21-22`).
- Best public budget family: 8 min/28 calls/80 turns/240 s; four-tool single coder 5 min/20 calls/60 turns/60 s = **27/70 dev, 12/44 held-out** (`research/notes/2026-11-03-competition-intel.md:44`).
- Ablations (out of /129): thinking-off 23 vs 48; thought summaries off 35 vs 51; 25 vs 50 calls → 36 vs 50; 6/10/15 min caps → 37/46/54; T 0/0.2/0.4/1.0 → 47/48/51/51; thinking 2048/4096/6144 → 50/48/48; graph tools 50 vs 55 (`research/notes/2026-11-03-competition-intel.md:29-35`).
- Soundness: 114/129 public tasks sound; 40 discriminating; 10 always; 64 never (`configs/panel.json` counts).
- Gold solvability on 4xL4: **21/40 discriminating tasks gold-solvable** in the current eval environment (`build/kernel_gold_s1/agent_eval/summary.json`: n=40, gold_solvable=21; all 40 agent patches identical to gold → gold-only run).
- S1 agent smoke on 4xL4: **0/3 resolved** (fastapi_13207, requests_7315, requests_7427), gold also 0/3, `agent_phase_s_mean` 263.2 s (`build/kernel_eval_s1/agent_eval/summary.json`).
- Local grader reproduced the reference patch on httpx_3672, requests_7315, fastapi_13207 (`research/reports/2026-11-03-baseline.md:19`).
- MLX: E4B-4bit, rich_2725, resolved 0, 440 s (`build/mlx_eval/summary.json`).
- Budget math: lean 120×(5+0.5)+15 min = **11.25 h**; proven 120×(8+0.5)+15 min = **17.25 h** (manifests `worst_case_hours` field) vs 12 h limit.
- Candidate zips: S1 28,675 B; S2 28,443 B; S3 28,450 B; E1 28,646 B; E2 25,956 B; all 8 files unpacked (66–72 KB).
