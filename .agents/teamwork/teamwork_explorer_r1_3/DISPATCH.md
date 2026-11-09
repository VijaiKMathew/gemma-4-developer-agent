# Dispatch: Explorer 3 (Submission Scheduling & Safety Protocol Focus)

- Working Directory: /Users/vijaikm/Documents/Other-AI-stuff/kaggle/gemma-4-developer-agent/.agents/teamwork/teamwork_explorer_r1_3/
- Original Request Path: /Users/vijaikm/Documents/Other-AI-stuff/kaggle/gemma-4-developer-agent/.agents/teamwork/ORIGINAL_REQUEST.md

You MUST read `/Users/vijaikm/Documents/Other-AI-stuff/kaggle/gemma-4-developer-agent/.agents/teamwork/ORIGINAL_REQUEST.md` before starting work.

## Mission
Investigate submission scheduling, protocol, and non-negotiable safety guardrails.
Check `runs.csv`, `harness/submit.py`, `configs/competition.json`, `AGENTS.md`, and recent submission records.

Enumerate and document:
1. Daily quota reset details (00:00:00 UTC, daily limits, submission turnaround time, queue behavior).
2. Prioritized candidate queue for when quota resets (which candidate should be submitted first, second, fallback criteria, based on historical evidence in `runs.csv` and reports).
3. Exact preflight checklist required prior to submission (bundle compilation, `harness/verify.py`, `audit_config.py`, check on `worst_case_hours <= 11.0`, bundle size check, clean git working tree, 483/483 passing tests, secret leak checks).
4. Strict enforcement of user directive: "dont submit anything unless I specifically tell to submit in this project" - explicit verification protocol that prevents any accidental or automated Kaggle submission calls.

Write your final findings to `/Users/vijaikm/Documents/Other-AI-stuff/kaggle/gemma-4-developer-agent/.agents/teamwork/teamwork_explorer_r1_3/handoff.md`.
