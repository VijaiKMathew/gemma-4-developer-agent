# Pending Tasks & Operational Queue

**Competition:** `gemma-4-developer-agent` (Featured, $75,000 + $10,000 Small-Model Bonus, deadline `2026-12-02 23:59 UTC`)  
**Last Updated:** 2026-11-27 (`main` @ `b431c28`)  
**Certified Champion:** `S49` (`0.18` Public LB, `ref 58762101`)  
**In-Flight Submission:** `S54` (`ref 58932233`, SHA `9a8904014c01`, `PENDING`)

---

## 1. Slot 1 (In-Flight): Monitor & Sync `S54` (`ref 58932233`)

- [ ] **Task 1.1: Poll & Sync `S54` Public LB Score**
  - **Config:** `T=0.6, think=2048, 5.0m / 28 calls / 80 turns / 240s` (`11.25h` safe gate), Call-2 Instant Edit, `_prune_untracked_scratch`, fast finalize.
  - **Command:**
    ```bash
    uv run python -m harness.submit --status && uv run python -m harness.sync
    ```

---

## 2. Slot 2 (Nov 27–28): Build & Dispatch `S55` (Track A v20 Top-50 Anchor)

- [ ] **Task 2.1: Implement Remaining Open v20 Defects in Isolated Worktree**
  - `F-01` (P0): Install `/workspace/.git/swe/test_run.py` via `localize.py:install_editor()` and route `system.md:36` through it (activates `compress_traceback()`, `extract_failure_frame()`, Outdated-Test Guard without `SWE_ENABLE_AUTO_SMOKE`).
  - `F-05` (P0): Emit `CROSS-FILE COMPANIONS` alongside same-file `COMPANION SITES` in `localize.py:479`.
  - `F-07` (P0): Add 120s empty-patch runtime alarm (`[NO EDIT YET: patch=0B]`) in `edit.py` / `test_run.py` / `localize.py`.
  - `F-04` (P1): Trigger `[RECAP]` at `calls >= 2` or `elapsed >= 90s` in `edit.py:133`.
  - `F-11` (P1): Add `vllm 0.19.1` square-bracket strip rule and remove `list[str]` literal from `system.md:33`.
  - `F-12` (P1): Center 65-line `SOURCE OF #1` slice on highest-scoring query identifier in `localize.py:601-609` when no quoted literal matches.
  - `F-02` & `F-03` (P2): Fix submission-level Best-of-2 math in `harness/variance_audit.py:53-68` and `evaluation.max_time_minutes` / `11.5h` gate in `check_submission.py:55-64`.
- [ ] **Task 2.2: Verify & Dispatch `S55` Immediately Once `S54` Clears Queue**
  - **Command:**
    ```bash
    uv run pytest -q && uv run python check_submission.py && uv run python check_secrets.py && uv run python -m harness.verify
    uv run python -m harness.submit --tag S55 --dry-run
    uv run python -m harness.submit --tag S55 --hypothesis "S55 v20 Top-50 Anchor: live test_run.py compression, cross-file companions, early RECAP, 120s empty-patch alarm, bracket-strip"
    ```

---

## 3. Slot 3 (Nov 28–29): Panel-Gate & Dispatch `S56` (Track B v20 Orthogonal Partner)

- [ ] **Task 3.1: Run 1 Bundled 4xL4 Panel Eval for `S56`**
  - **Config:** Pure fused-W4A16 31B (`T=0.4, top_p=0.95, think=3072, 6.0m / 28 calls / 84 turns / 240s`, Direct-to-Edit + 2-Pass Spec-Diff Audit) — structurally decorrelated from `S55` (`rho ~ 0.58`).
  - **Gate:** `>= 19/21` resolved and projected runtime `<= 10.5h`.
  - **Command:**
    ```bash
    uv run python -m harness.eval_candidate --tag S56 --panel solvable --n 21 --push
    ```
- [ ] **Task 3.2: Dispatch `S56` Once `S55` Clears Queue**
  - **Command:**
    ```bash
    uv run python -m harness.submit --tag S56 --hypothesis "S56 v20 Track B Orthogonal Deep Generalizer: T=0.4, think=3072, 6.0m/28c (4xL4 panel-gated)"
    ```

---

## 4. Slots 4–5 & Freeze (Nov 29 – Dec 2, 23:59 UTC)

- [ ] **Task 4.1 (Slot 4, Nov 29–30):** Build & dispatch data-driven `S57` (v20.1 refined winner from `S54`/`S55`/`S56` live LB feedback).
- [ ] **Task 4.2 (Slot 5, Nov 30–Dec 01):** Dispatch variance-hedge rerun of best `>= 0.22–0.24` candidate to clear the Public LB `0.22` tie block (or `E26` only if explicitly trading Private Top-50 Slot 2 for the `$10k` Small-Model Bonus).
- [ ] **Task 4.3 (Freeze, before Dec 2 23:59 UTC):** Lock final 2 decorrelated submissions in Kaggle UI (`Track A` + `Track B`).

---

## 5. Deprioritized (Evidence-Gated Hold)

- [x] **31B LoRA SFT (`kernels/lora_train/`) — HELD BY EMPIRICAL EVIDENCE:** Unmerged W4A16 LoRA at `batch_size=1` cuts throughput 27%–45% (`+90.5s/task`, `p=0.006`) and risks 12h/per-task timeouts. Keep 31B pure fused-W4A16 base through Dec 2.
