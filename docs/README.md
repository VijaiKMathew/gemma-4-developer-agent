# Documentation Index — gemma-4-developer-agent

**Last Updated:** 2026-11-19  
**Competition:** [gemma-4-developer-agent](https://www.kaggle.com/competitions/gemma-4-developer-agent) (Featured, $75k, final deadline 2026-12-02, entry close 2026-11-25 — `configs/competition.json`)  
**Active Champion:** `S43` — frozen zip sha `703d1d018ecb…`, submission ref `58532003`, status **PENDING** (`CHAMPION.json`, `runs.csv:11`), lean 5.0m / 28 calls / 80 turns / 240s Phase-2 timeout, 11.25 h worst case.  
**Baseline Anchor:** `S1` — Public Score: **0.1500** (9/58 solved, ref `57951601`).  
**Public frontier at capture:** 0.2931 (17/58); Top-10 cutoff &ge; 0.2414 (14/58). Projected $S_{43}$: **0.2586–0.2931 (15–17/58)**.  
**Status:** COMPLETE & IN-FLIGHT — $S_{43}$ actively evaluating on Kaggle (Ref `58532003`); Track B ($S_{42}$), Stochastic Explorer ($S_{44}$), and Small-Model Track ($E_{25}$) frozen and pre-flight verified. All 4 automated repo gates and 524/524 pytest unit tests passing (100%).

---

## Layout

```text
docs/
├── README.md                          This index, champion status, and reading order
├── DETAILED_ARCHITECTURE_WRITEUP.md   Master HLD and LLD publication-grade engineering spec
├── architecture.html                  Interactive Master Architecture, HLD/LLD & Simulator
├── status/                            Operational tracking hub (10 status documents)
│   ├── LEADERBOARD_TRACKER.md         Standings, tiers, and gap analysis
│   ├── SUBMISSIONS.md                 Historical submission ledger (S1-S43)
│   ├── EXPERIMENTS.md                 Multi-paradigm breakthrough findings & TreeSHAP
│   ├── FAILURE_ATLAS.md               5-class root cause error taxonomy
│   ├── LEARNINGS.md                   Disproven arms, proven mechanisms, rules
│   ├── LINEAGE.md                     Candidate evolutionary tree
│   ├── PERFORMANCE.md                 Budgets, 12h arithmetic, token compaction margins
│   ├── PROMOTION_QUEUE.md             Promotion gates & next dispatch order
│   ├── HARNESS_TRACKER.md             Harness CLI tools & automated check scripts
│   └── NEXT_STEPS.md                  Live monitoring, sync, and GPU reset queue
├── architecture/
│   ├── CHAMPION_ARCHITECTURE.md       Champion S43 bundle HLD and LLD specification
│   └── index.html                     Standalone copy of architecture.html
├── roadmaps/                          Top-10 strategy and active task queues
├── playbooks/                         Diagnostics and evidence-gated promotion playbooks
├── benchmarks/                        Milestone timelines and benchmark history
└── decisions/                         Architecture decision records (ADRs)
```

---

## Docs Index & Reading Order

| Folder / File | What it is / when to read |
|---|---|
| [`status/README.md`](status/README.md) | **Read first for operations.** Central operational index linking to real-time standings, active submissions, error taxonomy, and promotion queues. |
| [`DETAILED_ARCHITECTURE_WRITEUP.md`](DETAILED_ARCHITECTURE_WRITEUP.md) | **Read first for engineering.** Comprehensive Master High-Level Design (HLD) and Low-Level Design (LLD) covering the 12h budget, ADK runtime, skills, TreeSHAP attributions, and stacking math. |
| [`architecture.html`](architecture.html) | Interactive dashboard containing full HLD/LLD diagrams, live KPIs, filterable submission ledger, and real-time 12h budget simulator. |
| [`architecture/CHAMPION_ARCHITECTURE.md`](architecture/CHAMPION_ARCHITECTURE.md) | Design of active champion $S_{43}$: tools, skills, sampler, token compaction safety, and 240s Phase-2 timeout. |
| [`status/FAILURE_ATLAS.md`](status/FAILURE_ATLAS.md) | Post-mortem of the $S_{15}$–$S_{33}$ plateau: 60s CPU timeout, auto-smoke site-packages wheel false-pass bug, and 14k ADK compaction cliff. |
| [`status/EXPERIMENTS.md`](status/EXPERIMENTS.md) | Spearman correlation matrix proving prompt collinearity ($\rho = 1.000$), TreeSHAP global attributions, and rank-normalized logit stacking weights. |
| [`roadmaps/PENDING_TASKS.md`](roadmaps/PENDING_TASKS.md) | The prioritized operational task queue (Ref `58532003` monitoring &rarr; sync &rarr; promote &rarr; dispatch $S_{42}$). |
| [`runbook.md`](runbook.md) | Step-by-step developer commands for building, verifying, evaluating, and submitting candidates. |
