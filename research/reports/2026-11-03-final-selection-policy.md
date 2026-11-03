# Final Selection Policy

**Deadline:** entry/merge 2026-11-25; final 2026-12-02.
**Slots:** two final submissions.

## Candidate matrix

| Tag | Model | Budget (min/calls/turns/cmd) | Output/think | Summaries | Purpose |
|---|---|---|---|---|---|
| S1 | 31B | 5/20/60/60 | 8192/2048 | on | Lean probe; already pending. |
| S2 | 31B | 8/28/80/240 | 8192/4096 | on | **Reference regime; primary.** |
| S3 | 31B | 8/28/80/240 | 8192/2048 | on | Decorrelated T=1.0/top_k=64. |
| S5 | 31B | 8/28/80/240 | 8192/4096 | on | Single-lever top_p=1.0 arm. |
| S4 | 31B | 7/28/70/240 | 6144/2048 | off | Compaction-safe experiment. |
| E1 | E4B | 8/28/80/240 | 8192/2048 | on | Bonus lottery (heredoc). |
| E3 | E4B | 8/28/80/240 | 8192/2048 | on | Bonus lottery (native edit_file). |

## Decision rules

1. **Promotion:** a candidate must beat the current champion by at least one task on the 21-task solvable panel, averaged over 3 runs, with the CI excluding zero.
2. **Budget:** reject if the measured projection exceeds 11.0 h or the panel mean exceeds ~330 s.
3. **Main final:** the highest mean 31B candidate, preferring the reference regime on ties.
4. **Second final:** the most decorrelated 31B candidate (different temperature/top_k and prompt).
5. **E4B exception:** replace the second 31B final only if the E4B control solves at least one task and is within two tasks of the second 31B candidate. Otherwise keep two 31B finals.
6. **Tie-break:** earlier submission wins; do not wait until the last day to select.

## Current recommendation

- **Final A:** S2 (reference regime) unless S5's top_p=1.0 arm wins the panel cleanly.
- **Final B:** S3 (decorrelated) unless S4 or an E4B control clearly beats it.
- **S1** remains the pending LB draw and a data point, not the presumed final.
