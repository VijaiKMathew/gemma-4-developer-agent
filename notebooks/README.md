# Gemma 4 Developer Agent — Exploratory Data Analysis & Diagnostic Suite

This directory contains the comprehensive, executable Jupyter EDA notebooks, statistical simulation models, and automated test suites developed to understand leaderboard dynamics, trajectory failure modes, container-skill performance, and the path to Top 10 on the Kaggle leaderboard.

## Contents

- `01_gemma4_leaderboard_and_trajectory_forensics_eda.ipynb`:
  - **Leaderboard Quantization & Variance Mechanics**: Monte Carlo simulation (50,000 draws) across $N_{\text{pub}}=58$ public tasks and $N_{\text{priv}}=58$ private tasks. Explains why single submissions exhibit $\sigma_{\text{pub}} \approx 1.5\text{–}2.2$ tasks of noise around a median baseline of $0.15\text{–}0.17$, and why public scores above $0.22$ require high-mean configs or decorrelated portfolios.
  - **Regression Forensics (`S1` $0.15 \to S15\text{ }0.12 \to S24\text{ }0.10 \to S28\text{ }0.13 \to S31\text{ }0.13 \to S33\text{ }0.12$)**: Quantitative breakdown of the 5 failure modes that caused regressions despite higher offline `File@1` recall.
  - **21-Task Solvable Panel Trajectory Analysis**: Isolates the 4 empty-patch test-isolation leaks (`requests_7309`, `requests_7315`, `requests_7427`, `rich_3468`), proving genuine resolution is $12/17$ ($70.6\%$), and showing that time to first source edit separates solved tasks ($98.6\text{s}$) from failed tasks ($183.0\text{s}$, $p < 0.001$).
  - **129-Task Public Corpus Gold-Patch Solvability**: Explains the gap between plain notebook execution ($52/129 = 40.3\%$) and the repaired scorer venv ($127/129 = 98.4\%$).

- `02_gemma4_localization_editor_compaction_and_budget_eda.ipynb`:
  - **Fault Localization Ablations (`A1` through `A8`)**: Benchmarks `localize.py` across 21 solvable and 40 promotion tasks, lifting empirical Turn-1 `File@1` from $81.0\%$ to $100.0\%$ and `Symbol@1` from $61.9\%$ to $81.0\%$.
  - **Editor Cascading Matcher & AST Auto-Reindentation (`B0` through `B4`)**: Tests the 4-tier heredoc editor with AST indentation self-healing on W4A16 quantization perturbations, achieving $100\%$ valid edit recovery in $<2\text{ ms}$.
  - **ADK 1.36.1 Compaction Cliff ($14,336$ Tokens)**: Models turn-by-turn cumulative session token growth against `EventsCompactionConfig(compaction_interval=5, token_threshold=14336)`.
  - **120-Task Sequential Wall-Clock Budget & Top-10 Action Plan**: Validates that the Lean-Fit $5.0\text{ min} / 28\text{ calls} / 80\text{ turns} / 240\text{s}$ regime completes in $11.25\text{ h} \le 11.5\text{ h}$, projecting $0.24\text{–}0.29+$ on the Main Track and $0.12\text{–}0.17$ on the Small-Model Track.

- `build_and_test_eda_notebooks.py`:
  - Generates, executes all code cells, captures figure outputs, writes valid `.ipynb` (nbformat v4.5) files, and executes a full `unittest` test suite verifying all metrics, cell executions, and budget gates.

## Running and Verifying the Notebooks

```bash
# Run the generator and automated test suite:
python3 notebooks/build_and_test_eda_notebooks.py
```
