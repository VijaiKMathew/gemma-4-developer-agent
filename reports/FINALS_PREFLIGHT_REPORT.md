# Finals Pre-Flight Verification Report

**Date:** 2026-11-05
**Overall Status:** ALL SYSTEMS GO (READY TO SUBMIT)

## Verified Finalists

| Tag | Model | Worst-Case Hours | Immediate 11.5h Gate | Bundle SHA-256 | Audit Status |
|---|---|---|---|---|---|
| `S11` | `gemma-4-31b-it-qat-w4a16-ct` | 17.25 h | Needs 4xL4 Summary | `648bc1977a59` | `READY` |
| `S12` | `gemma-4-31b-it-qat-w4a16-ct` | 17.25 h | Needs 4xL4 Summary | `8c57e0cc46b2` | `READY` |
| `S13` | `gemma-4-31b-it-qat-w4a16-ct` | 11.25 h | YES (11.25h <= 11.5h) | `f6eea0a5c733` | `READY` |
| `S14` | `gemma-4-31b-it-qat-w4a16-ct` | 11.25 h | YES (11.25h <= 11.5h) | `343d96d35681` | `READY` |
| `S15` | `gemma-4-31b-it-qat-w4a16-ct` | 11.25 h | YES (11.25h <= 11.5h) | `8cede24d1403` | `READY` |
| `S16` | `gemma-4-31b-it-qat-w4a16-ct` | 11.25 h | YES (11.25h <= 11.5h) | `a96b7c337775` | `READY` |
| `S17` | `gemma-4-31b-it-qat-w4a16-ct` | 11.25 h | YES (11.25h <= 11.5h) | `ff8e7dc29bed` | `READY` |
| `S18` | `gemma-4-31b-it-qat-w4a16-ct` | 17.25 h | Needs 4xL4 Summary | `49194c2134c2` | `READY` |
| `S19` | `gemma-4-31b-it-qat-w4a16-ct` | 17.25 h | Needs 4xL4 Summary | `563a0fd215ed` | `READY` |
| `S20` | `gemma-4-31b-it-qat-w4a16-ct` | 11.25 h | YES (11.25h <= 11.5h) | `2ea1a7919ab6` | `READY` |
| `S21` | `gemma-4-31b-it-qat-w4a16-ct` | 11.25 h | YES (11.25h <= 11.5h) | `0eb9db48f1ba` | `READY` |
| `S22` | `gemma-4-31b-it-qat-w4a16-ct` | 17.25 h | Needs 4xL4 Summary | `f9fdad59ea17` | `READY` |
| `S23` | `gemma-4-31b-it-qat-w4a16-ct` | 17.25 h | Needs 4xL4 Summary | `cd1800a1cb9a` | `READY` |
| `S24` | `gemma-4-31b-it-qat-w4a16-ct` | 11.25 h | YES (11.25h <= 11.5h) | `076609da50c2` | `READY` |
| `S25` | `gemma-4-31b-it-qat-w4a16-ct` | 11.25 h | YES (11.25h <= 11.5h) | `b0d08e14bf67` | `READY` |
| `S26` | `gemma-4-31b-it-qat-w4a16-ct` | 17.25 h | Needs 4xL4 Summary | `9ffab45f9248` | `READY` |
| `S27` | `gemma-4-31b-it-qat-w4a16-ct` | 17.25 h | Needs 4xL4 Summary | `a69b665de172` | `READY` |
| `S28` | `gemma-4-31b-it-qat-w4a16-ct` | 11.25 h | YES (11.25h <= 11.5h) | `822405580f75` | `READY` |
| `S29` | `gemma-4-31b-it-qat-w4a16-ct` | 11.25 h | YES (11.25h <= 11.5h) | `bc16058995c2` | `READY` |
| `S30` | `gemma-4-31b-it-qat-w4a16-ct` | 17.25 h | Needs 4xL4 Summary | `d9ff5ac75fbe` | `READY` |
| `E11` | `gemma-4-e4b-it-qat-w4a16-ct` | 17.25 h | Needs 4xL4 Summary | `1ceb76310db3` | `READY` |
| `E12` | `gemma-4-e4b-it-qat-w4a16-ct` | 11.25 h | YES (11.25h <= 11.5h) | `af5b27d035cd` | `READY` |
| `E13` | `gemma-4-e4b-it-qat-w4a16-ct` | 11.25 h | YES (11.25h <= 11.5h) | `79d478d42a1f` | `READY` |
| `E14` | `gemma-4-e4b-it-qat-w4a16-ct` | 11.25 h | YES (11.25h <= 11.5h) | `8d402cad738d` | `READY` |
| `E15` | `gemma-4-e4b-it-qat-w4a16-ct` | 11.25 h | YES (11.25h <= 11.5h) | `b0cb4fd9308f` | `READY` |
| `E16` | `gemma-4-e4b-it-qat-w4a16-ct` | 11.25 h | YES (11.25h <= 11.5h) | `2f958755b06f` | `READY` |
| `E17` | `gemma-4-e4b-it-qat-w4a16-ct` | 11.25 h | YES (11.25h <= 11.5h) | `3baaf59dbb61` | `READY` |
| `E18` | `gemma-4-e4b-it-qat-w4a16-ct` | 11.25 h | YES (11.25h <= 11.5h) | `82e1ed659be9` | `READY` |
| `E19` | `gemma-4-e4b-it-qat-w4a16-ct` | 11.25 h | YES (11.25h <= 11.5h) | `99ac641e214a` | `READY` |
| `E20` | `gemma-4-e4b-it-qat-w4a16-ct` | 11.25 h | YES (11.25h <= 11.5h) | `3706e9dcc11e` | `READY` |

## Pre-Flight Invariants Verified
- [x] Exactly one allowed model per candidate bundle.
- [x] Zero audit warnings on sampling, tools, or timeout settings.
- [x] Lean-Fit finalists (`S13`–`S17`, `S20`–`S21`, `S24`–`S25`, `E12`–`E19`) satisfy `worst_case_hours = 11.25 <= 11.5 h` for unconditional immediate submission.
- [x] Proven-Budget finalists (`S11`–`S12`, `S18`–`S19`, `S22`–`S23`, `S26`–`S27`, `E11`) are staged and ready for 4xL4 panel confirmation.
- [x] Small-Model LoRA finalists (`E15`, `E17`, `E19`) embed `adapters/swe_lora/adapter_config.json` + `adapter_model.safetensors` wired via `adapter: swe_lora` in `agent.yaml`.
- [x] Closed-Loop & Private-Set Hardening (L1–L4 v7) verified on `S24`–`S27` and `E18`–`E19` via `harness.loop_engineering`.
- [x] Bundles compiled cleanly with official ADK runner.
