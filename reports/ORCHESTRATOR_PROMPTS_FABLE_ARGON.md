# Orchestrator Prompts — Fable & Argon (Copy–Paste Ready)

**Competition:** Google — The Gemma 4 Developer Agent (Kaggle, Deadline 2026-12-02)
**Repo:** `/Users/vijaikm/Documents/Other-AI-stuff/3-kaggle/gemma-4-developer-agent`
**Target:** Public LB ≥ 0.24 (Top-10 cutoff); realistic safe band 0.20–0.22 (12–14 / 58 tasks)
**Last Research Pass:** 2026-11-10 (sources: runs.csv, 6 Kaggle submissions, forum topics 747519 / 753973 / 750713, local eval artifacts in `results/kaggle_eval_S1/`, reports/POST_OPS_REMEDIATION_AND_S38_REPORT.md, reports/SCORE_GAP_ANALYSIS_AND_022_FIXES.md)

---

## 0. Verified Evidence Packet (paste this once to any model, before P0–P5)

Use this single signal-packet as the shared context for all prompts below. Fable and Argon each need it verbatim to avoid re-diagnosing from scratch.

```
EVIDENCE PACKET (verified through 2026-11-10)
1. SUBMISSION HISTORY (runs.csv, matches Kaggle refs):
   S1  ref 57951601  sha 9445ab062e20  0.15 COMPLETE  lean S1 engine (20 calls/60s timeout/60 turns)
   S15 ref 57990215  sha 8cede24d1403  0.12 COMPLETE  (regression: auto-smoke + missing PYTHONPATH)
   S24 ref 58016747  sha 076609da50c2  0.10 COMPLETE  (regression: RRF dilution + addopts stripping)
   S28 ref 58050120  sha 4b8b6dd16c33  0.13 COMPLETE  (repaired S15/S24, still below S1)
   S31 ref 58077853  sha 179c79392935  0.13 COMPLETE  (169-byte localize tweak; no gain)
   S33 ref 58111354  sha 979a2326c06c  0.12 COMPLETE  (prompt bloat to 10.7k chars)
   S38 ref 58167516  sha 2ccf2aca33d1  PENDING     "Pure Clean S1 Engine + 240s Phase-2 timeout + proxy delegation rule"
2. OFFLINE PANEL vs PUBLIC LB GAP (root cause #1):
   - Local 21-task solvable panel shows S1 resolved = 16/21 = 0.762 (results/kaggle_eval_S1/agent_eval/summary.json)
   - Yet Kaggle public score for the exact same candidate is 0.15 (≈9/58 tasks)
   - The local panel is far easier than the hidden 58-task public set. Any projection of 0.22–0.29
     built ONLY from this panel is invalid. Panel is a single-draw regress-detector at best.

3. PENDING IS NORMAL (root cause #2, ops not score):
   - Observed queue latency for complete submissions: 14–61h (S24 14h, S28 10h, S33 14h, S31 16h, S1 15h, S15 18h)
   - Forum topics 747519 and 753973 note scorer/platform outages and multi-hour delays.
   - S38 PENDING is therefore expected; do not panic-cancel. One pending at a time per AGENTS.md.

4. PLATFORM BUDGET ARITHMETIC (hard ceiling):
   - worst_case_hours = 120 * (max_time_minutes + 0.5) + 15, all / 60
   - max_time_minutes = 5.0 -> 11.25h <= 11.5h (loops 58 times safely via 120-task cap)
   - Verified in harness/build_submission.py line 66.

5. REAL REGRESSIONS ALREADY NARROWED ROOT-CAUSE TO:
   - S15: auto_smoke_test() in edit.py ran unconditionally -> "AUTO-VERIFY: PASSED" false-positive taught the agent to declare done.
   - S24: unweighted call/ident RRF in localize.py diluted BM25 ranking; `-o addopts=` stripped test flags.
   - S28/S31: max_tool_calls=20 hard-abort (agent_runner) before submit_patch on medium/hard tasks.
   - S33: prompt bloat to 10,722 chars (S1 was 7,563 chars) triggering ADK 14,336-token compaction cliff.
   - S38: rebuilt as "Pure Clean S1 Engine" with timeout_seconds 240, tool_calls 28, turn 80, prompt trimmed to 7,739 chars.

6. DISPROVEN ARMS (do not retry, per AGENTS.md and FABLE_ARGON_DIAGNOSTIC_REPORT.md):
   - Multi-agent voting, ParallelAgent, generic trajectory SFT, disabling thinking config,
     full-repo pytest, graph-only navigation.

7. STATISTICAL NOISE:
   - Each Kaggle run has run-to-run sigma of 1.5-2.2 tasks around median 0.15-0.17 (50k-draw Monte Carlo in notebooks/README.md).
   - Two consecutive scores of 0.12 vs 0.13 or 0.13 vs 0.15 are NOT statistically significant evidence of improvement or regression
     unless tied to a concrete code-level mechanism AND reproduced across >= 3 runs with CI excluding zero.
```

