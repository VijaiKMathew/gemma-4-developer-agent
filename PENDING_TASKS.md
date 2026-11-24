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

## 3. Staged Candidates for Queue Dispatch ($S_{50}$ & $S_{51}$)

- [ ] **Task 3.1: Live Kaggle Dispatch of Anti-Deadlock Champion (`S50`)**
  - **Tag:** `S50` (Track A Anchor Anti-Deadlock Champion)
  - **SHA-256:** `b7d68859bcb39aa87c7dc106fd1d4a86c9db4dc8ff70302c413e96aa614e2d13`
  - **Spec:** `T=0.2, top_p=0.95, thinking_budget=2048, 5.0m / 24 calls / 72 turns / 240s`, worst-case $11.25\text{ h} \le 11.5\text{ h}$ safe gate.
  - **Key Breakthrough:** Disarmed the Phase-2 reproduction script deadlock (which burned 14 turns and timed out on `fastapi_14616` and `rich_3506`). Re-anchored to Call 6 mandatory edit rule.
  - **Preflight Verification:** 100% PASS (`check_submission.py`, `check_champion.py`, `check_secrets.py`, `submit.py --dry-run`).
  - **Submission Command (Run immediately upon S49 completion):**
    ```bash
    uv run python -m harness.submit --tag S50 --hypothesis "Candidate S50: Anti-deadlock fast-cadence TDD prompt + Call 6 edit mandate + universal proxy rules"
    ```

- [ ] **Task 3.2: Staged Direct-to-Edit Champion (`S51`) in Reserve**
  - **Tag:** `S51` (Track A Pure Direct-to-Edit Champion)
  - **SHA-256:** `d08bc8849bbe940bba7531e3d900a47e138d87b880f396cd77da65222fb72e42`
  - **Spec:** `T=0.2, top_p=0.95, thinking_budget=2048, 5.0m / 24 calls / 72 turns / 240s`, worst-case $11.25\text{ h} \le 11.5\text{ h}$ safe gate.
  - **Key Breakthrough:** Completely purged Phase 2 (reproduction script writing) from the prompt. Immediate direct-to-edit instinct on Call 2 if `SOURCE OF #1` shows defect; Call 5 hard edit cutoff.
  - **Preflight Verification:** 100% PASS (`check_submission.py`, `submit.py --tag S51 --dry-run`).
  - **Submission Command (Run following S50 evaluation):**
    ```bash
    uv run python -m harness.submit --tag S51 --hypothesis "Candidate S51: Zero-reproduction direct-to-edit + Call 2-4 immediate patch instinct"
    ```

## 4. Deprioritized (Evidence-Gated Hold)

- [x] **31B LoRA SFT (`kernels/lora_train/`) — HELD BY EMPIRICAL EVIDENCE:** Controlled November 2026 benchmarks show unmerged W4A16 LoRA at `batch_size=1` cuts episode throughput 27%–45% (`+90.5s/task`, `p=0.006`) and trails pure base 31B on unseen repos. Do not burn remaining GPU quota or 24h submission slots on 31B LoRA before Dec 2.
