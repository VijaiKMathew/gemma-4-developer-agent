.PHONY: setup fetch official test build verify status lb sync eval submit

setup:
	uv venv --python 3.13 && uv pip install -r pyproject.toml

fetch:
	uv run python -m harness.fetch_data --all

official:
	uv run python -m harness.setup_official

test:
	uv run pytest -q

build:
	uv run python -m harness.build_submission --agent submission --tag S5

verify:
	uv run python -m harness.verify

status:
	uv run python -m harness.status

lb:
	uv run python -m harness.leaderboard_watch

sync:
	uv run python -m harness.sync

eval:
	uv run python -m harness.eval_candidate --tag S4 --panel solvable --n 21 --push

submit:
	uv run python -m harness.submit --tag S1 --hypothesis "manual submit"

loop:
	uv run python -m harness.loop_engineering

swarm:
	uv run python -m harness.swarm_command

boost:
	uv run python -m harness.boost_top10

finals-check:
	uv run python -m harness.finals_check
