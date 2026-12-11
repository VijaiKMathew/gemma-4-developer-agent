# Gemma 4 Developer Agent — Competition Writeup

## Overview
This repository implements a declarative software engineering (SWE) agent harness for the **Gemma 4 Developer Agent** competition across both the 31B and Small-Model tracks.

## System Architecture
- **Declarative Agent Harness (`submission/`, `candidates/`):**
  Defines structured tool-use, patch-generation, and verification loops tailored for Gemma 4 instruction-following and code-editing capabilities.
- **Prompt & Context Engineering (`prompts/`, `configs/`):**
  Separates task-specific system prompts, repository context windows, and tool schemas for deterministic execution.
- **Verification & Safety Gates (`check_champion.py`, `check_secrets.py`, `check_submission.py`, `tests/`):**
  Validates submission integrity, secret hygiene, and regression tests before promotion.

## What Worked vs. What Didn't Work
### What Worked
- **Declarative Tool-Use & Bounded Edit Loops:** Constraining edits to targeted file slices with immediate test/lint feedback reduced hallucinated diffs.
- **Small-Model Specialization (`submission-e4b*`):** Tightening prompt structure and tool output formatting improved pass rates on smaller Gemma 4 variants.

### What Didn't Work
- **Unbounded Multi-Turn Exploration:** Long context accumulation without structured state summaries degraded patch accuracy.

## Hardware & Reproducibility
- **Environment:** Python 3.12+, `uv` package manager
- **Verification:** Run `bash run.sh` to validate syntax and secret checks.
