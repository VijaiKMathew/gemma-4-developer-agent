# Submission queue

**Competition:** `gemma-4-developer-agent`  
**Updated:** 2026-11-29 11:15 UTC  
**Champion:** `S49` at 0.18 (11/58, ref `58762101`)  
**Queue document:** [`docs/status/PROMOTION_QUEUE.md`](docs/status/PROMOTION_QUEUE.md)

The earlier items in this file (`S54` still pending, then `S55` through `S57`) are closed. `S54` scored 0.13 and `S58` scored 0.15. Both are 5.0 minute runs inside the 6-to-9 task band.

## In the Kaggle queue

- [ ] **2026-11-29: second draw of `S49`.** Same frozen zip `82b82a42bd6b`. The 8.0 minute candidate `S61` is promoted but cannot be submitted until its timing panel projects 11.0 h or less, and that panel has not started (GPU session limit). Dispatch:

```bash
uv run python -m harness.submit --tag S49 \
  --measured-summary results/kaggle_eval_S49/agent_eval/summary.json \
  --hypothesis "S49 unchanged, second draw of the measured 6.0 min bundle"
```

## Waiting on a measurement

- [ ] **2026-11-30: `S61` if the panel fits.** Zip `faabad3664a1`. 24-task `public_sound` panel, then `harness.guard`. If the projection is above 11.0 h, do not submit it. Build a 7.0 minute variant and panel that instead.
- [ ] **2026-12-01: one more draw of whichever long-cap run scored higher.**
- [ ] **Before 2026-12-02 23:59 UTC: select the two strongest runs at 6.0 minutes or longer** in the Kaggle UI.

## Not in the queue

`S56`, `S57`, `S59`, `S60`, `E26`, any 5.0 minute bundle, and any copy of a public 0.24 notebook.