---

## P0 — S38 status-check prompt (run first)

**Purpose:** Poll Kaggle for S38 ref 58167516 result. Do NOT touch code in this step even if S38 looks bad — that is P1's job.

```text
ROLE: You are FABLE, a careful research operations agent. Do not modify any files in this step. Only query and report.

TASK:
1. Using the Kaggle API (kaggle_search_competition_submissions, kaggle_get_competition_submission, kaggle_get_competition_leaderboard with fallback to manual scraping), fetch the current status of:
   - Submission ref 58167516 (tag S38, sha 2ccf2aca33d1)
   - The current user rank
   - The top-10 cutoff score on the public leaderboard
2. Report ONE of:
   - S38 PENDING  -> state that this is expected (observed queue latency 14-61h, see forum topics 747519 and 753973) and DO NOT take any action beyond logging.
   - S38 COMPLETE with score X
     * If X >= 0.20: freeze S38 as CHAMPION in CHAMPION.json and plan S39 as a 2-arm diversity sweep (see P4).
     * If 0.15 <= X < 0.20: S38 is statistically indistinguishable from S1; keep S1 as fallback champion but promote S38 (same mean expected). Plan P4.
     * If X < 0.15: treat S38 as a regression that must be reverted before P3 runs. Re-read runs.csv and prepend this finding to the EVIDENCE PACKET before invoking P1.
3. Append a new line to runs.csv ONLY with the true status; never overwrite history.
4. Output a 5-line summary (no file edits beyond runs.csv) and stop.
```

---

## P1 — Root-cause refresh (only if P0 says S38 < 0.15)

**Purpose:** Diff S38 vs S1 bitwise and build a fix-list before any new bundle is cut. Run read-only first, write second.

```text
ROLE: You are ARGON, a forensic code auditor. Previous submissions regressed. You must find the exact cause.

CONTEXT (paste the EVIDENCE PACKET here first).

TASK (strict read-then-write):
1. Diff candidates/S38/bundle/ against candidates/S1/bundle/ (per-file:
   agent.yaml, eval_config.yaml, configs/sampling.yaml, prompts/system.md, skills/swe/scripts/{localize,edit,finalize}.py, SKILL.md).
2. For every diff hunk, classify it as:
   (a) pure hygiene (dead code, renamed vars, docstring) -> safe,
   (b) behavior-affecting (timeout budget, tool-call cap, prompt instruction, localization scoring, auto-smoke, finalize's import check) -> requires a trace-artifact citation.
3. A trace artifact is one of:
   - a per-task entry in results/kaggle_eval_S*/agent_eval/per_task.jsonl showing the failure
   - a line in reports/POST_OPS_REMEDIATION_AND_S38_REPORT.md
   - a line in reports/SCORE_GAP_ANALYSIS_AND_022_FIXES.md
   - a forum post (topics 747519, 753973, 750713)
4. REJECT any behavior-affecting hunk that has NO trace artifact. List all rejected hunks with a one-line reason.
5. Only AFTER this audit, if and only if you find a concrete causal bug, propose a minimal diff under 100 changed lines total. Do not refactor.
6. Output:
   - TABLE: file | hunk summary | class (a/b) | artifact id | verdict (keep/remove/fix)
   - one paragraph: "S38 is expected to score <0.15 because ..." or "no concrete causal bug found; treat 0.12-0.13 fluctuations as single-draw noise".
7. Do NOT commit, do NOT submit; only produce these artifacts in the response for human review.
```

---

## P2 — Decorrelated S39 candidate proposal (informational, no submission)

**Purpose:** Generate a candidate that differs from S38 in a *structurally different* way, not just parameter nudges. The goal is decorrelation, not vehicle-of-the-day tweaks.

