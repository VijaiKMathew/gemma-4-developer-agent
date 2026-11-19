# Architecture Decision Records (ADR) — Gemma 4 Developer Agent

**Status:** ACCEPTED — all recorded decisions remain in force.  
**Last Updated:** 2026-11-19 03:25:00 UTC  

---

## D1 — Single `LlmAgent`, Four Tools
**Decision:** One root `LlmAgent` with `run_command`, `read_file`, `get_status`, `submit_patch`, plus the container `swe` skill.  
**Evidence:** Multi-agent setups (coder-analyzer, voting ensembles) fail due to timeout overruns and serialization bugs in ADK 1.36.  
**Consequence:** No sub-agents, no graph tools, no `ParallelAgent`.

---

## D2 — Heredoc Editor over Native `edit_file`
**Decision:** Route all edits through `run_command` + `.git/swe/edit.py` via bash heredocs (`<<'SWE_EOF'`), not native `edit_file`.  
**Evidence:** The vLLM tool-call parser mangles long strings ending in backticks (25.6% failure rate). Heredocs bypass this completely.  
**Consequence:** Keep native `edit_file` out of the 31B bundle.

---

## D3 — Gold-Solvable Panel
**Decision:** Benchmark agents primarily on the 21 tasks whose reference patch passes in our environment (`configs/panel_solvable.json`).  
**Evidence:** Unsolvable environment gaps distort CV signal.  
**Consequence:** Solvable panel is the primary discriminator.

---

## D4 — 12-Hour Budget Ceiling & Lean-Fit Formula
**Decision:** Enforce worst-case hours $\le 11.5$ hours via the formula $\frac{120 \times (\text{max\_time} + 0.5) + 15}{60} \le 11.5\text{h}$.  
**Evidence:** 8-minute family calculates to 17.25h and risks catastrophic container timeout.  
**Consequence:** Lean 5.0m / 28 calls / 80 turns / 240s timeout fits at 11.25h and is shippable immediately.

---

## D5 — Dual-Track Portfolio Selection
**Decision:** Select two complementary final submissions (Track A Public Maximizer + Track B Defensive Anchor).  
**Evidence:** Public scores fluctuate with $\text{SD} \approx 1.5$–$2.2$ tasks. The union of Track A ($S_{43}$) and Track B ($S_{42}$) resolves 20/40 discriminating tasks (50.0% coverage), projecting Private LB $\ge 0.3016$.  
**Consequence:** Pre-flight verify Track A ($S_{43}$), Track B ($S_{42}$), Stochastic Explorer ($S_{44}$), and Small Model ($E_{25}$).

---

## D6 — Elimination of Auto-Smoke Subprocess Trap
**Decision:** Completely strip background pytest executions from `edit.py`.  
**Evidence:** TreeSHAP forensic analysis proved auto-smoke pytest executed without `PYTHONPATH=/workspace`, verifying clean installed wheels in site-packages rather than edits, and misleading the model into premature exits on 26.9% of tasks.  
**Consequence:** Pure Clean S1 Engine restored in $S_{43}$.

---

## D7 — 240-Second Phase-2 Command Timeout
**Decision:** Expand `timeout_seconds` in `eval_config.yaml` from 60s to 240s.  
**Evidence:** Grader reuses `timeout_seconds` for Phase-2 verification. Container CPU takes 90–150s on heavy suites (`fastapi`, `requests`), which were being terminated with SIGKILL at 60.0s.  
**Consequence:** $S_{43}$ allows heavy test suites to verify to completion.

---

## D8 — Call 18 Finalize Mandate
**Decision:** Impose an absolute mandate in `prompts/system.md` to call `finalize.py` and `submit_patch()` once tool call count reaches 18.  
**Evidence:** Prevents turns 19–28 from burning budget on cyclic exploration, guaranteeing that a valid patch is always delivered.  
**Consequence:** Eliminates empty-patch submission failures.

---

## D9 — Automated Pre-Flight Repository Integrity Gates
**Decision:** Enforce 4 mandatory gates (`check_submission.py`, `check_champion.py`, `check_secrets.py`, `pytest -q`) before any candidate is submitted.  
**Evidence:** Prevents broken configs, invalid manifest hashes, or credential leaks from contaminating the Kaggle submission queue.  
**Consequence:** 100% submission validity guarantee.
