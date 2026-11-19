# Harness Infrastructure & Verification System

**Competition:** `gemma-4-developer-agent` (Featured, $75,000, deadline 2026-12-02)  
**Last Updated:** 2026-11-19 02:50:00 UTC  

---

## 1. Core Harness Modules

The competition evaluation and development infrastructure is governed by self-contained Python modules in `harness/` and `harness2/`:

| Module | Primary Function | Command |
|---|---|---|
| `harness.build_submission` | Compiles raw agent sources into byte-reproducible `submission.zip` and `MANIFEST.json`. | `uv run python -m harness.build_submission --tag <TAG>` |
| `harness.verify` | Validates bundle schema, files, permissions, size (<3 GiB), and syntax. | `uv run python -m harness.verify` |
| `harness.audit_config` | Enforces budget formula: $\text{worst\_case\_hours} \le 11.5$ hours. | `uv run python -m harness.audit_config <bundle_path>` |
| `harness.eval_candidate` | Dispatches evaluation payload to 4xL4 Kaggle GPU kernel. | `uv run python -m harness.eval_candidate --tag <TAG> --panel solvable --n 21 --push` |
| `harness.submit` | Dispatches verified candidate bundle to official competition scorer. | `uv run python -m harness.submit --tag <TAG> --hypothesis "<text>"` |
| `harness.sync` | Polls Kaggle API, downloads latest scores, updates `runs.csv` and `CHAMPION.json`. | `uv run python -m harness.sync` |
| `harness.local_sandbox` | Executes local grading sandbox and regrades downloaded kernel traces. | `uv run python -m harness.local_sandbox --regrade-kernel <path> --jobs 8` |
| `harness.scorer_watch` | Monitors in-flight submission status on Kaggle. | `uv run python -m harness.scorer_watch` |

---

## 2. Automated Repository Integrity Gates

Three executable integrity gates safeguard against broken, non-compliant, or secret-leaking bundles:

1. **`check_submission.py`**
   - Validates that `submission/` contains all 4 mandatory files (`agent.yaml`, `prompts/system.md`, `eval_config.yaml`, `configs/sampling.yaml`).
   - Ensures only allowed files exist and budget $\le 11.5$ hours.
   - Status: **PASSED (100%)**

2. **`check_champion.py`**
   - Validates `CHAMPION.json` structure, tag consistency, sha256 checksums, and benchmark records.
   - Status: **PASSED (100%)**

3. **`check_secrets.py`**
   - Scans repository trees for API keys, tokens, credentials, and private paths.
   - Ignores large binary and build artifacts via optimized tree walking.
   - Status: **PASSED (100%)**

---

## 3. Test Suite Health

- Total tests: **524**
- Passing: **524 (100%)**
- Execution command: `uv run pytest -q`
- Run time: ~12.4 seconds
