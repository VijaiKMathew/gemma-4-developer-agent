# Next Steps & Operational Roadmap

**Competition:** `gemma-4-developer-agent` (Featured, $75,000, deadline 2026-12-02)  
**Last Updated:** 2026-11-19 02:50:00 UTC  

---

## 1. Immediate Operational Phase (Active Monitoring)

- [ ] **Monitor Active Submission $S_{43}$ (Ref `58532003`)**
  - Check status periodically using `uv run python -m harness.scorer_watch` or Kaggle MCP.
  - Expected completion window: ~06:00–10:00 UTC.
  - Current status: `SubmissionStatus.PENDING`.

---

## 2. Immediate Post-Resolution Execution

- [ ] **Step 1: Ledger & Score Synchronization**
  - Execute `uv run python -m harness.sync` to sync the public score into `runs.csv`.
- [ ] **Step 2: Champion Evaluation**
  - If Public Score $> 0.1500$, confirm $S_{43}$ as new reigning Champion in `CHAMPION.json`.
  - Update `s43_score` in `CHAMPION.json`.
- [ ] **Step 3: Kernel Artifact Extraction & Regrading**
  - Download `per_task.jsonl` from the completed submission kernel.
  - Run local sandbox regrade with 8 parallel jobs:
    ```bash
    uv run python -m harness.local_sandbox --regrade-kernel build/kernel_S43 --jobs 8
    ```
- [ ] **Step 4: Dispatch Next Orthogonal Candidate**
  - Dispatch **Track B Defensive Anchor ($S_{42}$)** to establish our 2-submission portfolio:
    ```bash
    uv run python -m harness.submit --tag S42 --hypothesis "Track B honest CV defensive anchor with orthogonal AST fallback"
    ```

---

## 3. Weekly GPU Reset & Medium-Term Engineering Tasks

- [ ] **8.0-Minute Budget Escalation Arm ($S_{41\text{-}8\text{m}}$)**
  - Run 4xL4 evaluation on solvable tasks (21 tasks) with 8-minute cap:
    ```bash
    uv run python -m harness.eval_candidate --tag S41-8m --panel solvable --n 21 --push
    ```
  - Verify that projected hours $\le 11.0$ hours before unlocking submission.
- [ ] **Small-Model E4B LoRA SFT Distillation ($E_{25}$)**
  - Fine-tune Gemma-4-E4B on 3,400 curated SWE-bench trajectories in `data/distill/distill_filtered_scored.jsonl`.
  - Compile weights into `candidates/E25/bundle/adapters/swe_lora/adapter_model.safetensors`.
  - Target: Capture the $10,000 Small Model Prize.
