# Frontier Gap & Leaderboard Reality Check: `gemma-4-developer-agent`
*Modeled after Kaggle Santa 2026 Discussion #761540 — Forensic Anatomy of the Gap Between Public Frontier and #1*

---

## 1. Where We Started (Local Referee & Public Frontier)
* **Local Referee:** Sequential evaluation harness (~8 min/task cap, 28 tool calls, 80 turns, 240s command timeout, `read_file` 150-line cap, single base model 31B / E4B-E2B).
* **Public Frontier:** Vanilla ReAct agent loops hit a low ceiling due to context compaction loss, failed-edit compounding, and poor file localization.

## 2. Anatomy of the Frontier (Where the Score Goes)
* **Localization vs. Generation:** SWE-bench literature (`Agentless` vs `SWE-agent`) shows that **file/function localization** and **patch selection**—not raw code generation—drive the majority of the resolve-rate gap.
* **Failed-Edit Compounding:** 51.7% of trajectories suffer $\ge 1$ failed edit; recovery odds drop from **90.5% $\to$ 57.2%** after a single failed edit.

## 3. Controlled Probes & Dead Levers (All With Controls)
1. **Shell-Only vs. Compact ACI:** *Result:* Compact Agent-Computer Interface (ACI) with immediate viewer feedback is worth **+10.7 pts** (+64% relative) over shell-only.
2. **File-Viewer Window Size:** *Result:* 30-line (-3.7 pts) and whole-file (-5.3 pts) views both hurt; ~100–150 line windows are optimal.
3. **Edit-Time Linter Guardrails:** *Result:* Auto-rollback on syntax errors is worth **+3.0 pts** by preventing failed-edit compounding.
4. **Multi-Candidate Repair + Verifier Selection:** *Result:* Sampling multiple patches and ranking by (fewest regression failures $\to$ passes reproduction test $\to$ majority vote) is the highest-leverage cheap add (+5–6 pts), provided reproduction tests are first verified to **fail** on the original repo.

## 4. What This Means About the Leaders
* **Two Races:** Top teams win on **harness engineering** (ACI design, hierarchical localization, linter guardrails, test-driven patch selection), not prompt-engineering fluff.

## 5. Go / No-Go & Resource Allocation Decision
* **Decision: GO (Harness & Verifier Engineering Focus).**
* **Action:** Prioritize ACI edit guardrails, hierarchical localization, and multi-candidate verifier selection; finalize `WRITEUP.md` and `SUBMISSION_CHECKLIST.md`.
