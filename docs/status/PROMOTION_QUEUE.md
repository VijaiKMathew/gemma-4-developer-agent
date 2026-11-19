# Promotion Queue & Next Candidate Dispatch Order

**Competition:** `gemma-4-developer-agent` (Featured, $75,000, deadline 2026-12-02)  
**Last Updated:** 2026-11-19 02:50:00 UTC  

---

## 1. Current Champion Standing

- **Active Champion:** **$S_{43}$**
- **Kaggle Submission Ref:** `58532003`
- **Config Hash:** `703d1d018ecbdc6438b75b1df5c6247c581b77545d92107b30209efdf23216e8`
- **Status:** `SubmissionStatus.PENDING` (Dispatched 2026-11-19 00:24:34 UTC)
- **Baseline Anchor:** $S_1$ (Public Score: 0.15)
- **Promotion Gate:** If $S_{43}$ Public Score $> 0.1500$, promote to official Champion. If score $\le 0.1500$, retain $S_1$ as baseline anchor and analyze per-task regrade traces.

---

## 2. Dispatch Order for Next Available Submission Slot

The moment Kaggle finishes scoring $S_{43}$ (or reports terminal status), dispatch the next orthogonal candidate based on the dual-track priority:

### Priority 1: Track B Defensive Anchor ($S_{42}$)
- **Candidate:** `candidates/S42/bundle`
- **Config Hash:** `154738129d6c`
- **Hypothesis:** Track B honest CV defensive anchor with orthogonal AST fallback and surgical blast radius.
- **Dispatch Command:**
  ```bash
  uv run python -m harness.submit --tag S42 --hypothesis "Track B honest CV defensive anchor with orthogonal AST fallback"
  ```

### Priority 2: Stochastic Private Explorer ($S_{44}$)
- **Candidate:** `candidates/S44/bundle`
- **Config Hash:** `6696059e3883`
- **Hypothesis:** High-entropy stochastic explorer at $T=0.85$, $\text{top\_p}=0.95$ for Private LB shakeup resistance.
- **Dispatch Command:**
  ```bash
  uv run python -m harness.submit --tag S44 --hypothesis "Decorrelated stochastic explorer @ T=0.85, Top-p=0.95"
  ```

### Priority 3: Small-Model Bonus Track ($E_{25}$)
- **Candidate:** `candidates/E25/bundle`
- **Config Hash:** `f84137fcee4c`
- **Hypothesis:** Gemma 4 E4B + PEFT/LoRA adapter bonus track for the $10,000 Small Model Prize.
- **Dispatch Command:**
  ```bash
  uv run python -m harness.submit --tag E25 --hypothesis "Gemma 4 E4B + PEFT/LoRA adapter bonus track"
  ```

---

## 3. Mandatory Pre-Submission Gates

Before any submission is pushed to Kaggle, all 4 repo gates MUST exit 0:
1. `uv run python check_submission.py`
2. `uv run python check_champion.py`
3. `uv run python check_secrets.py`
4. `uv run pytest -q` (524 tests)
