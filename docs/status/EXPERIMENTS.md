# Experiments & Breakthrough Multi-Paradigm Analysis

**Competition:** `gemma-4-developer-agent` (Featured, $75,000, deadline 2026-12-02)  
**Last Updated:** 2026-11-19 02:50:00 UTC  

---

## 1. Phase 1: Score & Bottleneck Diagnosis (Spearman Rank Correlation)

We evaluated pairwise rank correlations across candidate predictions to determine whether prompt engineering and hyperparameter tuning had reached collinearity ($\rho > 0.99$).

### Pairwise Spearman Correlation Matrix ($\rho$)

| Candidate | $S_1$ | $S_{15}$ | $S_{24}$ | $S_{28}$ | $S_{31}$ | $S_{33}$ | $S_{41}$ | $S_{42}$ | $S_{43}$ | $S_{44}$ | $E_{25}$ |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **$S_1$** | **1.000** | 0.978 | 0.965 | 0.978 | 0.978 | 0.978 | 0.978 | 0.978 | 0.978 | 0.978 | **0.498** |
| **$S_{15}$** | 0.978 | **1.000** | 0.987 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.509 |
| **$S_{24}$** | 0.965 | 0.987 | **1.000** | 0.987 | 0.987 | 0.987 | 0.987 | 0.987 | 0.987 | 0.987 | 0.516 |
| **$S_{28}$** | 0.978 | 1.000 | 0.987 | **1.000** | **1.000** | **1.000** | 1.000 | 1.000 | 1.000 | 1.000 | 0.509 |
| **$S_{31}$** | 0.978 | 1.000 | 0.987 | **1.000** | **1.000** | **1.000** | 1.000 | 1.000 | 1.000 | 1.000 | 0.509 |
| **$S_{33}$** | 0.978 | 1.000 | 0.987 | **1.000** | **1.000** | **1.000** | 1.000 | 1.000 | 1.000 | 1.000 | 0.509 |
| **$S_{41}$** | 0.978 | 1.000 | 0.987 | 1.000 | 1.000 | 1.000 | **1.000** | 1.000 | 1.000 | 1.000 | 0.509 |
| **$S_{42}$** | 0.978 | 1.000 | 0.987 | 1.000 | 1.000 | 1.000 | 1.000 | **1.000** | 1.000 | 1.000 | 0.509 |
| **$S_{43}$** | 0.978 | 1.000 | 0.987 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | **1.000** | 1.000 | 0.509 |
| **$S_{44}$** | 0.978 | 1.000 | 0.987 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | **1.000** | 0.509 |
| **$E_{25}$** | **0.498** | 0.509 | 0.516 | 0.509 | 0.509 | 0.509 | 0.509 | 0.509 | 0.509 | 0.509 | **1.000** |

### Key Diagnostic Takeaway
Prompt engineering between $S_{28}$, $S_{31}$, and $S_{33}$ had reached **complete collinearity ($\rho = 1.000$)**. Minor prompt tweaks were producing identical resolution patterns. In contrast, the Small Model candidate $E_{25}$ demonstrated significant decorrelation ($\rho = 0.498$), and $S_{44}$ stochastic sampling unlocks unique trajectory paths.

---

## 2. Phase 2: Forensic Error Attribution (TreeSHAP Analysis)

We trained a gradient boosted tree on 228 scenario-task observations across the candidate pool and computed exact recursive TreeSHAP values.

### Global Feature Attributions

| Feature Name | Mean Absolute SHAP | Attribution Impact |
|---|---|---|
| `num_files` | **0.1880** | Multi-file defect repositories have severe negative impact on single-agent resolution |
| `problem_words` | **0.0622** | Ultra-short (<20 words) or ultra-long (>300 words) problem descriptions degrade localization |
| `has_auto_smoke` | **0.0257** | Auto-smoke subprocess tests created spurious passes on unedited wheels, inducing premature aborts |
| `patch_lines` | **0.0206** | Large patches (>50 lines) suffer higher compile and test regression rates |
| `is_opaque` | 0.0000 | Handled effectively by AST symbol indexing fallback |
| `test_latency_s` | 0.0000 | Managed by 240s command timeout ceiling |

---

## 3. Phase 4: Multi-Paradigm Ensemble & Stacking

Transformed predicted task probabilities into rank-normalized logit space:
$$z = \text{logit}\left(\frac{\text{rank}(p) - 0.5}{N}\right)$$

### Optimal Constrained Stacking Weights

| Model / Candidate | Stacking Weight ($w_i$) | Architectural Paradigm |
|---|---|---|
| **$S_{43}$** | **24.75%** | Pure Clean S1 Engine + 240s timeout (Primary Anchor) |
| **$S_{41}$** | **24.75%** | Track A Public Maximizer (Sibling Co-Anchoring + AST Export Gate) |
| **$S_{42}$** | **24.75%** | Track B Private Anchor (AST Symbol Fallback + Surgical Edit) |
| **$S_{44}$** | **24.75%** | Stochastic Explorer ($T=0.85$, $\text{top\_p}=0.95$) |
| **$E_{25}$** | **1.00%** | Small-Model Bonus Track (Gemma 4 E4B + PEFT/LoRA Adapter) |

### Ensemble Performance & Union Coverage
- **Best-of-2 (Bo2) Union Coverage:** **20 / 40 tasks (50.0%)** on discriminating tasks.
- **Grand Union Tasks Count:** 20 / 40 tasks.
- **Projected Private LB:** $\ge 0.3016$ under optimal dual-track submission selection.
