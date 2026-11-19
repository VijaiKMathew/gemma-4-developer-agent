# Top-10 Leaderboard Master Playbook: Breakthrough Execution (`0.15` → `0.24–0.29+`)

**Updated:** 2026-11-19  
**Competition:** [Google — The Gemma 4 Developer Agent Competition](https://www.kaggle.com/competitions/gemma-4-developer-agent) ($110,000 Total Prize Pool)  
**Key Deadlines:** Entry & Team Merge `2026-11-25` | Final Submission `2026-12-02`  
**Current Baseline:** `S1` (`0.1500` = 9 / 58 public tasks; `16 / 21` = 76.2% on local solvable panel)  
**Target Top-10 Cutoff:** **`&ge; 0.2414`** (**14 to 17 / 58 public tasks**; **29 to 35 / 120 private tasks**)  
**Active Champion:** `S43` (Ref `58532003`, Status: `PENDING`)

---

## 1. The Quantitative Reality: Bridging the +5 to +8 Task Gap

On the 58-task public leaderboard (and 120-task private evaluation set), the score gap between the baseline (`0.1500`) and the Top-10 gold cutoff (`0.2414`) is **5 to 8 additional solved tasks**:

| Leaderboard Tier | Public Score | Public Tasks Solved (`/ 58`) | Private Tasks Equivalent (`/ 120`) | Core Capability Required |
|---|---|---|---|---|
| **Current Baseline (`S1`)** | `0.1500` | 9 / 58 | ~18 / 120 | Clean 4-tool lean baseline (`5.0m / 20 calls`) |
| **Over-Engineering Plateau (`S15`–`S33`)** | `0.1000–0.1300` | 6–8 / 58 | ~12–16 / 120 | Regressed due to 60s CPU timeouts & auto-smoke unedited wheel false-passes |
| **Top-50 Competitive Cluster** | `0.1896–0.2241` | 11–13 / 58 | ~23–27 / 120 | 100% File@1 AST+BM25 localization with minimal edit blast radius |
| **Top-10 Cutoff (Ranks #2–#10)** | **`&ge; 0.2414`** | **14–15 / 58** | **29–31 / 120** | Pure Clean S1 Engine + 240s Phase-2 timeout + Call 18 finalize mandate ($S_{43}$) |
| **Rank #1 Frontier** | **`0.2931`** | **17 / 58** | **35+ / 120** | Dual-track Best-of-2 union selection ($S_{43}$ Track A + $S_{42}$ Track B) |

---

## 2. Multi-Paradigm Breakthrough Levers

1. **Elimination of the Auto-Smoke Trap:**
   - Previous iterations ($S_{15}$–$S_{33}$) ran pytest inside `edit.py` without `PYTHONPATH=/workspace`. This tested pre-installed wheels in `site-packages`, misled the model into believing bugs were fixed, and produced no-op diffs on 26.9% of tasks.
   - Fixed in $S_{43}$ by returning to the Pure Clean $S_1$ inner loop.
2. **240s Command Timeout Ceiling:**
   - Expanded `timeout_seconds: 240` in `eval_config.yaml` to ensure single-core CPU execution on Kaggle containers finishes heavy test suites (`fastapi`, `requests`, `pydantic`) without SIGKILL termination.
3. **Dual-Track Risk Hedging:**
   - **Track A (Offensive Public Maximizer — $S_{43}$):** Seeks maximum public task resolution.
   - **Track B (Defensive Private Anchor — $S_{42}$):** AST symbol query fallback for opaque issues (<20 words) with minimal edit blast radius.
   - **Stochastic Explorer ($S_{44}$):** High-entropy sampling ($T=0.85$, $p=0.95$) for private shakeup resilience.
   - **Small-Model Track ($E_{25}$):** Fine-tuned Gemma 4 E4B for the $10,000 bonus track.