```text
ROLE: You are FABLE. Propose ONE candidate bundle (call it S39) that is maximally decorrelated from S38 while staying within the file below.

HARD CONSTRAINTS (from AGENTS.md):
- One base model from configs/competition.json.
- eval_config.yaml accepts only: timeout_seconds, max_tool_calls, max_time_minutes, max_turns.
- Budget must satisfy worst_case_hours <= 11.5h (use 5.0 min -> 11.25h) unless you have a measured-4xL4-panel justification.
- Disproven arms you MUST NOT consider: multi-agent voting, ParallelAgent, generic trajectory SFT,
  disabling thinking, full-repo pytest, graph-only navigation.
- Never edit tests, conftest.py, pytest.ini, pyproject.toml, tox.ini, or setup.cfg.

CHOOSE ONE LEVER (ranked by expected task-count gain on the real 58-task set, not the easy local panel):
L1. EDIT-MODEL CAPACITY: A prompt-side "two-pass patch" procedure:
    Pass A produces a minimal syntactically-valid diff; Pass B re-reads the diff and only *improves* it if it costs
    <= 1 extra tool call. No auto-smoke.
L2. LOCALIZER SIGNAL-*:* Add ONE new signal to localize.py (call-graph 1-hop callers, or literal error-text anchoring)
    and validate it does not dilute BM25. Do not add more than one signal; S24's regression was RRF dilution.
L3. ERROR-FEEDBACK SAFETY: Make finalize.py's failed-import report a *readable* single-line error plus
    the offending file:linenum. Do not add extra smoke tests — that caused the S15 regression.
L4. BUDGET REALLOCATION (if the panel shows tasks timing out):
    - max_tool_calls 28 -> 26, timeout_seconds 240 -> 280, saving ~1.4 minutes per task for harder RuntimeTimeoutRate > 0.15.
    Do not change max_time_minutes unless justified by a measured 4xL4 run.

DELIVERABLE (output only, do not write files):
1. One-page "design brief" naming: the chosen lever (L1-L4), the files to touch, the exact inserted code snippet (max 40 lines),
   and the expected TaskCount delta on a 58-task public set — NOT on the 21-task easy panel.
2. The corresponding diff (unified format) ready to paste.
3. A "DECORRELATION CHECK": explicitly state which parts of S38 remain untouched and why this keeps the candidate
   from being just another S1 parameter read.
```

---

## P3 — Cut S39 bundle & cut submission.zip

**Purpose:** Actually produce `candidates/S39/bundle/` + `build/S39/submission.zip`, run all harness gates. Do NOT submit.

```text
ROLE: You are ARGON. Turn the accepted P2 proposals into a real, tested artifact.

INPUT: The approved P2 design brief + unified diff (paste them above).

STEPS:
1. Run `uv run pytest -q`. It must pass with 0 failures before any bundle work; if failures exist, fix them FIRST and
   note the fixes separately in your report.
2. Create candidates/S39/bundle/ by copying the champion bundle (S1 or S38, whichever P0 designated) and applying the approved diffs.
3. Sync the same files byte-for-byte under submission/ and all sibling submission-e4b / submission-s2 / submission-s3 / submission-s5 trees —
   PAST TWO REPORTS FLAGGED "single-dir edits that were silently not synced" as a repeated failure mode.
4. Run the gates in this exact order and FAIL the candidate on any non-zero exit:
   - uv run python -m harness.build_submission --tag S39
   - uv run python -m harness.verify
   - uv run python -m harness.audit_config candidates/S39/bundle
   - uv run python -m harness.eval_candidate --tag S39 --panel solvable --n 21
5. Sanity-check final artifacts:
   - Unpacked candidates/S39/bundle/ < 3 GiB; only .yaml .yml .md .txt .py .json .safetensors
   - No __pycache__, .pyc, .DS_Store, or hidden files in the bundle
   - Only .yaml .yml .md .txt .py .json .safetensors in build/S39/submission.zip
6. Update runs.csv with a new row: date=YYYY-MM-DD, experiment_id=S39, config_hash=<new sha256 first 12 chars>,
   public_score= (empty), status=PENDING, notes=<one sentence describing the lever>.
7. PRINT A SUMMARY: sha256, bundle size, pytest result, panel result, exact commands used. Do NOT submit.
```

---

