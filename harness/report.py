"""Summarize and compare 4xL4 evaluation runs."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent


def load(run: Path) -> dict:
    summary_path = run / "agent_eval" / "summary.json" if (run / "agent_eval").is_dir() else run / "summary.json"
    per_task_path = run / "agent_eval" / "per_task.jsonl" if (run / "agent_eval").is_dir() else run / "per_task.jsonl"
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    rows = []
    if per_task_path.exists():
        rows = [json.loads(line) for line in per_task_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return {"summary": summary, "rows": rows}


def result_rows(run: Path) -> list[dict]:
    out = []
    for row in load(run)["rows"]:
        agent = row.get("agent", {})
        gold = row.get("gold", {})
        out.append(
            {
                "id": row.get("id"),
                "repo": row.get("repo"),
                "agent": bool(agent.get("resolved")),
                "gold": bool(gold.get("resolved")),
                "patch_chars": agent.get("patch_chars", 0),
                "duration_s": agent.get("duration_s"),
                "error": (agent.get("error") or "")[:120],
            }
        )
    return out


def compare(runs: list[Path]) -> list[dict]:
    table: dict[str, dict[str, Any]] = {}
    for run in runs:
        for row in result_rows(run):
            table.setdefault(row["id"], {"id": row["id"], "repo": row["repo"]})[run.name] = row["agent"]
    return sorted(table.values(), key=lambda r: r["id"])


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("runs", nargs="+", type=Path)
    a = ap.parse_args(argv)
    names = [r.name for r in a.runs]
    print("run".ljust(28), "resolved", "gold_solvable", "n", "mean_s")
    for run in a.runs:
        s = load(run)["summary"]
        print(str(run.name).ljust(28), s.get("resolved"), s.get("gold_solvable"), s.get("n"), s.get("agent_phase_s_mean"))
    if len(a.runs) > 1:
        print("\nper task")
        for row in compare(a.runs):
            print(row["id"].ljust(22), row["repo"].ljust(18), *[str(row.get(n, "-")).ljust(8) for n in names])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
