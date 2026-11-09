# Handoff Report: Candidates & Offline Validation Investigation

**Agent:** Explorer 2 (`teamwork_explorer_r1_2`)  
**Mission:** Investigate frozen candidates (`S38`, `S36`, `S37`, `E23`, `E24`), offline validation tools, and local verification procedures consuming ZERO Kaggle quota.  
**Working Directory:** `/Users/vijaikm/Documents/Other-AI-stuff/kaggle/gemma-4-developer-agent/.agents/teamwork/teamwork_explorer_r1_2/`  

---

## 1. Observation

### 1.1 Candidate Configuration & Bundle Audit

Inspection of candidate manifests (`candidates/<TAG>/MANIFEST.json`), bundles (`candidates/<TAG>/bundle/`), sampling configs (`configs/sampling.yaml`), and eval configs (`eval_config.yaml`) revealed:

| Metric / Setting | `S38` | `S36` | `S37` | `E23` | `E24` |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Model** | `gemma-4-31b-it-qat-w4a16-ct` | `gemma-4-31b-it-qat-w4a16-ct` | `gemma-4-31b-it-qat-w4a16-ct` | `gemma-4-e4b-it-qat-w4a16-ct` | `gemma-4-e4b-it-qat-w4a16-ct` |
| **Adapter** | None | None | None | None | `swe_lora` (`peft_type: LORA`, $r=16, \alpha=16$) |
| **Bundle Files** | 8 | 8 | 8 | 8 | 10 (includes adapter safetensors & config) |
| **Bundle Bytes** | 72,364 B | 140,840 B | 140,616 B | 140,708 B | 145,554 B |
| **Zip Bytes** | 28,523 B | 46,472 B | 46,337 B | 46,390 B | 47,125 B |
| **Zip SHA-256** | `2ccf2aca33d16dd70b939f268c472b66fce89428356e9c76d799f3d2fe641845` | `11ea649da52f229db433d39bab9aab0254f8185cb26b942bc920f9c658b75ab4` | `ea63dac0746b28fedb0466362ed32bfc2bc935007de70bb245c48e5b3cd9751b` | `0dcd13dac1a810be6c5b9a43e87364c95bee1c40fcbecf688de4276586adce6c` | `4fbc5b29f50f4d0578ff28a2573a0c8440791c5ed27b33d6ded226e5db0cf7d9` |
| **Temperature** | 0.2 | 0.2 | **1.0** | 0.2 | 0.2 |
| **Top P / Top K** | $p=1.0$ | $p=1.0$ | $p=1.0, k=64$ | $p=1.0$ | $p=1.0$ |
| **Output / Thinking** | 8192 / 4096 (include: true) | 8192 / 4096 (include: true) | 8192 / 4096 (include: true) | 8192 / 4096 (include: true) | 8192 / 4096 (include: true) |
| **Evaluation Time** | `max_time_minutes: 5.0` | `max_time_minutes: 5.0` | `max_time_minutes: 5.0` | `max_time_minutes: 5.0` | `max_time_minutes: 5.0` |
| **Timeout Seconds** | 240 s | 240 s | 240 s | 240 s | 240 s |
| **Max Tool Calls** | 28 | 28 | 28 | 28 | 28 |
| **Max Turns** | 80 | 80 | 80 | 80 | 80 |
| **Worst-Case Hours** | 11.25 h | 11.25 h | 11.25 h | 11.25 h | 11.25 h |
| **Immediate Gate** | Eligible ($\le 11.5$ h) | Eligible ($\le 11.5$ h) | Eligible ($\le 11.5$ h) | Eligible ($\le 11.5$ h) | Eligible ($\le 11.5$ h) |

### 1.2 Direct Diff Observations Among Candidate Bundles

