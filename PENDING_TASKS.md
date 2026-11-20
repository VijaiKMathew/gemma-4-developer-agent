# Pending Tasks & Operational Queue

**Competition:** `gemma-4-developer-agent` (Featured, $75,000, deadline 2026-12-02)  
**Last Updated:** 2026-11-20 21:48:00 +08:00  
**Repository Branch:** `main`  

---

## 1. Live In-Flight Submission (Active Queue)

- [ ] **Task 1: Check Active Submission S45 (`Ref 58604051`)**
  - **SHA-256:** `49962eea516c86b5006f41a9bc2eb984f09a44101b677b3ce7429f8f0d017fc8`
  - **Dispatched:** `2026-11-20 08:26 UTC`
  - **Command to Check & Sync:**
    ```bash
    uv run python -c "from harness.submit import kaggle; print(kaggle('competitions', 'submissions', 'gemma-4-developer-agent'))"
    uv run python -m harness.sync
    ```

---

## 2. Immediate Next Dispatch (Once S45 Completes — Queue Lock Clear)

- [ ] **Task 2.1: Dispatch Track A Neon v16 Champion (`S48`, 11.25h Safe Gate)**
  - **SHA-256:** `f15e996620de9e28e7bbbf16641774423618c8e92b0ec8a53d27fb63a4d750a3`
  - **Spec:** `T=0.2, top_p=0.95, thinking_budget=2048, 5.0m / 24 calls / 72 turns / 240s`, 3,924 B universal-protocol TDD prompt, 3,600-char compaction-safe `localize.py`, expanded TDD scratch purge in `finalize.py`.
  - **Command:**
    ```bash
    uv run python -m harness.submit --tag S48 --hypothesis "Neon v16 Track A: 2048 thinking budget + 3.9KB universal TDD prompt + 3600B compaction-safe localize"
    ```

- [ ] **Task 2.2: Gate & Dispatch Track B Orthogonal Explorer (`S49`, 6.0m Stochastic Portfolio)**
  - **SHA-256:** `82b82a42bd6b64275114cbe11a2a93202eefdf6a3f35d286a86dc60c857960c9`
  - **Spec:** `T=0.6, top_p=0.95, thinking_budget=2048, 6.0m / 26 calls / 78 turns / 240s`.
  - **4xL4 Panel Gate Command (to unlock 6.0m budget gate):**
    ```bash
    uv run python -m harness.eval_candidate --tag S49 --panel solvable --n 21 --push
    ```
  - **Submission Command (once panel summary proves <= 11.5h projected):**
    ```bash
    uv run python -m harness.submit --tag S49 --hypothesis "Neon v16 Track B: T=0.6 6.0m stochastic explorer for Best-of-2 portfolio union"
    ```

---

## 3. Stage 3 Global Optima: 31B LoRA Post-Training (Target 0.32–0.35+)

- [ ] **Task 3.1: Push Repaired 31B LoRA SFT Trainer (`kernels/lora_train/`)**
  - Verified fixes: `{{{call_body}}}` interpolation, `-100` assistant-only loss masking, zero random-noise fallback, `resolved is not False` rejection sampling.
  - Run on Kaggle 4xL4 GPU quota, package adapter into next `S50` candidate, and validate via `harness.audit_config` + `harness.build_submission`.
