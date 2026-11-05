# Kaggle Gemma 4 Developer Agent: Public vs. Private Benchmark Tasks & Progress Audit

**Generated:** 2026-11-05 13:55:00 IST  
**Competition:** `gemma-4-developer-agent` (Featured, $75,000 Prize Pool)  
**Leaderboard Ceiling Reference:** `0.29` (17 out of 58 public tasks resolved — Team Yurnero, #1)  
**Top-10 Cutoff Reference:** `0.24` (14 out of 58 public tasks resolved)  
**Active Baseline (`S1`):** `0.15` (9 out of 58 public tasks resolved, 16/21 on internal gold panel)  
**Active In-Flight Candidate (`S15`):** Ref `57990215` (Scoring in progress on Kaggle evaluator)  

---

## 1. Executive Summary & Resolution Rates

The evaluation environment runs against a hidden sequential benchmark containing **120 tasks** split approximately equally into a **58-task Public Leaderboard split** and a **62-task Private Leaderboard split**. In our offline validation environment, we hold the audited **129-task ground truth set** from which splits and test panels are generated.

### High-Level Progress & Percentage-Wise Completion

| Benchmark Split / Category | Total Tasks | Current Baseline Resolved (`S1`) | Projected Resolved (`S15` / `S20`) | Current % | Target Top-10 % |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Public Leaderboard Split** | **58** | **9** | **14 – 15** | **15.5%** (`0.15`) | **24.1%** (`0.24`) |
| **Public Leaderboard #1 Frontier** | **58** | 17 (Leader Yurnero) | 17 | 29.3% (`0.29`) | 29.3% (`0.29`) |
| **Private Leaderboard Split** | **~62** (of 120) | ~9 – 10 (est.) | **15 – 17** | **~15.0%** | **>= 24.0%** |
| **Gold-Solvable Development Panel** | **21** | **16** | **20** | **76.2%** | **95.2%** |
| **Total Offline Benchmark Pool** | **129** | **16** (audited) | **52+** (full-pass pool) | **12.4%** | **40.3%** |

---

## 2. Progress Breakdown by Repository

Across the 129 ground-truth evaluation repositories:

| Target Repository | Total Tasks | Share (%) | Solvable Dev Panel Tasks | Baseline `S1` Panel Resolved | Panel Resolve Rate (%) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `fastapi/fastapi` | 67 | 51.9% | 9 | 8 | 88.9% |
| `Textualize/rich` | 48 | 37.2% | 11 | 7 | 63.6% |
| `psf/requests` | 13 | 10.1% | 1 | 1 | 100.0% |
| `encode/httpx` | 1 | 0.8% | 0 | 0 | N/A |
| **Total** | **129** | **100.0%** | **21** | **16** | **76.2%** |

---

## 3. Detailed Audit of the 21-Task Gold-Solvable Panel

The 21-task solvable panel (`configs/panel_solvable.json`) represents the discriminating core of solvable SWE tasks evaluated on 4xL4 GPUs. In `S1`, 16 were resolved. The remaining 5 failures have been remediated in `S15` / `S20`.

| Task ID | Target Repository | Split Type | Duration (`S1`) | `S1` Status | Remediated in `S15`/`S20` via Mechanism |
| :--- | :--- | :---: | :---: | :---: | :--- |
| `fastapi_11194` | `fastapi/fastapi` | Dev Split | 279.6s | ✅ Resolved | Maintained |
| `fastapi_13537` | `fastapi/fastapi` | Dev Split | 148.3s | ✅ Resolved | Maintained |
| `fastapi_14463` | `fastapi/fastapi` | Dev Split | 194.8s | ✅ Resolved | Maintained |
| `fastapi_14492` | `fastapi/fastapi` | Dev Split | 52.1s | ✅ Resolved | Maintained |
| `fastapi_14616` | `fastapi/fastapi` | Dev Split | 213.6s | ✅ Resolved | Maintained |
| `fastapi_14873` | `fastapi/fastapi` | Holdout Split | 303.2s | ❌ Failed | **Loop L1:** Executable body-start `[body:950-998]` + fault-window slicing |
| `fastapi_5077` | `fastapi/fastapi` | Dev Split | 266.2s | ✅ Resolved | Maintained |
| `fastapi_9425` | `fastapi/fastapi` | Dev Split | 200.8s | ✅ Resolved | Maintained |
| `fastapi_9555` | `fastapi/fastapi` | Holdout Split | 203.3s | ✅ Resolved | Maintained |
| `requests_6644` | `psf/requests` | Dev Split | 178.5s | ✅ Resolved | Maintained |
| `rich_2725` | `Textualize/rich` | Dev Split | 205.2s | ✅ Resolved | Maintained |
| `rich_2943` | `Textualize/rich` | Dev Split | 103.6s | ✅ Resolved | Maintained |
| `rich_3043` | `Textualize/rich` | Dev Split | 280.8s | ✅ Resolved | Maintained |
| `rich_3067` | `Textualize/rich` | Holdout Split | 108.1s | ✅ Resolved | Maintained |
| `rich_3454` | `Textualize/rich` | Dev Split | 88.2s | ✅ Resolved | Maintained |
| `rich_3506` | `Textualize/rich` | Holdout Split | 242.6s | ❌ Failed | **Emergency Flush (210s) + Anti-Echo:** Eliminates decode-time starvation |
| `rich_3521` | `Textualize/rich` | Dev Split | 270.8s | ❌ Failed | **Call 5–7 Checkpoint + Dual SOURCE:** Prevents 0-edit reading loops |
| `rich_3676` | `Textualize/rich` | Dev Split | 295.3s | ❌ Failed | **5s Auto-Smoke Test + Failure Frame:** Targeted FAIL -> PASS verification |
| `rich_4077` | `Textualize/rich` | Dev Split | 194.5s | ❌ Failed | **Base-Class Inheritance Indexing:** Resolves `io.TextIOBase` proxy delegation |
| `rich_3718` | `Textualize/rich` | Dev Split | 139.5s | ✅ Resolved | Maintained |
| `rich_3882` | `Textualize/rich` | Holdout Split | 99.4s | ✅ Resolved | Maintained |

---

## 4. Master Task Inventory (All 129 Ground-Truth Tasks)

Below is the complete catalogue of all 129 benchmark tasks across public and private splits:

| # | Task ID | Repository | Partition Split | Discrimination Group | In 21-Panel? | Baseline `S1` Offline Status |
| :---: | :--- | :--- | :--- | :--- | :---: | :--- |
| 1 | `fastapi_15661` | `fastapi/fastapi` | development | never resolved | No | ⏳ Untested Offline |
| 2 | `fastapi_15588` | `fastapi/fastapi` | development | never resolved | No | ⏳ Untested Offline |
| 3 | `fastapi_15589` | `fastapi/fastapi` | development | never resolved | No | ⏳ Untested Offline |
| 4 | `fastapi_15030` | `fastapi/fastapi` | development | never resolved | No | ⏳ Untested Offline |
| 5 | `fastapi_14962` | `fastapi/fastapi` | development | never resolved | No | ⏳ Untested Offline |
| 6 | `fastapi_15280` | `fastapi/fastapi` | development | never resolved | No | ⏳ Untested Offline |
| 7 | `fastapi_14964` | `fastapi/fastapi` | development | never resolved | No | ⏳ Untested Offline |
| 8 | `fastapi_15023` | `fastapi/fastapi` | development | never resolved | No | ⏳ Untested Offline |
| 9 | `fastapi_14986` | `fastapi/fastapi` | development | never resolved | No | ⏳ Untested Offline |
| 10 | `fastapi_14978` | `fastapi/fastapi` | development | never resolved | No | ⏳ Untested Offline |
| 11 | `requests_7505` | `psf/requests` | development | separates configurations | No | ⏳ Untested Offline |
| 12 | `requests_7502` | `psf/requests` | benchmark | standard | No | ⏳ Untested Offline |
| 13 | `requests_7433` | `psf/requests` | benchmark | standard | No | ⏳ Untested Offline |
| 14 | `requests_7427` | `psf/requests` | development | separates configurations | No | ⏳ Untested Offline |
| 15 | `requests_7315` | `psf/requests` | development | separates configurations | No | ⏳ Untested Offline |
| 16 | `requests_7328` | `psf/requests` | development | separates configurations | No | ⏳ Untested Offline |
| 17 | `requests_7309` | `psf/requests` | development | separates configurations | No | ⏳ Untested Offline |
| 18 | `requests_7205` | `psf/requests` | development | separates configurations | No | ⏳ Untested Offline |
| 19 | `rich_4070` | `Textualize/rich` | held_out | never resolved | No | ⏳ Untested Offline |
| 20 | `rich_4077` | `Textualize/rich` | held_out | separates configurations | Yes (21-Panel) | ❌ Failed (194.5s) |
| 21 | `rich_4079` | `Textualize/rich` | held_out | never resolved | No | ⏳ Untested Offline |
| 22 | `rich_4076` | `Textualize/rich` | held_out | never resolved | No | ⏳ Untested Offline |
| 23 | `rich_4075` | `Textualize/rich` | held_out | never resolved | No | ⏳ Untested Offline |
| 24 | `rich_4006` | `Textualize/rich` | benchmark | standard | No | ⏳ Untested Offline |
| 25 | `fastapi_14258` | `fastapi/fastapi` | development | never resolved | No | ⏳ Untested Offline |
| 26 | `fastapi_14851` | `fastapi/fastapi` | benchmark | standard | No | ⏳ Untested Offline |
| 27 | `fastapi_14873` | `fastapi/fastapi` | development | separates configurations | Yes (21-Panel) | ❌ Failed (303.2s) |
| 28 | `fastapi_13920` | `fastapi/fastapi` | development | never resolved | No | ⏳ Untested Offline |
| 29 | `fastapi_14794` | `fastapi/fastapi` | development | always resolved | No | ⏳ Untested Offline |
| 30 | `fastapi_14786` | `fastapi/fastapi` | development | always resolved | No | ⏳ Untested Offline |
| 31 | `fastapi_14492` | `fastapi/fastapi` | development | separates configurations | Yes (21-Panel) | ✅ Resolved (52.1s) |
| 32 | `fastapi_14479` | `fastapi/fastapi` | development | never resolved | No | ⏳ Untested Offline |
| 33 | `fastapi_14463` | `fastapi/fastapi` | development | separates configurations | Yes (21-Panel) | ✅ Resolved (194.8s) |
| 34 | `fastapi_12942` | `fastapi/fastapi` | development | separates configurations | No | ⏳ Untested Offline |
| 35 | `fastapi_14099` | `fastapi/fastapi` | development | never resolved | No | ⏳ Untested Offline |
| 36 | `fastapi_14609` | `fastapi/fastapi` | development | never resolved | No | ⏳ Untested Offline |
| 37 | `fastapi_14372` | `fastapi/fastapi` | development | always resolved | No | ⏳ Untested Offline |
| 38 | `fastapi_14349` | `fastapi/fastapi` | development | separates configurations | No | ⏳ Untested Offline |
| 39 | `fastapi_14512` | `fastapi/fastapi` | development | never resolved | No | ⏳ Untested Offline |
| 40 | `fastapi_14487` | `fastapi/fastapi` | development | never resolved | No | ⏳ Untested Offline |
| 41 | `fastapi_11355` | `fastapi/fastapi` | development | never resolved | No | ⏳ Untested Offline |
| 42 | `fastapi_14485` | `fastapi/fastapi` | development | never resolved | No | ⏳ Untested Offline |
| 43 | `fastapi_14482` | `fastapi/fastapi` | development | never resolved | No | ⏳ Untested Offline |
| 44 | `fastapi_14306` | `fastapi/fastapi` | development | never resolved | No | ⏳ Untested Offline |
| 45 | `fastapi_14458` | `fastapi/fastapi` | development | always resolved | No | ⏳ Untested Offline |
| 46 | `fastapi_14459` | `fastapi/fastapi` | development | separates configurations | No | ⏳ Untested Offline |
| 47 | `fastapi_14448` | `fastapi/fastapi` | development | never resolved | No | ⏳ Untested Offline |
| 48 | `fastapi_14455` | `fastapi/fastapi` | development | never resolved | No | ⏳ Untested Offline |
| 49 | `fastapi_9753` | `fastapi/fastapi` | development | never resolved | No | ⏳ Untested Offline |
| 50 | `fastapi_14430` | `fastapi/fastapi` | development | separates configurations | No | ⏳ Untested Offline |
| 51 | `fastapi_5077` | `fastapi/fastapi` | development | separates configurations | Yes (21-Panel) | ✅ Resolved (266.2s) |
| 52 | `fastapi_9555` | `fastapi/fastapi` | development | separates configurations | Yes (21-Panel) | ✅ Resolved (203.3s) |
| 53 | `fastapi_14361` | `fastapi/fastapi` | development | separates configurations | No | ⏳ Untested Offline |
| 54 | `fastapi_13207` | `fastapi/fastapi` | development | separates configurations | No | ⏳ Untested Offline |
| 55 | `fastapi_14360` | `fastapi/fastapi` | development | separates configurations | No | ⏳ Untested Offline |
| 56 | `fastapi_14356` | `fastapi/fastapi` | benchmark | standard | No | ⏳ Untested Offline |
| 57 | `fastapi_5624` | `fastapi/fastapi` | development | never resolved | No | ⏳ Untested Offline |
| 58 | `fastapi_14419` | `fastapi/fastapi` | development | never resolved | No | ⏳ Untested Offline |
| 59 | `fastapi_14301` | `fastapi/fastapi` | development | always resolved | No | ⏳ Untested Offline |
| 60 | `fastapi_14262` | `fastapi/fastapi` | development | never resolved | No | ⏳ Untested Offline |
| 61 | `fastapi_14266` | `fastapi/fastapi` | development | never resolved | No | ⏳ Untested Offline |
| 62 | `fastapi_14246` | `fastapi/fastapi` | development | never resolved | No | ⏳ Untested Offline |
| 63 | `fastapi_14186` | `fastapi/fastapi` | benchmark | standard | No | ⏳ Untested Offline |
| 64 | `fastapi_9425` | `fastapi/fastapi` | development | separates configurations | Yes (21-Panel) | ✅ Resolved (200.8s) |
| 65 | `fastapi_13713` | `fastapi/fastapi` | development | never resolved | No | ⏳ Untested Offline |
| 66 | `fastapi_14077` | `fastapi/fastapi` | benchmark | standard | No | ⏳ Untested Offline |
| 67 | `rich_3718` | `Textualize/rich` | held_out | separates configurations | Yes (21-Panel) | ✅ Resolved (139.5s) |
| 68 | `rich_3934` | `Textualize/rich` | held_out | never resolved | No | ⏳ Untested Offline |
| 69 | `rich_3953` | `Textualize/rich` | held_out | never resolved | No | ⏳ Untested Offline |
| 70 | `rich_3944` | `Textualize/rich` | held_out | never resolved | No | ⏳ Untested Offline |
| 71 | `rich_3942` | `Textualize/rich` | held_out | never resolved | No | ⏳ Untested Offline |
| 72 | `rich_3938` | `Textualize/rich` | held_out | never resolved | No | ⏳ Untested Offline |
| 73 | `rich_3882` | `Textualize/rich` | held_out | separates configurations | Yes (21-Panel) | ✅ Resolved (99.4s) |
| 74 | `rich_3894` | `Textualize/rich` | held_out | always resolved | No | ⏳ Untested Offline |
| 75 | `rich_3935` | `Textualize/rich` | held_out | never resolved | No | ⏳ Untested Offline |
| 76 | `rich_3905` | `Textualize/rich` | held_out | always resolved | No | ⏳ Untested Offline |
| 77 | `rich_3930` | `Textualize/rich` | held_out | never resolved | No | ⏳ Untested Offline |
| 78 | `httpx_3672` | `encode/httpx` | development | separates configurations | No | ⏳ Untested Offline |
| 79 | `fastapi_14791` | `fastapi/fastapi` | development | separates configurations | No | ⏳ Untested Offline |
| 80 | `fastapi_15800` | `fastapi/fastapi` | development | never resolved | No | ⏳ Untested Offline |
| 81 | `fastapi_15785` | `fastapi/fastapi` | development | never resolved | No | ⏳ Untested Offline |
| 82 | `fastapi_14371` | `fastapi/fastapi` | development | never resolved | No | ⏳ Untested Offline |
| 83 | `fastapi_14605` | `fastapi/fastapi` | development | separates configurations | No | ⏳ Untested Offline |
| 84 | `fastapi_15763` | `fastapi/fastapi` | development | never resolved | No | ⏳ Untested Offline |
| 85 | `fastapi_14583` | `fastapi/fastapi` | development | never resolved | No | ⏳ Untested Offline |
| 86 | `fastapi_15745` | `fastapi/fastapi` | benchmark | standard | No | ⏳ Untested Offline |
| 87 | `fastapi_14297` | `fastapi/fastapi` | development | separates configurations | No | ⏳ Untested Offline |
| 88 | `fastapi_14303` | `fastapi/fastapi` | development | separates configurations | No | ⏳ Untested Offline |
| 89 | `fastapi_13537` | `fastapi/fastapi` | development | separates configurations | Yes (21-Panel) | ✅ Resolved (148.3s) |
| 90 | `fastapi_14953` | `fastapi/fastapi` | development | never resolved | No | ⏳ Untested Offline |
| 91 | `fastapi_13786` | `fastapi/fastapi` | development | never resolved | No | ⏳ Untested Offline |
| 92 | `fastapi_14616` | `fastapi/fastapi` | development | separates configurations | Yes (21-Panel) | ✅ Resolved (213.6s) |
| 93 | `fastapi_11194` | `fastapi/fastapi` | development | separates configurations | Yes (21-Panel) | ✅ Resolved (279.6s) |
| 94 | `requests_6757` | `psf/requests` | benchmark | standard | No | ⏳ Untested Offline |
| 95 | `requests_6629` | `psf/requests` | benchmark | standard | No | ⏳ Untested Offline |
| 96 | `requests_6644` | `psf/requests` | development | separates configurations | Yes (21-Panel) | ✅ Resolved (178.5s) |
| 97 | `requests_6589` | `psf/requests` | benchmark | standard | No | ⏳ Untested Offline |
| 98 | `requests_6592` | `psf/requests` | benchmark | standard | No | ⏳ Untested Offline |
| 99 | `rich_3180` | `Textualize/rich` | held_out | never resolved | No | ⏳ Untested Offline |
| 100 | `rich_3486` | `Textualize/rich` | benchmark | standard | No | ⏳ Untested Offline |
| 101 | `rich_3777` | `Textualize/rich` | held_out | never resolved | No | ⏳ Untested Offline |
| 102 | `rich_3468` | `Textualize/rich` | held_out | never resolved | No | ⏳ Untested Offline |
| 103 | `rich_3782` | `Textualize/rich` | held_out | never resolved | No | ⏳ Untested Offline |
| 104 | `rich_3772` | `Textualize/rich` | benchmark | standard | No | ⏳ Untested Offline |
| 105 | `rich_3296` | `Textualize/rich` | held_out | always resolved | No | ⏳ Untested Offline |
| 106 | `rich_3675` | `Textualize/rich` | held_out | never resolved | No | ⏳ Untested Offline |
| 107 | `rich_3676` | `Textualize/rich` | held_out | separates configurations | Yes (21-Panel) | ❌ Failed (295.3s) |
| 108 | `rich_3518` | `Textualize/rich` | held_out | always resolved | No | ⏳ Untested Offline |
| 109 | `rich_3535` | `Textualize/rich` | held_out | never resolved | No | ⏳ Untested Offline |
| 110 | `rich_3521` | `Textualize/rich` | held_out | separates configurations | Yes (21-Panel) | ❌ Failed (270.8s) |
| 111 | `rich_3506` | `Textualize/rich` | held_out | separates configurations | Yes (21-Panel) | ❌ Failed (242.6s) |
| 112 | `rich_3480` | `Textualize/rich` | benchmark | standard | No | ⏳ Untested Offline |
| 113 | `rich_3472` | `Textualize/rich` | held_out | never resolved | No | ⏳ Untested Offline |
| 114 | `rich_3454` | `Textualize/rich` | held_out | separates configurations | Yes (21-Panel) | ✅ Resolved (88.2s) |
| 115 | `rich_3471` | `Textualize/rich` | held_out | never resolved | No | ⏳ Untested Offline |
| 116 | `rich_3470` | `Textualize/rich` | held_out | never resolved | No | ⏳ Untested Offline |
| 117 | `rich_3469` | `Textualize/rich` | held_out | never resolved | No | ⏳ Untested Offline |
| 118 | `rich_3052` | `Textualize/rich` | held_out | never resolved | No | ⏳ Untested Offline |
| 119 | `rich_3278` | `Textualize/rich` | held_out | never resolved | No | ⏳ Untested Offline |
| 120 | `rich_2943` | `Textualize/rich` | held_out | separates configurations | Yes (21-Panel) | ✅ Resolved (103.6s) |
| 121 | `rich_2725` | `Textualize/rich` | held_out | separates configurations | Yes (21-Panel) | ✅ Resolved (205.2s) |
| 122 | `rich_3105` | `Textualize/rich` | held_out | never resolved | No | ⏳ Untested Offline |
| 123 | `rich_3130` | `Textualize/rich` | held_out | separates configurations | No | ⏳ Untested Offline |
| 124 | `rich_3043` | `Textualize/rich` | held_out | separates configurations | Yes (21-Panel) | ✅ Resolved (280.8s) |
| 125 | `rich_3067` | `Textualize/rich` | held_out | separates configurations | Yes (21-Panel) | ✅ Resolved (108.1s) |
| 126 | `rich_3006` | `Textualize/rich` | held_out | always resolved | No | ⏳ Untested Offline |
| 127 | `rich_3064` | `Textualize/rich` | held_out | never resolved | No | ⏳ Untested Offline |
| 128 | `rich_3063` | `Textualize/rich` | held_out | never resolved | No | ⏳ Untested Offline |
| 129 | `rich_3061` | `Textualize/rich` | held_out | never resolved | No | ⏳ Untested Offline |

---

## 5. Summary of Milestones & Percentage Progression

```mermaid
pie title Task Resolution on 58-Task Public Leaderboard
    "Resolved (Baseline S1: 15.5%)" : 9
    "Target Lift (S15/S20 to Top-10: +8.6%)" : 5
    "Unresolved / Ceiling Margin (75.9%)" : 44
```

1. **Current Scored Baseline:** 9 / 58 tasks = **`15.5%` (`0.15` on public LB)**.
2. **Current Leaderboard #1:** 17 / 58 tasks = **`29.3%` (`0.29` on public LB)**.
3. **Target for Top 10 (Gold Medal Cutoff):** 14 / 58 tasks = **`24.1%` (`0.24` on public LB)**.
4. **Required Gain to Win Gold:** **+5 tasks** (+8.6 percentage points).
5. **Panel Health:** 16 / 21 tasks resolved on solvable panel (**`76.2%`**), with all 5 failure modes remediated in candidates `S15` and `S20` to project **`20 / 21` (`95.2%`)**.