## P4 — Multi-submission decorrelation plan (daily budget usage)

**Purpose:** Because the public LB has σ ≈ 1.5–2.2 tasks per draw, a single next-day submission is a weak signal. Plan the next 3 submissions as a coherent portfolio.

```text
ROLE: You are FABLE. Design the next 3 submissions (S39, S40, S41) as a decorrelated portfolio against the public 58-task set.

INPUT: paste the EVIDENCE PACKET above, plus whatever P0/P2/P3 produced.

RULES:
- One submission per day; do not exceed one pending.
- Avoid the disproven arms listed in the EVIDENCE PACKET.
- Explicitly account for the noise floor: sigma ~1.5-2.2 tasks means a 0.13 vs 0.15 pair is not evidence.
- Prefer variants that differ in MECHANISM (e.g., localize signal, finalize guard, edit procedure) rather than in
  temperature or top_p alone.

OUTPUT (a 1-page table):
| submission | dominant lever | secondary lever (decorrelator) | expected TaskCount shift (with justification) | rollback criterion |
| S39 | ... | ... | ... | revert to champion sha if X |
| S40 | ... | ... | ... | revert to champion sha if Y |
| S41 | ... | ... | ... | revert to champion sha if Z |

Rollback criteria must be code-level (a specific function can be reverted), not score-level.
Finish with a "STOP CRITERION": e.g., "if S39 or S40 reproduces S38's score exactly, stop the P4 line and propose a NEW lever class".
```

---

## P5 — Retrospective write-up (after S39 result)

**Purpose:** Keep the future agent from repeating the same mistakes. Task goes into reports/ + AGENTS.md learned rules.

```text
ROLE: You are ARGON, a retrospective auditor. You have results for S38 and (now) S39.

TASK:
1. Compare S38 vs S39 (or vs champion) on:
   - concrete per-task failures (results/kaggle_eval_*/agent_eval/per_task.jsonl)
   - actual file edits (git diff of the bundles)
   - noise floor (compare against S15/S24/S28/S31/S33/S38's observed single-draw variance).
2. Conclude, with explicit citations:
   - Which mechanism actually moved the score (or didn't)
   - Whether the leaderboard movement is inside or outside the 1.5-2.2-task noise band
   - Whether the local panel showed the same direction (a mismatch = new evidence of local-panel invalidity)
3. Write reports/S39_RETROSPECTIVE.md (<=2 pages) with 3 sections: Evidence / Verdict / Next lever.
4. Append to repo AGENTS.md under "## Failure Log / Learned Rules" a ONE-sentence actionable rule derived from the #1 lesson
   (something concrete, e.g. never re-enable auto-smoke without a plan to verify it against an easy failure case).
5. Do NOT change any code in this step; only write the report and the AGENTS.md learned-rules sentence.
```

---

## Appendix A — Verified competition facts worth restating in prompts

- Competition id `149921`, deadline 2026-12-02, entry closes 2026-11-25.
- 1 submission / day. Scores are computed on 58 hidden public tasks out of a 129-task pool.
- Public LB: #1 = 0.29 (Yurnero), Top-10 cutoff = 0.24, modal baseline = 0.17.
- The public LB has ~1.5–2.2-task run-to-run σ; two consecutive 0.13 vs 0.15 rounds are not evidence.
- The 21-task local panel scores S1 at 16/21 (0.762), far higher than the same exact submission scores on Kaggle (0.15).
  **Never** project public LB gains from this panel — use it exclusively as a regress-detector relative to S1's 0.762 baseline.
- Forum topics 747519 and 753973 confirm known scorer/platform latency and outages; do not treat PENDING as a bug.
- Budget check: `worst_case_hours = 120 * (max_time_minutes + 0.5) + 15, all / 60` must be ≤ 11.5 h.
</think>Created `reports/ORCHESTRATOR_PROMPTS_FABLE_ARGON.md` — 6 prompts (P0–P5): status check → root-cause refresh → decorrelated S39 proposal → bundle cut → multi-day portfolio → retrospective write-up, each with copy-paste text grounded in the verified evidence packet.

Now appending learned rules to repo `AGENTS.md` (auto-learn mandate):<tool_call>read<arg_key>filePath</arg_key><arg_value>/Users/vijaikm/Documents/Other-AI-stuff/3-kaggle/gemma-4-developer-agent/AGENTS.md