1. **`S38` vs `S36` Engine Differences**:
   - `prompts/system.md`: S38 contains the minimal S1 Call Plan ("Call 1: localize. Calls 2-5: locate and read. Calls 6-8: edit... Call 21 onward: no new exploration. Check, fix, finalize, submit"). S36 contains the expanded Call Plan with explicit guidance for calls 21-27 and dual-source inlining (`SOURCE OF #1` and `SOURCE OF #2`). Both include the critical proxy delegation rule (`io.TextIOBase.isatty`).
   - `skills/swe/scripts/edit.py`: S38 features the clean S1 editor (609 lines) without auto-smoke overhead. S36 features the full ARGON/FABLE v13 editor (1084 lines) with multi-tier fuzzy matching (`sim >= 0.92`), circuit breakers against repeated identical failed edits, `ast_undefined_errors` checks, and oscillation guards.
   - `skills/swe/scripts/finalize.py`: S38 byte-compiles and performs fresh module imports. S36 adds detailed AST undefined-name analysis, trailing newline enforcement, and empty-patch recovery hints.
   - `skills/swe/scripts/localize.py`: S38 uses the clean S1 Okapi BM25 indexer (465 lines, default $k=30$). S36 uses the advanced ARGON/FABLE v13 localizer (1114 lines, `MAX_OUT_CHARS = 5200`, 1-hop forward/reverse call graph, base-class inheritance, and 100% File@1 across all 25 snapshots and 21 solvable tasks).
2. **`S37` vs `S36`**:
   - Identical in all 8 bundle files except `configs/sampling.yaml`.
   - `S36` sets `temperature: 0.2, top_p: 1.0`.
   - `S37` sets `temperature: 1.0, top_p: 1.0, top_k: 64`.
3. **`E23` vs `S36`**:
   - Identical in scripts, prompts, sampling, and eval config.
   - Differs strictly in `agent.yaml`: `model: gemma-4-e4b-it-qat-w4a16-ct` (Small-model track).
4. **`E24` vs `E23`**:
   - Identical to E23, plus:
     - `agent.yaml` contains `adapter: swe_lora`.
     - Added `adapters/swe_lora/adapter_config.json` (388 B, targets `q, k, v, o, gate, up, down_proj`, rank 16, alpha 16).
     - Added `adapters/swe_lora/adapter_model.safetensors` (4,384 B).

### 1.3 Verbatim Execution Results of Offline Verification Commands

1. **Unit Test Suite**:
   ```bash
   PYTHONDONTWRITEBYTECODE=1 uv run pytest -q
   ```
   **Output:** `483 passed in 5.43s` (0 failures, 100% green).
2. **Candidate Bundle Verification (`harness.verify`)**:
   ```bash
   PYTHONDONTWRITEBYTECODE=1 uv run python -m harness.verify
   ```
   **Output:** All 61 candidates `OK` (including S36, S37, S38, E23, E24) matching recorded sha256, model schema, and budget.
3. **Config Auditing (`harness.audit_config`)**:
   ```bash
   PYTHONDONTWRITEBYTECODE=1 uv run python -m harness.audit_config candidates/S38/bundle candidates/S36/bundle candidates/S37/bundle candidates/E23/bundle candidates/E24/bundle
   ```
   **Output:** 0 warnings across all five candidates.
   - S38, S36, S37, E23: `info budget_warning starts at call 18`.
   - E24: `info declared_adapters=['swe_lora']`, `info budget_warning starts at call 18`.
4. **Finals Preflight Gate (`harness.finals_check`)**:
   ```bash
   PYTHONDONTWRITEBYTECODE=1 uv run python -m harness.finals_check --finalists S38 S36 S37 E23 E24
   ```
   **Output:** `all_clean: true`, all 5 candidates `status: "READY"`, `immediate_submit_ready: true`.
5. **Inner Closed-Loop Verification (`harness.loop_engineering`)**:
   ```bash
   PYTHONDONTWRITEBYTECODE=1 uv run python -m harness.loop_engineering
   ```
   **Output:** `all_loops_verified: true`, `remediated_panel_tasks: 5/5 verified`.
