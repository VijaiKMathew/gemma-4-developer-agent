# Deep Research Report: Path from 10/58 to Top-10 (17+/58) and the Gold Gap

**Competition:** gemma-4-developer-agent | **LB snapshot:** 2026-11-03 (4,495 teams scored)
**Raw intel:** `research/notes/2026-11-03-kaggle-lb-forum-intel.md` | **Harness ground truth:** `research/notes/2026-11-03-harness-gap-audit.md`

---

## 1. Leaderboard anatomy (2026-11-03)

| Band | Score | Teams | Reading |
|---|---|---|---|
| #1 | 0.29 (17/58) | 1 | Yurnero, unchanged since Oct 29 despite daily subs → **holding/config-stable, not improving** |
| 2–9 | 0.24 (14/58) | 8 | Grew from ~5 → 8; late-Oct/Nov resubmits of stable configs = **variance farming** |
| 10–15+ | 0.22 (13/58) | 62 | Large new cluster one flip below the 0.24 cohort |
| Mode | 0.17 (10/58) | 806 | Median 0.15 (9/58); 160 teams at 0.00 |

**Interpretation:** the ceiling hasn't moved in 5 days. The frontier is a stable config being re-drawn, not new methods. Rank-1's own comment: "making your solution stable is one of the intended challenges." Private split ≈ **60 tasks** (~120 total, repos hidden, all gold-validated 100%).

## 2. Gold gap analysis: where our 10/58 loses tasks

Measured cohort decomposition (public-phase evidence):

| Gap bucket | Size (est. of 58) | Evidence |
|---|---|---|
| **First-edit latency** (localized, never edited) | ~2–4 | 106 s vs 183 s first-edit timing, 163-run study |
| **Edit not applied** (parser arg-splitting, heredoc mismatch, mangled `"""`) | ~1–4 | 60/234 `edit_file` rejections measured; identical-call retry loops up to 27×, uncounted by call cap but eating the clock |
| **Budget burn** (restating files after reading; >60 s prompt-bug steps = 56% of budget in 8/43 steps) | ~1–3 | 76% of wall is decode; 300 s ≈ 5,000 output tokens; `read_file` 150-line cap misused on 750-line files |
| **Env-unwinnable tasks** (missing test wheels shadowing patches) | ~4 public | Gold passes 52/129 publicly, 127/129 in a rebuilt scorer-like sandbox; 4 tasks resolve on an **empty patch** — these are noise in public CV, not in ours |
| **Ceiling tasks** (48/123 solved by nobody incl. teachers) | ~8–10 | Teacher-comparison thread; accept as structurally out of reach |
| **Run-noise** | ±1.5–2.2 | 15% flip rate; byte-identical zips score 0.12–0.22 |

**Net:** from a config-mean of ~10–12/58, capture of buckets 1–3 (+2–3 each) is the realistic path to 14–17/58 = 0.24–0.29 territory. Nothing else measured on the LB has broken 17/58.

## 3. What the field's own ablations say (do/don't)

**Locked in (do):**
- Thinking ON with summaries ON (`include_thoughts: true` is *correct* despite `configs/sampling.json`; summaries-off = −16/129).
- top-p 1.0: monotonic measured win (3/4/6 of 10 at 0.5/0.8/1.0) — nobody had this queued in our candidates.
- Budgets that fit: lean 5 min/20 calls/60 turns/60 s = 11.25 h fits 12 h; the "proven" 8-min family = **17.25 h worst case and overruns** — never ship without E4B/31B measured per-task speedup. One documented 12B 8-min entry died with no score.
- Best measured local config (ssain18, 376 attempts): T0 / out6k / think2k / topP1 / 10 min / **50 model requests** → 12/30; every observed success finished within 45 requests; commands >120 s all failed (24/7,424).

**Rejected/ignore (don't):**
- Architecture novelty (analyzers, voting reviewers, ParallelAgent, graph tools): all measured ≤ +1/129 or negative.
- Generic LoRA SFT: 0.0 LB (alpha bug), 2/32 vs 4/32. Post-training suspected behind 0.18→0.29 but must be a *task-specific editing* LoRA, not trajectory SFT.
- Time-awareness prompting (agents rush; no gain — TimeSeriesGym).
- 12B as speed play: 1.9× decode but ~1.8× more tokens/call → not faster; 12B never solved what 31B missed. E4B: 0/31 locally, wrong file 13/31 — the small-track ($10k bonus, currently best 0.06) is won by *fine-tuned editing reliability*, not prompting.

## 4. Infrastructure traps (score-killers, ours and everyone's)

1. **Scorer-side failures**: byte-identical zips scoring 0/blank, wave continuing Oct 13–27+; host admitted Oct 22 but no confirmed slot refunds. Never attribute a no-score to your bundle without rerunning identical bytes.
2. **Queue**: 14–61 h; one pending submission allowed; ~1/day. Slot discipline > submission appetite.
3. **Tool-call parser**: rejects string args ending in backtick (split call); 60/234 `edit_file` rejections. Defensive never-suffix-backtick rule + identical-call resend guard.
4. **Public wheels missing 5 test packages** (`inline_snapshot`, `dirty_equals`, …) — public-task grading undercounts; gold-only 4xL4 pass (21/40) is our solvable pool (`configs/panel_solvable.json`).
5. **`wheels/rich-15.0.0` leak**: upstream fixes readable outside `/workspace`. Do not build arms on it; if distilling trajectories, cut at the first read outside `/workspace`.

## 5. Two decorrelated finals > two similar ones

Tie-break = earliest submission; public SD 1.5–2.2 tasks; private pool 60 fresh tasks. Final selection portfolio (per rules, both must be one of our 2 picks):

- **Final A:** 31B main-track stable config, all locked-in levers + batched arms 1–3 (early-edit structure, edit robustness, traces).
- **Final B:** 31B decorrelated (T=1.0/top_k=64) **or** the E4B small-track entry (bonus prize, far less crowded: leader 0.06) — reaches leaderboards no config-mean of A touches.

## 6. Milestones

| Milestone | Target | Gate (measured, not assumed) |
|---|---|---|
| M0 baseline | S1 (57951601) scores | Whatever it returns; sync to runs.csv |
| M1 fit | Budget gate closes the 17.25 h hole | build_submission gate green with PROVEN only after measured per-task time |
| M2 panel | S1 agent on 21-task solvable panel, 4xL4 | `resolved_on_solvable` number exists |
| M3 arms | Arm 1 (ranks 1–3) ≥ panel mean +1 task, 3 runs | CI excludes zero |
| M4 top band | LB ≥ 0.22 (13/58) | Single submission confirmed |
| M5 top-10 | LB ≥ 0.24 (14/58) + decorrelated final B ≥ 0.10 on either its own or small-board | Two finals selected |

Top-10 today = 0.24; gold-tier odds sit with variance farming a stable config earliest-broken plus one decorrelated second final.
