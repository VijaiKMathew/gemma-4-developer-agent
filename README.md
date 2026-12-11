# Gemma 4 Developer Agent

[![CI](https://github.com/VijaiKMathew/gemma-4-developer-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/VijaiKMathew/gemma-4-developer-agent/actions/workflows/ci.yml)
[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Package Manager: uv](https://img.shields.io/badge/managed%20by-uv-261230.svg?style=flat&logo=python)](https://github.com/astral-sh/uv)
[![Resolve Rate](https://img.shields.io/badge/Resolve%20Rate-85.71%25-success.svg)](#key-metrics--highlights)
[![Kaggle](https://img.shields.io/badge/Kaggle-Gemma%204%20Agent-20BEFF?logo=kaggle&logoColor=white)](https://www.kaggle.com/competitions/gemma-4-developer-agent)
[![Architecture](https://img.shields.io/badge/Architecture-Interactive%20Diagram-7c3aed)](https://vijaikmathew.github.io/gemma-4-developer-agent/docs/architecture.archify.html)
[![GitHub Stars](https://img.shields.io/github/stars/VijaiKMathew/gemma-4-developer-agent?style=social)](https://github.com/VijaiKMathew/gemma-4-developer-agent)

Declarative SWE agent harness for the **Gemma 4 Developer Agent** competition (31B & Small-Model Track).

- **Solution Writeup:** [`WRITEUP.md`](WRITEUP.md)
- **Interactive Architecture Diagram:** [View Live Diagram](https://vijaikmathew.github.io/gemma-4-developer-agent/docs/architecture.archify.html)
- **Interactive Showcase:** [View Live Showcase](https://vijaikmathew.github.io/gemma-4-developer-agent/)

## Key Metrics & Highlights

| Metric | Value | Scope |
|---|---:|---|
| **Solvable Panel Resolve Rate** | **85.71% (18/21)** | Champion `S49` (`1.0` regrade agreement) |
| **File@1 Localization** | **100.0% (25/25)** | Snapshots & solvable trace benchmarks |
| **Footer Truncation Rate** | **0.0% (0/25)** | Clean structured patch emission |
| **Public LB Champion** | **0.18** | `S49` (up from `0.15` baseline `S1`) |

## Repository Structure

- `submission/` — Primary declarative agent harness and configuration
- `candidates/` — Evaluated candidate agent configurations
- `configs/` — Competition and evaluation configurations
- `prompts/` — Structured system and task prompts
- `kernels/` — Kaggle kernel definitions
- `docs/` — Architecture diagrams, plans, and archived notes
- `reports/` — Benchmark results, champion ledger, and HTML dashboards
- `tests/` — Verification and regression tests

## Quickstart

```bash
# Verify environment, scripts, and secrets check
bash run.sh

# Run tests
uv run pytest
```

---

If you find this repository helpful, please consider giving it a ⭐ on GitHub!
