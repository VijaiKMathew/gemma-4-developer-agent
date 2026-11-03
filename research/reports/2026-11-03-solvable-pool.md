# Gold-Solvable Pool (4xL4)

**Date:** 2026-11-03
**Kernel:** `vijaikm/g4-agent-eval` gold-only pass over the 40 discriminating public tasks.
**Result:** 21 of 40 reference patches pass in our 4xL4 subprocess environment.

## Why a filter is necessary

The public `wheels/` directory (124 wheels, last updated 2026-10-13) is missing test dependencies that several tasks import at collection time:

- `inline_snapshot` (fastapi)
- `dirty_equals`
- `annotated_doc`
- `typing_inspection`
- `pytest-httpbin`

The hidden test set is validated by the hosts, but the public tasks are what we can develop on. Running an agent on a task whose reference patch cannot pass produces a false zero, so the agent comparison must use only the solvable subset.

This matches the public forum report: 52 of 129 public tasks pass in a plain notebook; fastapi 10 of 67.

## Pool

| Repo | Tasks |
|---|---|
| `Textualize/rich` | `rich_2725`, `rich_2943`, `rich_3043`, `rich_3067`, `rich_3454`, `rich_3506`, `rich_3521`, `rich_3676`, `rich_3718`, `rich_3882`, `rich_4077` |
| `fastapi/fastapi` | `fastapi_11194`, `fastapi_13537`, `fastapi_14463`, `fastapi_14492`, `fastapi_14616`, `fastapi_14873`, `fastapi_5077`, `fastapi_9425`, `fastapi_9555` |
| `psf/requests` | `requests_6644` |

**Counts:** 11 rich, 9 fastapi, 1 requests.

## Failures (19)

`fastapi_12942`, `fastapi_13207`, `fastapi_14297`, `fastapi_14303`, `fastapi_14349`, `fastapi_14360`, `fastapi_14361`, `fastapi_14430`, `fastapi_14459`, `fastapi_14605`, `fastapi_14791`, `httpx_3672`, `requests_7205`, `requests_7309`, `requests_7315`, `requests_7328`, `requests_7427`, `requests_7505`, `rich_3130`.

These are excluded from agent comparisons, not from the competition: a candidate can still solve them on the hidden set if the scorer's environment is complete.

## Usage

```bash
uv run python -m harness.eval_candidate --tag S2 --panel solvable --n 21 --push
```

The generated kernel embeds the frozen candidate sha, runs the agent then the reference patch per task, and reports `resolved_on_solvable`. The reference phase is the control: if it fails, the task is not evidence about the agent.
