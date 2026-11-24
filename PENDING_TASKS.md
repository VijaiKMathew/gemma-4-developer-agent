# Pending Tasks & Operational Queue

**Competition:** `gemma-4-developer-agent` (Featured, $75,000, deadline 2026-12-02)  
**Last Updated:** 2026-11-23  
**Repository Branch:** `main` (merged from `feat/v17-top10-loop-swarm`)

---

## 1. Immediate Kaggle Dispatch — Track A Public Top-10 Anchor (`S52`)

- [ ] **Task 1: Submit Track A v17 Precision Anchor (`S52`)**
  - **Config:** Pure fused-W4A16 31B (`T=0.2, top_p=0.95, thinking_budget=2048, 5.0m / 28 calls / 80 turns / 240s`, `11.25h <= 11.5h` instant-dispatch gate).
  - **v17 Fixes:** `edit.py` scratch-file creation guard, pytest traceback compression (~30% token saving), outdated-test guard, `localize.py` `COMPANION SITES (>100L)` horizon map, compaction-resilient `recap.txt`, and 28-call headroom.
  - **Command:**
    ```bash
    uv run python -m harness.submit --tag S52 --hypothesis "v17 Track A Precision Anchor: 28 calls, scratch-guard, companion-sites, traceback compression, outdated-test rule"
    ```

---

## 2. Panel-Gate & Dispatch Track B Orthogonal Explorer (`S51`)

- [ ] **Task 2.1: Run Single Bundled 4xL4 Panel Eval for `S51`**
  - **Config:** Pure fused-W4A16 31B (`T=0.7, top_p=0.95, thinking_budget=4096, 6.5m / 28 calls / 80 turns / 240s`) — orthogonal to `S52` on both temperature and thinking depth.
  - **Command:**
    ```bash
    uv run python -m harness.eval_candidate --tag S51 --panel solvable --n 21 --push
    ```
- [ ] **Task 2.2: Dispatch `S51` (or fallback panel-cleared `S49`, 18/21 @ 8.49h) Once `S52` Clears Queue**
  - **Command:**
    ```bash
    uv run python -m harness.submit --tag S51 --hypothesis "v17 Track B Orthogonal Deep Explorer: T=0.7, thinking=4096, 6.5m/28 calls (4xL4 panel-gated)"
    ```

---

## 3. Deprioritized (Evidence-Gated Hold)

- [x] **31B LoRA SFT (`kernels/lora_train/`) — HELD BY EMPIRICAL EVIDENCE:** Controlled November 2026 benchmarks show unmerged W4A16 LoRA at `batch_size=1` cuts episode throughput 27%–45% (`+90.5s/task`, `p=0.006`) and trails pure base 31B on unseen repos. Do not burn remaining GPU quota or 24h submission slots on 31B LoRA before Dec 2.
