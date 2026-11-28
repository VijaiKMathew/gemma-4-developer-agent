# General Task-Solving Strategy for Public & Private Splits (`gemma-4-developer-agent`)

**Date:** `2026-11-28`  
**Competition:** `gemma-4-developer-agent` (58 Public / 58 Private / ~120 sequential hidden tasks, 12.0h on 4x NVIDIA L4 GPUs)  
**Certified Champion:** `S49` (`0.18` Public LB, `ref 58762101`, `18/21` panel, `8.49h` projected)  
**In-Flight Submission:** `S58` (`ref 59011031`, `T=0.60, think=2048, 5.0m/28c/240s`, one-word fast exit)  

---

## 1. Empirical Evidence: What Works vs. What Fails

| Candidate | Public LB | Panel (21) | Key Config | Verified Outcome |
| :--- | :--- | :--- | :--- | :--- |
| **`S48`** | `0.12` | — | `T=0.20, think=2048, 5.0m/240s` | Deterministic mode collapse on ambiguous tasks. |
| **`S49`** | **`0.18`** | **`18/21`** | `T=0.60, think=2048, 6.0m/300s` | **+0.06 LB jump:** `T=0.60` broke mode collapse; `6.0m/300s` prevented empty-patch timeouts (`mean_agent_s = 217.2s`, `8.49h` projected). |
| **`S54`** | `0.13` | — | `T=0.60, think=2048, 5.0m/240s` | **-0.05 LB regression:** Tightening `6.0m -> 5.0m` and `300s -> 240s` caused premature/unverified patches. |
| **`S57`** | — | `17/21` | `T=0.30, think=3072, 6.0m/240s` | `fastapi_14616` (`369.9s`) and `rich_3506` (`365.1s`) timed out at `6m 00s`; `fastapi_9425` exited with `patch_len=0` at `4m 09s`; `rich_3521` failed correctness at `5m 30s`. |

---

## 2. The General Way of Solving Public & Private Tasks (~120 Tasks / 12.0h)

1. **Sampling (`T=0.60, top_p=0.95, top_k=64, thinking_budget=2048`):**
   - `T=0.60` + `thinking_budget=2048` (`S49` proven) avoids both `T=0.20–0.30` mode collapse and `thinking_budget=3072–4096` turn-latency blowup.
2. **Wall-Clock Envelope (`6.0m–7.0m / 300s` + One-Word Fast Exit):**
   - Starving hard tasks at `5.0m / 240s` (`S54`) caps resolution. Restoring `6.0m / 300s` (as in `S49`) while keeping **one-word fast exit (`"Done."`)** after `submit_patch` lets easy tasks finish in ~2–3 minutes and gives hard tasks (`fastapi_14616`, `rich_3506`) room to complete within the 12.0h ceiling.
3. **4-Phase Tool Loop (`localize.py` -> `edit.py` -> `test_run.py` -> `finalize.py` -> `submit_patch`):**
   - `localize.py` (`MAX_OUT_CHARS=3600`, `100%` File@1 recall, `0%` footer truncation, `CROSS-FILE COMPANIONS`).
   - `edit.py` (`_prune_untracked_scratch` prevents `repro.py` contamination; `[RECAP]` at `calls >= 2 or elapsed >= 90s`; `120s` empty-patch alarm).
   - `test_run.py` (traceback compression + failure frame extraction + Outdated-Test Guard).
   - `finalize.py` (AST/import/export audit before `submit_patch`).
4. **Context Compaction Defense (Pinning Task Statement):**
   - Appending the full issue specification at the end of the system prompt (as demonstrated in `bliverrigpdoge/lb-0-22-3-tweaks-40-tool-calls-no-training`) prevents specification loss after ADK context compaction on long trajectories.