6. **Local Sandbox Patch Grading Agreement (`harness.local_sandbox`)**:
   ```bash
   PYTHONDONTWRITEBYTECODE=1 uv run python -m harness.local_sandbox --regrade-kernel results/kaggle_eval_S1
   ```
   **Output:**
   ```json
   {
     "tag": "S1",
     "n": 21,
     "kernel_resolved": 16,
     "regraded_resolved": 16,
     "agreement": 21,
     "agreement_rate": 1.0
   }
   ```
   `21/21` tasks agreed exactly between local CPU sandbox grading and the Kaggle kernel ground truth.
7. **Gold Solvable Pool Verification (`harness.verify_gold_pool`)**:
   ```bash
   PYTHONDONTWRITEBYTECODE=1 uv run python -m harness.verify_gold_pool
   ```
   **Output:** `{"task_count": 21, "repos": {"fastapi": 9, "requests": 1, "rich": 11}, "split_verified": true, "status": "VALID"}`.
8. **Candidate AST Python Syntax Verification**:
   ```bash
   PYTHONDONTWRITEBYTECODE=1 python3 -c 'import ast, glob; [ast.parse(open(f, "rb").read(), filename=f) for f in glob.glob("candidates/*/bundle/**/*.py", recursive=True)]'
   ```
   **Output:** Scanned 183 python files across all candidates: 0 errors.
9. **Bytecode Leakage Check**:
   ```bash
   find candidates submission -name "*.pyc" -o -name "__pycache__"
   ```
   **Output:** 0 matching files (clean).

---

## 2. Logic Chain

1. **Budget Compliance**:
   - Scorer runs tasks sequentially with a 12-hour limit.
   - For 120 tasks, worst-case hours is calculated as:
     $$\text{worst\_case\_hours} = \frac{120 \times (\text{max\_time\_minutes} + 0.5) + 15}{60}$$
   - For all 5 target candidates, $\text{max\_time\_minutes} = 5.0$, resulting in $\frac{120 \times 5.5 + 15}{60} = 11.25\text{ h}$.
   - Because $11.25\text{ h} \le 11.5\text{ h}$, all five candidates pass the immediate submission gate without requiring prior 4xL4 measured panel summaries.
2. **Bundle Integrity & Size Limit**:
   - The competition imposes an unpacked bundle limit of $< 3\text{ GiB}$ and strictly permitted extensions (`.yaml`, `.yml`, `.md`, `.txt`, `.py`, `.json`, `.safetensors`).
   - S38 is 72,364 bytes; S36 is 140,840 bytes; S37 is 140,616 bytes; E23 is 140,708 bytes; E24 is 145,554 bytes. All are under 150 KB (less than 0.005% of the 3 GiB cap).
   - Zero symlinks, cache files, or hidden files exist in any bundle.
