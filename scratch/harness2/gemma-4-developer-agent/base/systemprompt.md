# gemma-4-developer-agent Harness (Harness² bridge)

Gemma 4 Developer Agent: self-contained SWE-agent harness bundle competition. One base model per submission, bundle < 3GiB, budget pinned (8 min / 28 tool calls / 80 turns / 240 s) unless a measured 4xL4 panel proves otherwise.

Probe gate: `python3 scripts/score.py <output_dir>` writes result.json from the repo's own gate command.
