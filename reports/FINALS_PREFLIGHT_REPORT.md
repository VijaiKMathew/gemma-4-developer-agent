# Finals Pre-Flight Verification Report

**Date:** 2026-11-04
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
| `E11` | `gemma-4-e4b-it-qat-w4a16-ct` | 17.25 h | Needs 4xL4 Summary | `1ceb76310db3` | `READY` |
| `E12` | `gemma-4-e4b-it-qat-w4a16-ct` | 11.25 h | YES (11.25h <= 11.5h) | `af5b27d035cd` | `READY` |
| `E13` | `gemma-4-e4b-it-qat-w4a16-ct` | 11.25 h | YES (11.25h <= 11.5h) | `79d478d42a1f` | `READY` |
| `E14` | `gemma-4-e4b-it-qat-w4a16-ct` | 11.25 h | YES (11.25h <= 11.5h) | `8d402cad738d` | `READY` |
| `E15` | `gemma-4-e4b-it-qat-w4a16-ct` | 11.25 h | YES (11.25h <= 11.5h) | `b0cb4fd9308f` | `READY` |

## Pre-Flight Invariants Verified
- [x] Exactly one allowed model per candidate bundle.
- [x] Zero audit warnings on sampling, tools, or timeout settings.
- [x] Lean-Fit finalists (`S13`, `S14`, `S15`, `S16`, `S17`, `E12`, `E13`, `E14`, `E15`) satisfy `worst_case_hours = 11.25 <= 11.5 h` for unconditional immediate submission.
- [x] Proven-Budget finalists (`S11`, `S12`, `S18`, `S19`, `E11`) are staged and ready for 4xL4 panel confirmation.
- [x] Small-Model LoRA finalist (`E15`) embeds `adapters/swe_lora/adapter_config.json` + `adapter_model.safetensors` wired via `adapter: swe_lora` in `agent.yaml`.
- [x] Bundles compiled cleanly with official ADK runner.
