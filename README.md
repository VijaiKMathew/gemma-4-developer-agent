# Gemma 4 Developer Agent

Declarative SWE agent harness for the **Gemma 4 Developer Agent** competition (31B & Small-Model Track).

- **Solution Writeup:** [`WRITEUP.md`](WRITEUP.md)
- **Interactive Architecture Diagram:** [View Live Diagram](https://vijaikmathew.github.io/gemma-4-developer-agent/docs/architecture.archify.html)
- **Interactive Showcase:** [View Live Showcase](https://vijaikmathew.github.io/gemma-4-developer-agent/)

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
