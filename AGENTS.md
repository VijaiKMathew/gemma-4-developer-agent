# Agent Operating Architecture: Gemma 4 Developer Agent

**Domain:** `gemma-4-developer-agent (SWE-bench autonomous agent)`  
**Primary Metric:** Resolution rate across ~120 hidden SWE-bench tasks within 12.0h wall-clock  
**Performance Target:** Top-10 resolution rate >= 0.24 (14/58 public tasks)  

---

## ⚡ Tier 1: In-File Execution Steps (Ordered Sequence)

1. **Environment Setup & Synchronization**:
   ```bash
   uv run python -m harness.fetch_data --all
   ```
   *Completion Criterion*: Environment resolves with zero dependency conflicts.

2. **Validation & Local Benchmarking**:
   ```bash
   uv run python -m harness.verify
   ```
   *Completion Criterion*: Benchmark executes with clean pass signals and reproducible metrics logged.

3. **Pre-Commit Quality Gate**:
   - Verify zero secrets in staged diffs.
   - Verify zero untracked data files > 25MB before commit.
   - Run local linting / formatting checks:
     ```bash
     bash .git/hooks/pre-commit
     # or: uv run python tools/check_precommit.py
     ```
   *Completion Criterion*: Pre-commit hook exits with code 0.

4. **Submission Bundle Verification (When Applicable)**:
   ```bash
   uv run python -m harness.eval_candidate --tag S33 --panel solvable --n 21
   ```
   *Completion Criterion*: Bundle verified against competition schema with zero warnings.

---

## 🛡️ Tier 2: In-File Reference & Hard Invariants

* **Safety Guardrails**: Dangerous git operations (`git push`, `git reset --hard`, `git clean -f`, `git branch -D`, `git checkout .`) are intercepted by `.claude/hooks/block-dangerous-git.sh`. Use standard branch workflows and pull requests.
* **Token budget strictly capped**:  MAX_OUT_CHARS = 3800 preserving FILES: and RELATED TESTS: footers
* **Task wall-clock ceiling**:  5.0 min / 28 calls / 80 turns / 240s per task (worst_case_hours <= 11.25h)
* **Zero AST truncation**:  100% File@1 and SymFile@1 localization recall
* **Never edit tests, pytest.ini, conftest.py, or setup.cfg in agent patches**: Never edit tests, pytest.ini, conftest.py, or setup.cfg in agent patches

---

## 📌 Tier 3: Disclosed Context Pointers

* **Architecture Decision Records**: Consult [`docs/adr/`](docs/adr/) for accepted architectural decisions and rationale.
* **Competition Configurations**: Consult [`configs/`](configs/) for authoritative schema definitions, hyperparameters, and budget ceilings.
* **Credentials & Secrets**: Consult [`CREDENTIALS_AUDIT.md`](CREDENTIALS_AUDIT.md) for environment variable contracts. Never hardcode keys.
* **Git Guardrails**: Intercept rules located in [`.claude/hooks/block-dangerous-git.sh`](.claude/hooks/block-dangerous-git.sh).
