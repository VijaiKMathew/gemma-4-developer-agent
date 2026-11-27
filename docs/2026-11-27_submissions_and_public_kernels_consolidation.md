# Submissions, Panel Audit & Public Kernel Consolidation (`2026-11-27`)

**Baseline Champion:** `S49` (`0.18` Public LB, `ref 58762101`, `18/21` panel)  
**Latest Scored Submission:** `S54` (`0.13` Public LB, `ref 58932233`)  
**Latest 4xL4 Panel Eval:** `S57` (`17/21` panel, `agent_phase_s_mean: 175.6s`)  

---

## 1. Where the Score Improved vs. Reduced

| Candidate | Public LB | Panel (21) | Key Config | Outcome & Root Cause |
| :--- | :--- | :--- | :--- | :--- |
| **`S48`** | `0.12` | — | `T=0.2, think=2048, 5.0m/240s` | Deterministic mode collapse on ambiguous/multi-step tasks. |
| **`S49`** | **`0.18`** | **`18/21`** | `T=0.6, think=2048, 6.0m/300s` | **+0.06 LB jump:** `T=0.6` broke mode collapse; `6.0m` + `300s` prevented empty-patch timeouts. |
| **`S54`** | `0.13` | — | `T=0.6, think=2048, 5.0m/240s` | **-0.05 LB regression:** Tightening `6.0m -> 5.0m` and `300s -> 240s` + forcing Call-2 edits caused premature/unverified patches. |
| **`S57`** | — | `17/21` | `T=0.3, think=3072, 6.0m/240s` | **-1 panel task vs `S49`:** `fastapi_9425` ended with `patch_len=0`; `fastapi_14616`, `rich_3506`, `rich_3521` still failed. Did not clear `>= 19/21` gate. |

---

## 2. Lessons from Top Public Kernels (`LB 0.22`)

From `bliverrigpdoge/lb-0-22-3-tweaks-40-tool-calls-no-training` (`LB 0.22`, 171 votes):
1. **Generous Call & Time Headroom (`40` tool calls, `8.0m` max time, `thinking_budget: 4096`, `T=0.2`):** Instead of starving the agent at `5.0m`, giving `8.0m` with fast-exit on easy tasks lets hard tasks finish without hitting `patch_len=0`.
2. **One-Word Fast Exit After `submit_patch`:** Instruct the agent to reply with a single word after calling `submit_patch` instead of generating a multi-sentence summary, saving ~15–20s per task.
3. **Pin Task Statement at End of System Prompt:** Appending the full issue text at the end of the system prompt prevents the agent from losing the exact specification after ADK context compaction.

---

## 3. Consolidated Action Plan

1. **Do NOT dispatch `S57`** (failed `>= 19/21` panel gate at `17/21`).
2. **Restore `S49`'s winning `6.0m / 300s` envelope** (or `7.0m` with one-word fast-exit) and combine with `test_run.py` + `_prune_untracked_scratch` + pinned task statement before the next Kaggle dispatch.
