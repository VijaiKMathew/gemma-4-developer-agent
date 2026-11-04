# Finals Pre-Flight Verification Report

**Date:** 2026-11-04  
**Overall Status:** ALL SYSTEMS GO (READY TO SUBMIT)  

## Verified Finalists

| Tag | Model | Worst-Case Hours | Bundle SHA-256 | Audit Status |
|---|---|---|---|---|
| `S11` | `gemma-4-31b-it-qat-w4a16-ct` | 17.25 h | `648bc1977a59` | `READY` |
| `S12` | `gemma-4-31b-it-qat-w4a16-ct` | 17.25 h | `8c57e0cc46b2` | `READY` |
| `E11` | `gemma-4-e4b-it-qat-w4a16-ct` | 17.25 h | `1ceb76310db3` | `READY` |

## Pre-Flight Invariants Verified
- [x] Exactly one allowed model per candidate bundle.
- [x] Zero audit warnings on sampling, tools, or timeout settings.
- [x] Worst-case setup + task execution fits within the 12-hour evaluation window.
- [x] Bundles compiled cleanly with official ADK runner.
