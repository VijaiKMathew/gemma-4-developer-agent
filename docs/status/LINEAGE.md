# Candidate Lineage & Evolutionary Tree

**Competition:** `gemma-4-developer-agent` (Featured, $75,000, deadline 2026-12-02)  
**Last Updated:** 2026-11-19 02:50:00 UTC  

---

## 1. Candidate Evolutionary Tree

```text
                                  ┌─────────────────────────────┐
                                  │      S1 Baseline Anchor      │
                                  │   (Public Score: 0.1500)    │
                                  │   sha256: 9445ab062e20...   │
                                  └──────────────┬──────────────┘
                                                 │
                   ┌─────────────────────────────┴─────────────────────────────┐
                   │                                                           │
                   ▼ (Branch A: ARGON/FABLE Complex)                           ▼ (Branch B: Small-Model Track)
     ┌───────────────────────────┐                               ┌───────────────────────────┐
     │            S15            │                               │            E1             │
     │   (Score: 0.12, v4 intro) │                               │   (Score: 0.05, E4B zero) │
     └─────────────┬─────────────┘                               └─────────────┬─────────────┘
                   │                                                           │
                   ▼                                                           ▼
     ┌───────────────────────────┐                               ┌───────────────────────────┐
     │            S24            │                               │            E11            │
     │   (Score: 0.10, v7 fail)  │                               │   (Proven E4B Anchor)     │
     └─────────────┬─────────────┘                               └─────────────┬─────────────┘
                   │                                                           │
                   ▼                                                           ▼
     ┌───────────────────────────┐                               ┌───────────────────────────┐
     │         S28 / S31         │                               │       E20 / E25 (LoRA)    │
     │   (Score: 0.13, plateau)  │                               │   (swe_lora adapter)      │
     └─────────────┬─────────────┘                               └───────────────────────────┘
                   │
                   ▼
     ┌───────────────────────────┐
     │            S33            │
     │   (Score: 0.12, v13 240s) │
     └─────────────┬─────────────┘
                   │
                   ▼
     ┌─────────────────────────────────────────────────────────────────────────┐
     │                  Forensic Error & Attribution Audit                     │
     │  - Identified Auto-Smoke Subprocess Trap (26.9% failure)                │
     │  - Identified 60s CPU Container Timeout Trap (38.5% failure)            │
     │  - Identified 14k ADK Context Compaction Cliff                          │
     └────────────────────────────────────┬────────────────────────────────────┘
                                          │
            ┌─────────────────────────────┼─────────────────────────────┐
            │                             │                             │
            ▼                             ▼                             ▼
┌───────────────────────────┐ ┌───────────────────────────┐ ┌───────────────────────────┐
│     S43 (Active Champ)    │ │     S42 (Track B Anchor)  │ │   S44 (Stochastic Expl)   │
│ Pure Clean S1 Engine      │ │ AST Symbol Query Fallback │ │ High Entropy T=0.85       │
│ + 240s Phase-2 Timeout    │ │ Surgical Blast Radius     │ │ top_p=0.95, top_k=64      │
│ + Call 18 Finalize Mandate│ │ Honest CV Anchor          │ │ Private LB Shakeup Armor  │
│ sha256: 703d1d018ecb...   │ │ sha256: 154738129d6c...   │ │ sha256: 6696059e3883...   │
│ Status: PENDING           │ │ Status: STAGED            │ │ Status: STAGED            │
└───────────────────────────┘ └───────────────────────────┘ └───────────────────────────┘
```

---

## 2. Lineage Milestone Descriptions

1. **Generation 1: S1 (Baseline Foundation)**
   - Shipped 2026-11-03.
   - Public Score: 0.1500 (9/58 tasks).
   - Four-tool architecture: `read_file`, `run_command`, `get_status`, `submit_patch`. Container skills: `localize.py`, `edit.py`, `finalize.py`.

2. **Generation 2: S15–S33 (The Over-Engineering Plateau)**
   - Added complex auto-smoke testing, loop controllers, AST analyzers, and prompt rules.
   - Result: Scores dropped from 0.15 to 0.10–0.13.
   - Diagnosis: Collinearity ($\rho = 1.000$) and auto-smoke subprocess traps.

3. **Generation 3: S41–S44 (The Multi-Paradigm Breakthrough)**
   - Stripped away auto-smoke traps.
   - Restored pure clean S1 editing engine while adopting 240s Phase-2 command timeouts.
   - Established dual-track portfolio:
     - **Track A ($S_{43}$ / $S_{41}$):** Pure performance public maximizer.
     - **Track B ($S_{42}$):** Conservative AST fallback defensive anchor.
     - **Stochastic Explorer ($S_{44}$):** High-temperature private shakeup candidate.
     - **Small Model ($E_{25}$):** Fine-tuned LoRA candidate for $10k track.
