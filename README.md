# 🤖 Gemma 4 Developer Agent: Declarative SWE Harness

[![CI](https://github.com/VijaiKMathew/gemma-4-developer-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/VijaiKMathew/gemma-4-developer-agent/actions/workflows/ci.yml)
[![GitHub Pages](https://img.shields.io/badge/GitHub%20Pages-Live%20Showcase-38bdf8.svg?style=flat&logo=github)](https://vijaikmathew.github.io/gemma-4-developer-agent/)
[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Package Manager: uv](https://img.shields.io/badge/managed%20by-uv-261230.svg?style=flat&logo=python)](https://github.com/astral-sh/uv)
[![Kaggle](https://img.shields.io/badge/Kaggle-Gemma%204%20Agent-20BEFF?logo=kaggle&logoColor=white)](https://www.kaggle.com/competitions/gemma-4-developer-agent)
[![Resolve Rate](https://img.shields.io/badge/Resolve%20Rate-85.71%25-success.svg)](#score-journey--validation)
[![GitHub Stars](https://img.shields.io/github/stars/VijaiKMathew/gemma-4-developer-agent?style=social)](https://github.com/VijaiKMathew/gemma-4-developer-agent)

> Complete, reproducible declarative SWE agent harness for the **[Kaggle Gemma 4 Developer Agent](https://www.kaggle.com/competitions/gemma-4-developer-agent)** competition (31B & Small-Model Track).
>
> 🌐 **[View Live GitHub Pages Showcase](https://vijaikmathew.github.io/gemma-4-developer-agent/)** | 📖 **[Read the Full Champion Writeup (WRITEUP.md)](WRITEUP.md)** | 🗺️ **[Interactive Architecture Diagram](https://vijaikmathew.github.io/gemma-4-developer-agent/docs/architecture.archify.html)**

---

## 🌟 Executive Overview

- **Domain:** Autonomous software engineering (SWE) agent harness for repository localization, patch synthesis, and test verification.
- **Architecture:** Declarative tool-use & bounded edit-loop harness supporting both 31B and small-model tracks.
- **Validation Strategy:** Solvable panel (`n=21`) + File@1 localization (`n=25`) + automated secret & submission integrity gates.

## 📌 Executive Summary

### Core Breakthroughs
1. **Declarative Tool-Use & Bounded Edit Loops:** Constraining edits to targeted file slices with immediate test/lint feedback reduced hallucinated diffs.
2. **100% File@1 Localization:** Achieved `25/25` (`100.0%`) File@1 localization and `0.0%` footer truncation across snapshot benchmarks.
3. **Small-Model Specialization (`submission-e4b*`):** Tightened prompt structure and tool output formatting for smaller Gemma 4 variants.

---

## 📈 Score Journey & Validation

| Candidate | Benchmark / Track | Score | Notes |
|---|---|---:|---|
| `S1` | Public LB Baseline | `0.15` | Initial harness baseline |
| `S49` | Solvable Panel (`n=21`) | `85.71% (18/21)` | `1.0` regrade agreement |
| **`S49`** | **Public LB Champion** | **`0.18`** | **100.0% File@1 Localization** |

---

## 📊 Empirical Evaluation Visuals

![Hero Banner](images/hero_banner.jpg)

![Score Progression](images/score_progression.svg)

---

## 🏗️ System Architecture

Interactive diagram: **[Open Architecture Explorer](https://vijaikmathew.github.io/gemma-4-developer-agent/docs/architecture.archify.html)**

- `submission/` — Primary declarative agent harness and configuration
- `candidates/` — Evaluated candidate agent configurations
- `configs/` — Competition and evaluation configurations
- `prompts/` — Structured system and task prompts
- `kernels/` — Kaggle kernel definitions
- `docs/` — Architecture diagrams, plans, and archived notes
- `reports/` — Benchmark results, champion ledger, and HTML dashboards
- `tests/` — Verification and regression tests

---

## 🛠️ Tech Stack & Engineering

- **Languages:** Python 3.12+
- **Frameworks:** Google GenAI SDK, Pydantic, Pytest
- **Package Management:** `uv`

### 📊 Key Highlights
- **Zero Secret Leakage:** Verified via `check_secrets.py` across 1,507 repository files.
- **Reproducibility:** Deterministic evaluation and submission gates (`check_champion.py`, `check_submission.py`).

---

## 🚀 Quickstart & Replication

```bash
# Verify environment, scripts, and secrets check
bash run.sh

# Run tests
uv run pytest
```

---

## 📖 Citation & Community Support

If you find this repository helpful, please consider giving it a ⭐ on GitHub!

```bibtex
@misc{mathew2026gemma4agent,
  author       = {Vijai K. Mathew},
  title        = {Gemma 4 Developer Agent: Declarative SWE Agent Harness},
  year         = {2026},
  howpublished = {\url{https://github.com/VijaiKMathew/gemma-4-developer-agent}}
}
```
