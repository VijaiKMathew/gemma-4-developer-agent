# Lessons from S1 Leaderboard Score (0.15) & Strategic Roadmap to Gold Medal (Top 10)

**Date:** 2026-11-04  
**Competition:** `gemma-4-developer-agent`  
**Latest Submission:** `S1` (ref `57951601`), Score: **`0.15`** (approx. 9/58 public tasks).  
**Current Competitive Thresholds:**
- **Top 10 (Gold Medal cut):** `0.24` (14/58 public tasks).
- **Leaderboard #1:** `0.29` (17/58 public tasks).
- **Gap to Gold Medal:** Exactly **+5 tasks** (from 9 to 14 tasks).

---

## 1. What Did We Learn from the `S1` Leaderboard Result (0.15)?

The `0.15` public score directly correlates with the detailed telemetry we audited in our 4xL4 solvable panel traces (`reports/FABLE_ARGON_DIAGNOSTIC_REPORT.md`):

1. **The 5.0-Minute Clock Starvation ("Procrastination Basin"):**
   - In `S1`, 5 out of 5 failed solvable tasks suffered from horizon exhaustion:
     - Median first edit on resolved tasks occurred at **106s** (Call 9).
     - On failed tasks, the mean first edit was delayed until **159s** (Call 12), and in two tasks (`rich_3506`, `rich_3521`), the agent burned all 300s across 5–18 reading turns with **0 edits attempted**, submitting an empty patch.
   - *Lesson:* The agent must never spend the first 3 minutes reading/thinking without landing an initial patch.

2. **Compaction Amnesia at 14,336 Tokens:**
   - In ADK 1.36, once conversation history crosses 14,336 prompt tokens, background compaction drops earlier tool-call arguments.
   - In `S1`, 71.4% of tasks crossed this compaction boundary without any external memory or breadcrumbs. The model forgot which files it already inspected and repeated duplicate reads.
   - *Lesson:* State must be stored outside prompt memory (in `.git/swe/traces/` and short `STATE:` breadcrumbs).

3. **Decode Restatement Spikes (Thinking Floods):**
   - 12 of 21 tasks had completion bursts $\ge 1,000$ tokens where Gemma-4 reiterated whole function bodies in thinking channels before calling a tool, burning 100+ seconds on a single turn.
   - *Lesson:* Strict Anti-Echo constraints (`< 180` words) prevent decoding latency traps.

4. **Zero Verification on Final Patches:**
   - On failed tasks, `S1` executed `0` targeted pytest checks before submitting because it ran out of calls/time.
   - *Lesson:* Automated smoke checking (running a 5s targeted test immediately after editing) is mandatory before final submission.

---

## 2. Why Candidate `S15` Bridges the Gap (+5 Tasks to Gold)

To move from `0.15` (9 tasks) to `0.24` (14 tasks), candidate `S15` (already built and validated) addresses every single failure mode identified above:

| `S1` Bottleneck (0.15 LB) | Root Mechanism | `S15` ARGON / FABLE v4 Fix |
| :--- | :--- | :--- |
| **Empty Patch Timeouts** | Agent timed out at 300s before calling `edit.py`. | **Emergency Flush at $T-90\text{s}$:** Enforces an immediate best-guess patch before time runs out. |
| **Docstring Scrolling** | `APIRouter` docstrings took 4 turns to read. | **AST Body-Start Slicing (`[body:A-B]`):** Jumps straight to executable code, inlining lines 1–65 directly in Turn 1. |
| **Duplicate Failed Edits** | Near-miss search blocks threw errors and looped. | **6-Tier Fuzzy Matching ($\ge 0.92$) & AST Pre-Commit:** Never rejects valid whitespace/indentation shifts. |
| **Compaction Loss** | Context drop at 14,336 tokens. | **`.git/swe/traces/` Write-Through Buffer:** Preserves symbol index & edits across turns. |
| **Syntax Errors in Patches** | Broken python syntax or undefined variables. | **Auto-Smoke Check & Undefined-Name Linter:** Executes 5s pytest smoke check and verifies AST variables before `finalize.py`. |

---

## 3. Immediate Action Plan to Reach the Gold Medal

### Step 1: Submit `S15` as Primary Champion (Immediate)
The submission slot freed up by `S1` allows us to immediately submit `S15`:
```bash
uv run python -m harness.submit \
  --tag S15 \
  --hypothesis "S15 ARGON/FABLE v4: lean 11.25h budget, auto-smoke test, reverse-caller indexing, AST undefined-name check"
```
*Expected Lift:* Resolving the 3 timeout starvation tasks + syntax errors alone projects an increase of **+3 to +5 tasks**, placing us squarely in the `0.22 - 0.25` Gold Medal bracket.

### Step 2: Decorrelated Final Submission (`S14` / $T=1.0$)
- In SWE-agent competitions, the final standing is scored on the **private hidden dataset** (120 tasks).
- Public leaderboard scores are best-of-many draws. Submitting two identical or near-identical deterministic runs ($T=0.2$) wastes our second final submission slot.
- Submit `S14` ($T=1.0, \text{top\_k}=64$) as **Final B**. If `S15` gets trapped in a local deterministic minimum on a hidden test task, `S14`'s diverse sampling explores alternate patch paths.

### Step 3: Attack the Small-Model Track Bonus (`E13` / E4B LoRA)
- The Small-Model track (models $\le 4\text{B}$) has its own dedicated prizes, and the current public leaderboard winner is scoring only **`0.06`**!
- Using `harness/distill_filter.py` and `harness/lora_prep.py`, fine-tune an adapter on verified 31B trajectories. Even resolving 5–8 tasks with E4B would dominate the small-model prize tier.

### Step 4: Strict Adherence to the Endgame Protocol
- **Do not churn code after Nov 20:** Reserve the final 5 days exclusively for measuring variance and protecting against platform scorer hiccups.
- **Select Finals via Robustness, not Stochastic LB Spikes:** Choose the submission with the highest average success rate across diverse repos rather than a lucky 1-task LB draw.