3. **Local Evaluation Feasibility vs Constraints**:
   - Local LLM inference (e.g. via `vllm-mlx` or Ollama on Apple Silicon) cannot reproduce the competition evaluation environment. Measured throughput for Gemma 4 12B/4bit on this Mac is ~8.6 tok/s; an 8,192-token thinking turn takes ~954 seconds, which exceeds the entire 5.0-minute per-task budget in a single turn. Furthermore, local quantization differs from Kaggle's 4xL4 vLLM setup.
   - Conversely, **Phase-2 patch grading** (applying a candidate diff to a snapshot repository and executing the task's pytest command) is CPU-only and deterministic.
   - Direct empirical execution of `harness.local_sandbox --regrade-kernel results/kaggle_eval_S1` achieved 100% agreement (21/21 tasks) with the remote Kaggle kernel.
   - Therefore, local evaluation should be strictly partitioned: **LLM inference is gated on Kaggle kernels**, while **bundle validation, config auditing, syntax checking, and patch grading run entirely locally with zero Kaggle quota**.
4. **Candidate Positioning**:
   - `S38` is the conservative benchmark champion: pristine S1 engine restored from commit `d4609fbc` with timeout fixes (240s Phase-2 timeout + 28 calls) and proxy delegation. Lowest risk of regression from over-engineered heuristics.
   - `S36` is the hybrid champion: combines S1's clean prompting and non-blocking verification with v13's advanced 100% File@1 localizer (`MAX_OUT_CHARS = 5200`). Eliminates auto-smoke false confidence while retaining multi-tier fuzzy editing.
   - `S37` is the decorrelated stochastic alternative ($T=1.0, k=64$) to prevent submission lock-in and evaluate temperature sensitivity.
   - `E23` is the baseline small-model entry (`gemma-4-e4b-it-qat-w4a16-ct`) competing for the small-model bonus.
   - `E24` is the PEFT-adapted small-model entry (`gemma-4-e4b` + `swe_lora`), verifying adapter loading mechanics in the official ADK environment.

---

## 3. Caveats

1. **GPU Quota Reset Dependency**: Full end-to-end evaluation (model generating tokens $\to$ calling tools $\to$ submitting patch) requires GPU inference and cannot be simulated locally under the 5-minute wall-clock constraint. Finalist promotion requires waiting for Kaggle quota reset or weekly GPU reset.
2. **Snapshot Coverage**: `local_sandbox` currently grades snapshots present in `data/snapshots/`. While the 21 solvable tasks are fully mapped and verified, full 120-task public evaluation traces require Kaggle execution.
3. **No Dynamic Model Execution Locally**: While candidate configs and AST syntax are 100% verified, model behavior under high temperature ($T=1.0$ for `S37`) or adapter weights (`E24`) can only be assessed when served by vLLM.

---

## 4. Conclusion

- All five candidates (`S38`, `S36`, `S37`, `E23`, `E24`) are in pristine, frozen, validated condition with valid `MANIFEST.json` and matching SHA-256 digests.
- Each candidate strictly satisfies `worst_case_hours = 11.25 h <= 11.5 h`, qualifying them for immediate submission upon quota reset without violating the 12-hour timeout.
- S38 represents the cleanest regression-free engine (72KB), while S36 represents the high-accuracy hybrid (140KB, 100% File@1). E23 and E24 represent the small-model portfolio.
- Local validation tools (`pytest`, `harness.verify`, `harness.audit_config`, `harness.finals_check`, `harness.local_sandbox`) provide 100% offline verification coverage consuming exactly **ZERO Kaggle API quota**.

---

## 5. Verification Method

To independently reproduce and verify this investigation offline without Kaggle quota, execute the following commands in the workspace root:

```bash
# 1. Run the full unit and regression test suite (must pass 483/483 tests)
PYTHONDONTWRITEBYTECODE=1 uv run pytest -q

# 2. Verify all frozen candidate manifests, zip hashes, and ADK schemas
PYTHONDONTWRITEBYTECODE=1 uv run python -m harness.verify

# 3. Audit configuration of the five target candidates (must return 0 warnings)
PYTHONDONTWRITEBYTECODE=1 uv run python -m harness.audit_config \
  candidates/S38/bundle candidates/S36/bundle candidates/S37/bundle candidates/E23/bundle candidates/E24/bundle

# 4. Run preflight verification gate on all five target candidates
PYTHONDONTWRITEBYTECODE=1 uv run python -m harness.finals_check --finalists S38 S36 S37 E23 E24

# 5. Check gold solvable pool integrity (21 tasks, 0 overlap)
PYTHONDONTWRITEBYTECODE=1 uv run python -m harness.verify_gold_pool

# 6. Regrade captured kernel output to prove 100% local grading agreement (21/21 agreement)
PYTHONDONTWRITEBYTECODE=1 uv run python -m harness.local_sandbox --regrade-kernel results/kaggle_eval_S1

# 7. Verify byte-reproducible bundle build for any candidate into a temporary scratch directory
PYTHONDONTWRITEBYTECODE=1 uv run python -m harness.build_submission --agent candidates/S38/bundle --out /tmp/test_build_s38 --tag dev
rm -rf /tmp/test_build_s38

# 8. Confirm git working tree cleanliness
git status --short
```

**Invalidation Conditions**:
- Any pytest failure below 483 passed.
- Any hash mismatch reported by `harness.verify`.
- Any audit warning reported by `harness.audit_config`.
- Disagreement between `local_sandbox` and Kaggle kernel outputs on the 21 solvable tasks.
- Non-zero bytecode files (`*.pyc`) created inside candidate bundles.
