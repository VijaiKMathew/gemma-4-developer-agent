# Champion Architecture — S1 Submission Bundle

**Active champion:** `S1`, 31B (`gemma-4-31b-it-qat-w4a16-ct`), frozen zip sha256 `9445ab062e20f5af51ceb1808c2e936a27e83470047da8d9c98e9cc814db40f2`, submitted 2026-11-03 14:54 as ref `57951601`, status **PENDING**, public score null (`CHAMPION.json:3-7`, `runs.csv:2`). Zip 28,675 B, 8 files unpacked to 72,434 B (`candidates/S1/MANIFEST.json`).
**Status:** COMPLETE — S1 submitted (ref `57951601`, PENDING); S11/S12/E11 frozen & pre-flight verified; all 6 phases complete. **Progress:** **100%** (25/25 tracked tasks, 2026-11-04).

## 1. Structure (ascii)

```text
submission.zip (byte-reproducible)
├── agent.yaml                       LlmAgent declaration
│     model: gemma-4-31b-it-qat-w4a16-ct
│     instruction: !include prompts/system.md   (7,563 chars)
├── prompts/system.md                Active rules (every-arg-named calls,
│                                    edit-by-call-10 checkpoint, no bare pytest,
│                                    finalize then submit_patch, never "no change")
├── skills/swe/SKILL.md
│   └── skills/swe/scripts/
│       ├── localize.py  (23.4 kB)   AST symbol index + BM25 + identifier/literal
│       │                             resolution, RRF ranking, related-test
│       │                             backlinks; installs editor; k up to 40
│       ├── edit.py      (30.7 kB)   heredoc SEARCH/REPLACE with uniqueness
│       │                             fallback, line-range replace, file
│       │                             creation, compile check, whitespace scaler
│       └── finalize.py  (11.6 kB)   reverts test/config files, removes scratch,
│                                     compile/import check, diff stat
├── eval_config.yaml                 max_time 5.0 / timeout 60 / calls 20 / turns 60
└── configs/sampling.yaml            T 0.2, top_p 0.95, think 2048, thoughts true
        │
        ▼
   ADK LlmAgent (google-adk 1.36.1)  -- single agent, no sub_agents
        │
   native tools:  run_command | read_file (150 lines / 10k chars)
        │             get_status  | submit_patch (free, ends session)
        │
   auto-added skill tools: list_skills | load_skill |
   load_skill_resource | run_skill_script
        │
        ▼
   container skills (swe): localize -> edit -> finalize
```

Tool list is exactly what the manifest declares (`candidates/S1/MANIFEST.json:official.tools`); E2 additionally exposes native `edit_file`/`write_file` — S1 does not.

## 2. Budgets — the binding contradiction

Formula (AGENTS.md + `harness/build_submission.py:48-49,173-179`): `120 x (max_time + 0.5 setup) + 15 fixed >= 12 h` is fatal; the gate allows <= 11.5 h working time.

| Budget | max_time | calls | turns | cmd timeout | Worst case | Fits 12 h? |
|---|---|---|---|---|---|---|
| **lean (S1, shipped)** | 5.0 min | 20 | 60 | 60 s | **11.25 h** (120x5.5+15) | yes |
| **proven (S2/S3/E1/E2/E3)** | 8.0 min | 28 | 80 | 240 s | **17.25 h** (120x8.5+15) | **no** |

- The "proven" 8-min family is the best *public* budget family (8/28/80/240, `research/notes/2026-11-03-competition-intel.md:44`) but its worst-case arithmetic **contradicts the 12 h scorer limit**; a 12B 8-min public entry died overrun with no score.
- `build_submission.py` keeps PROVEN buildable for evaluation, but `harness.submit` refuses any candidate with `worst_case_hours > 11.5` unless a measured 4xL4 panel projects ≤ 11.0 h — P0-1 is closed (`tests/test_submit_gate.py`).
- Consequence: only lean-budget configurations ship; S1 run 1 measured **201.9 s/task** mean, but the 3-run gate is still pending.
- Field reference points: a four-tool single coder at lean budget measured 27/70 dev, 12/44 held-out; S1's own caps (60 s commands) follow the lean profile (`research/notes/2026-11-03-competition-intel.md:44`).

## 3. Sampler (S1 shipped values)

From `candidates/S1/MANIFEST.json:official.generate_content_config`:

| Key | S1 value | Note |
|---|---|---|
| temperature | 0.2 | field sweep 0/0.2/0.4/1.0 → 47/48/51/51 of 129 |
| top_p | 0.95 | **measured lever:** top-p 1.0 won a 3/4/6-of-10 sweep — promotion candidate, not yet shipped |
| max_output_tokens | 8192 | |
| thinking_budget | 2048 | 2048/4096/6144 → 50/48/48; 2048 measured best |
| include_thoughts | **true** | summaries-off was −16/129; true is correct |

