# Repository Map — gemma-4-developer-agent

**Purpose:** Navigate the repository without re-scanning it.  
**Last Updated:** 2026-11-19 03:25:00 UTC  
**Active Champion:** `S43` (`sha256: 703d1d018ecb...`, Kaggle Ref `58532003`, Status: `PENDING`)  
**Baseline Anchor:** `S1` (Public Score `0.1500`, 9/58 solved)  

---

## 1. Directory Tree & Roles

### `docs/status/` (Operational Tracking Hub)
- Real-time tournament trackers, diagnostic logs, failure atlases, and execution queues.
- `LEADERBOARD_TRACKER.md`: Standings, tiers, gap to Top 10 (&ge;0.2414), and public vs private dynamics.
- `SUBMISSIONS.md`: Complete submission ledger (S1–S43), active in-flight ref 58532003, and candidate hashes.
- `EXPERIMENTS.md`: Spearman correlation matrix ($\rho$), TreeSHAP attributions, and stacking weights.
- `FAILURE_ATLAS.md`: 5-class error taxonomy (38.5% boundary timeouts, 26.9% auto-smoke traps).
- `LEARNINGS.md`: Disproven arms, proven mechanisms, and competition non-negotiables.
- `LINEAGE.md`: Evolutionary candidate tree from S1 to S43/S44 and E25.
- `PERFORMANCE.md`: Wall-clock budgets, 12h arithmetic, and compaction margins.
- `PROMOTION_QUEUE.md`: Promotion gates and next dispatch priority ($S_{42} \rightarrow S_{44} \rightarrow E_{25}$).
- `HARNESS_TRACKER.md`: Harness CLI commands, automated check scripts, and unit tests.
- `NEXT_STEPS.md`: Operational action plan and GPU reset queue.
- `README.md`: Index of all 10 status documents.

### `docs/` (Architecture & Engineering Specifications)
- `DETAILED_ARCHITECTURE_WRITEUP.md`: Publication-grade master HLD and LLD engineering specification.
- `architecture.html`: Interactive master architecture dashboard with SVG flows, live KPIs, and 12h budget simulator.
- `architecture/CHAMPION_ARCHITECTURE.md`: Technical specification of the promoted $S_{43}$ champion bundle.
- `architecture/index.html`: Standalone synchronized copy of `architecture.html`.
- `README.md`: Documentation navigation index and reading order.
- `runbook.md`: Developer guide with step-by-step verification and submission commands.
- `decisions.md`: Architecture Decision Records (D1 through D9).

### `research/` (Research & Theoretical Foundations)
- `top10/`: Deep dive research papers on competition dynamics, container skills, and multi-paradigm breakthrough strategy.
- `reports/`: Ablation reports, baseline validations, and post-audit multi-paradigm breakthrough reports.
- `notes/`: Raw competition intelligence and forum telemetry notes.

### `tools/` (Forensic Diagnostic & Breakthrough Scripts)
- `phase1_score_and_bottleneck_diagnosis.py`: Computes pairwise Spearman rank correlation matrix ($\rho$).
- `phase2_forensic_error_attribution.py`: Trains GBDT and computes exact recursive TreeSHAP values.
- `phase4_multi_paradigm_ensemble.py`: Solves for optimal rank-normalized logit stacking weights.

### Root Directory Scripts & Integrity Gates
- `check_submission.py`: Validates submission bundle structure, extensions, and 11.25h budget arithmetic.
- `check_champion.py`: Verifies `CHAMPION.json` schema, tag consistency, and benchmark benchmarks.
- `check_secrets.py`: Scans repository trees for credential leaks and private paths.
- `CHAMPION.json`: Single source of truth for the active champion ($S_{43}$) and baseline ($S_1$).
- `runs.csv`: Append-only ledger of all official Kaggle submissions.
- `PENDING_TASKS.md`: Operational task queue on `main`.