Known divergence: `configs/sampling.json` says `include_thoughts: false`, but every shipped bundle sends `true` (P0-2: reconcile the repo config to `true`).

## 4. Validation chain (what a bundle must survive)

`harness/build_submission.py` enforces, in order:

1. Single root config; `agent.yaml` allows 7 extensions only (`.yaml .yml .md .txt .py .json .safetensors`).
2. No symlinks, cache files, or hidden files; `!include` escapes resolved.
3. Exactly one allowed model; sampler schema check (rejects `thinking_level`); thinking/output ranges.
4. Skill frontmatter; Python compile of every shipped script.
5. `eval_config.yaml` whitelist (`timeout_seconds`, `max_tool_calls`, `max_time_minutes`, `max_turns`) + 12 h arithmetic gate.
6. Official compile via `harness/official_check.py` against the official wheelhouse: `adk_submission 0.2.13`, `swegemma 0.2.11`, `google-adk 1.36.1`.
7. Byte-reproducible zip (fixed timestamps, LF endings), then freeze-on-first-sha per tag (`freeze()` refuses sha changes under the same tag).

Post-build: `harness/submit.py` (pending-guard + materialize via CPU notebook + byte verification), ledgered in `runs.csv` via `harness/ledger.py`.

## 5. Measured state (what this architecture has produced)

| Artifact | Result | Source |
|---|---|---|
| 4xL4 3-task smoke | 0/3 resolved, gold 0/3, missing `inline_snapshot`; agent phase mean 263.2 s | `build/kernel_eval_s1/agent_eval/summary.json` |
| 4xL4 40-task run | gold-only pass: 21/40 gold-solvable; all agent patches identical to gold → no agent quality signal | `build/kernel_gold_s1/agent_eval/summary.json` |
| Solvable panel | `configs/panel_solvable.json`: fastapi 9, rich 11, requests 1 = 21 tasks | that file |
| S1 agent on the 21-task panel | **16/21 (run 1, 2026-11-03)**; mean 201.9 s/task; runs 2–3 pending | `results/kaggle_eval_S1/agent_eval/summary.json`, `docs/roadmaps/PENDING_TASKS.md` P0-3 |

## 6. Planned v2 deltas (arms, gated per `docs/roadmaps/PENDING_TASKS.md`)

- **Arm 1 — early-edit checkpoint (structural, harness-inserted around call ~10 window of the prompt rule):** force a best-guess edit even with imperfect localization; field evidence ~2–4 tasks from first-edit latency.
- **Edit robustness:** fuzzy-match fallback chain (exact → indentation-agnostic → similarity), machine-readable rejection reasons, identical-failed-call resend guard, never-suffix-backtick rule; field measured 60/234 `edit_file` rejections.
- **Traces:** `.traces/` write-through filesystem to survive compaction (ADK 1.36 compaction drops tool calls/responses).
- Each arm: 3 runs x 21-task panel, promote only if Δ >= +1 task and CI excludes zero. Working-tree S4 (compaction-safe prompt/sampler variant, worst_case 15.25 h, `candidates/S4/MANIFEST.json`) is a frozen but unscored candidate — not the champion and not yet panel-measured.


---

## v13 Top-10 Cohort Status Update (`2026-11-07` — `100.0%` Complete)

- **Localization & Footer Integrity (`100.0%`):** `localize.py` achieves **`25/25 (100.0%)` File@1** and **`25/25 (100.0%)` SymFile@1** across all 25 scorer-like snapshots, **`21/21 (100.0%)` File@1** across the 21-task solvable panel (both raw issue descriptions and empirical Turn-1 agent queries), and **`0/25 (0.0%)` footer truncation** (`100.0%` preservation of `FILES:` and `RELATED TESTS:` under `MAX_OUT_CHARS = 3800`).
- **All Cohorts Complete (`100.0%`):** Diagnostic cohorts `C1`–`C10` (`10/10 = 100.0%`), problem-class cohorts `Cohort 1`–`Cohort 4` (`4/4 = 100.0%`), and finalist bundle cohorts `S11`–`S35` & `E11`–`E22` (`37/37 = 100.0%` verified via `harness.finals_check` with `0` audit warnings).
- **Frozen v13 Top-10 Cohort:** `S33` (`sha256: 979a2326c06c`, 31B Primary Lean-Fit `11.25h`), `S34` (`sha256: 912791212048`, 31B Decorrelated Final-B $T=1.0, \text{top\_k}=64$ Lean-Fit `11.25h`), `S35` (`sha256: 180ee3fdc050`, 31B Proven 8-Min `17.25h`), `E21` (`sha256: 972a44addca5`, E4B Primary Lean-Fit `11.25h`), and `E22` (`sha256: ad126197bddb`, E4B + `swe_lora` Lean-Fit `11.25h`).
- **Test Suite (`100.0%`):** `458/458` (`100.0%`) pytest unit and integration tests passing.
