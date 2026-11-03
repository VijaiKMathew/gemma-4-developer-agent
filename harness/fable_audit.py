"""FABLE Five-Axis Diagnostic Evaluator & Promotion Gate Auditor.

Implements the diagnostic taxonomy and statistical promotion gate defined in
`prompts/fable_meta_prompt.md` and `docs/breakthrough_argon_fable_roadmap.md`:

1. Procrastination / Horizon Exhaustion (>120s or >6 calls before first edit, or 0 edits)
2. Tool Mangling / Parsing Deadlock (vLLM parser splits, EDIT NOT APPLIED loops, duplicate calls)
3. Amnestic Trajectory (prompt tokens >= 14,336 without STATE: breadcrumbs)
4. Over-Exploration of Multi-File Trees (>2 files edited or >5 files read on single-file bugs)
5. Fragile Verification / Test Overfit (bare full-repo pytest, scratch files in patch, or unverified wrong fix)

Usage:
    uv run python -m harness.fable_audit results/kaggle_eval_S1/agent_eval
"""

from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path
from statistics import mean, median, stdev
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
COMPACTION_TOKEN_THRESHOLD = 14336
PROCRASTINATION_S_THRESHOLD = 120.0
PROCRASTINATION_CALL_THRESHOLD = 6

EDIT_CMD_RX = re.compile(r"edit\.py\s+([^\s<\"']+)")
PYTEST_RX = re.compile(r"\bpytest\b")
STATE_RX = re.compile(r"(?m)^STATE:\s*(LOCALIZE|EDIT|VERIFY|SUBMIT|\w+)\s*\|")


def _extract_edit_target(cmd: str) -> str | None:
    m = EDIT_CMD_RX.search(cmd)
    if not m:
        return None
    return m.group(1).strip().lstrip("./")


def _is_bare_pytest(cmd: str) -> bool:
    if not PYTEST_RX.search(cmd):
        return False
    # Targeted pytest names a test_*.py / *_test.py path or uses -k
    has_test_file = bool(re.search(r"[\w./-]*test[\w./-]*\.py", cmd))
    has_k_flag = bool(re.search(r"\s-k\s+", cmd))
    return not (has_test_file or has_k_flag)


def analyze_trace(trace_path: Path, row: dict[str, Any] | None = None) -> dict[str, Any]:
    """Analyze a single ATIF-v1.7 trace file and return FABLE diagnostic metrics."""
    data = json.loads(trace_path.read_text(encoding="utf-8"))
    steps = data.get("steps", [])
    task_id = trace_path.stem.removeprefix("trace_")
    agent_row = (row or {}).get("agent", {})
    gold_row = (row or {}).get("gold", {})
    resolved = bool(agent_row.get("resolved", False))
    gold_resolved = bool(gold_row.get("resolved", True))
    duration_s = float(agent_row.get("duration_s") or 0.0)
    patch_text = str(agent_row.get("patch") or "")
    error_text = str(agent_row.get("error") or "")

    t_start: float | None = None
    for s in steps:
        ts = (s.get("extra") or {}).get("timestamp")
        if isinstance(ts, (int, float)):
            t_start = float(ts)
            break

    call_idx = 0
    first_edit_call: int | None = None
    first_edit_s: float | None = None
    files_edited: list[str] = []
    files_read: list[str] = []
    max_prompt_tokens = 0
    max_completion_tokens = 0
    restatement_turns = 0
    state_breadcrumbs = 0
    agent_turns = 0
    parser_or_edit_failures = 0
    duplicate_call_loops = 0
    full_pytest_runs = 0
    targeted_pytest_runs = 0
    finalize_runs = 0
    submitted = False
    prev_call_sig: str | None = None

    for s in steps:
        if s.get("source") != "agent":
            continue
        agent_turns += 1
        msg = str(s.get("message") or "")
        if STATE_RX.search(msg):
            state_breadcrumbs += 1

        metrics = s.get("metrics") or {}
        pt = int(metrics.get("prompt_tokens") or 0)
        ct = int(metrics.get("completion_tokens") or 0)
        if pt > max_prompt_tokens:
            max_prompt_tokens = pt
        if ct > max_completion_tokens:
            max_completion_tokens = ct
        if ct >= 1000:
            restatement_turns += 1

        obs_content = str((s.get("observation") or {}).get("content") or "")
        if "EDIT NOT APPLIED" in obs_content or "mandatory input parameters" in obs_content.lower():
            parser_or_edit_failures += 1

        for tc in s.get("tool_calls") or []:
            call_idx += 1
            fn = str(tc.get("function_name") or "")
            args = tc.get("arguments") or {}
            sig = json.dumps([fn, args], sort_keys=True, default=str)
            if sig == prev_call_sig:
                duplicate_call_loops += 1
            prev_call_sig = sig

            tc_extra = tc.get("extra") or {}
            ts = tc_extra.get("timestamp")
            elapsed = (
                max(0.0, float(ts) - t_start)
                if isinstance(ts, (int, float)) and t_start is not None
                else float(tc_extra.get("elapsed_s") or 0.0)
            )

            if fn == "read_file":
                fp = str(args.get("filepath") or "").strip().lstrip("./")
                if fp and fp not in files_read:
                    files_read.append(fp)
            elif fn in ("edit_file", "write_file"):
                fp = str(args.get("filepath") or "").strip().lstrip("./")
                if fp and fp not in files_edited:
                    files_edited.append(fp)
                if first_edit_call is None:
                    first_edit_call = call_idx
                    first_edit_s = round(elapsed, 1)
            elif fn == "run_command":
                cmd = str(args.get("command") or "")
                target = _extract_edit_target(cmd)
                if target:
                    if target not in files_edited:
                        files_edited.append(target)
                    if first_edit_call is None:
                        first_edit_call = call_idx
                        first_edit_s = round(elapsed, 1)
                if "finalize.py" in cmd:
                    finalize_runs += 1
                if PYTEST_RX.search(cmd):
                    if _is_bare_pytest(cmd):
                        full_pytest_runs += 1
                    else:
                        targeted_pytest_runs += 1
            elif fn == "run_skill_script":
                fp = str(args.get("file_path") or "")
                if "finalize.py" in fp:
                    finalize_runs += 1
            elif fn == "submit_patch":
                submitted = True

    scratch_in_patch = bool(re.search(r"^\+\+\+ b/(repro|debug|scratch|tmp|test_)", patch_text, re.M))

    blockers: list[str] = []
    if (
        first_edit_call is None
        or first_edit_call > PROCRASTINATION_CALL_THRESHOLD
        or (first_edit_s is not None and first_edit_s > PROCRASTINATION_S_THRESHOLD)
        or "timeout" in error_text.lower()
    ):
        blockers.append("procrastination_horizon_exhaustion")
    if parser_or_edit_failures >= 1 or duplicate_call_loops >= 1:
        blockers.append("tool_mangling_parser_deadlock")
    if max_prompt_tokens >= COMPACTION_TOKEN_THRESHOLD and state_breadcrumbs == 0:
        blockers.append("compaction_amnesia")
    if len(files_edited) > 2 or len(files_read) > 5:
        blockers.append("multi_file_over_exploration")
    if full_pytest_runs > 0 or scratch_in_patch or (not resolved and first_edit_call is not None and targeted_pytest_runs == 0):
        blockers.append("verification_fragility")
    if not resolved and not blockers:
        blockers.append("verification_fragility")

    return {
        "id": task_id,
        "resolved": resolved,
        "gold_resolved": gold_resolved,
        "duration_s": duration_s,
        "tool_calls": call_idx,
        "agent_turns": agent_turns,
        "first_edit_call": first_edit_call,
        "first_edit_s": first_edit_s,
        "files_edited": files_edited,
        "files_read_count": len(files_read),
        "max_prompt_tokens": max_prompt_tokens,
        "max_completion_tokens": max_completion_tokens,
        "restatement_turns": restatement_turns,
        "state_breadcrumbs": state_breadcrumbs,
        "parser_or_edit_failures": parser_or_edit_failures,
        "duplicate_call_loops": duplicate_call_loops,
        "full_pytest_runs": full_pytest_runs,
        "targeted_pytest_runs": targeted_pytest_runs,
        "finalize_runs": finalize_runs,
        "submitted": submitted,
        "scratch_in_patch": scratch_in_patch,
        "error": error_text,
        "blockers": blockers,
    }


def audit_run(eval_dir: Path) -> dict[str, Any]:
    """Run the FABLE Five-Axis Diagnostic Audit over an agent_eval directory."""
    base = eval_dir / "agent_eval" if (eval_dir / "agent_eval").is_dir() else eval_dir
    summary_path = base / "summary.json"
    per_task_path = base / "per_task.jsonl"
    traces_dir = base / "results" / "traces"

    summary = json.loads(summary_path.read_text(encoding="utf-8")) if summary_path.is_file() else {}
    rows_by_id: dict[str, dict[str, Any]] = {}
    if per_task_path.is_file():
        for line in per_task_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                rows_by_id[r["id"]] = r

    task_reports: list[dict[str, Any]] = []
    if traces_dir.is_dir():
        for tp in sorted(traces_dir.glob("trace_*.json")):
            tid = tp.stem.removeprefix("trace_")
            task_reports.append(analyze_trace(tp, rows_by_id.get(tid)))

    resolved_tasks = [t for t in task_reports if t["resolved"]]
    failed_tasks = [t for t in task_reports if not t["resolved"] and t["gold_resolved"]]

    res_edit_s = [t["first_edit_s"] for t in resolved_tasks if t["first_edit_s"] is not None]
    fail_edit_s = [t["first_edit_s"] for t in failed_tasks if t["first_edit_s"] is not None]
    res_edit_call = [t["first_edit_call"] for t in resolved_tasks if t["first_edit_call"] is not None]
    fail_edit_call = [t["first_edit_call"] for t in failed_tasks if t["first_edit_call"] is not None]

    blocker_counts: dict[str, int] = {
        "procrastination_horizon_exhaustion": 0,
        "tool_mangling_parser_deadlock": 0,
        "compaction_amnesia": 0,
        "multi_file_over_exploration": 0,
        "verification_fragility": 0,
    }
    for t in failed_tasks:
        for b in t["blockers"]:
            blocker_counts[b] = blocker_counts.get(b, 0) + 1

    all_risk_counts: dict[str, int] = {k: 0 for k in blocker_counts}
    for t in task_reports:
        for b in t["blockers"]:
            all_risk_counts[b] = all_risk_counts.get(b, 0) + 1

    return {
        "tag": summary.get("tag", base.name),
        "n": len(task_reports),
        "resolved": len(resolved_tasks),
        "failed_solvable": len(failed_tasks),
        "agent_phase_s_mean": summary.get("agent_phase_s_mean"),
        "cohort_timing": {
            "resolved_first_edit_s_median": round(median(res_edit_s), 1) if res_edit_s else None,
            "resolved_first_edit_s_mean": round(mean(res_edit_s), 1) if res_edit_s else None,
            "resolved_first_edit_call_median": round(median(res_edit_call), 1) if res_edit_call else None,
            "failed_first_edit_s_median": round(median(fail_edit_s), 1) if fail_edit_s else None,
            "failed_first_edit_s_mean": round(mean(fail_edit_s), 1) if fail_edit_s else None,
            "failed_first_edit_call_median": round(median(fail_edit_call), 1) if fail_edit_call else None,
            "failed_no_edit_count": sum(1 for t in failed_tasks if t["first_edit_call"] is None),
        },
        "failed_blocker_taxonomy": blocker_counts,
        "panel_wide_risk_taxonomy": all_risk_counts,
        "compaction_exposure_count": sum(1 for t in task_reports if t["max_prompt_tokens"] >= COMPACTION_TOKEN_THRESHOLD),
        "restatement_spike_tasks": sum(1 for t in task_reports if t["restatement_turns"] > 0),
        "scratch_polluted_patches": sum(1 for t in task_reports if t["scratch_in_patch"]),
        "failed_tasks_detail": failed_tasks,
        "tasks": task_reports,
    }


def evaluate_promotion_gate(
    candidate_dev_scores: list[float],
    baseline_dev_mean: float,
    projected_hours: float,
    holdout_delta: float | None = None,
    max_projected_hours: float = 11.0,
) -> dict[str, Any]:
    """FABLE Phase C statistical promotion gate.

    Requires:
    - >= 3 dev panel runs
    - mean improvement >= +1.0 task over baseline_dev_mean
    - 95% confidence interval lower bound > 0.0
    - projected_hours <= 11.0h (12h global sequential guard)
    - if holdout_delta is provided, holdout_delta >= mean_delta - 1.0
    """
    n = len(candidate_dev_scores)
    if n < 3:
        return {"promote": False, "reason": f"requires >= 3 dev runs (got {n})", "n": n}
    deltas = [x - baseline_dev_mean for x in candidate_dev_scores]
    mean_delta = mean(deltas)
    sd = stdev(deltas) if n > 1 else 0.0
    # t_0.975 for df=2 is 4.303, df=3 is 3.182, df>=4 approximated smoothly
    t_crit = 4.303 if n == 3 else (3.182 if n == 4 else 2.776 if n == 5 else 1.96)
    half_width = t_crit * (sd / math.sqrt(n)) if sd > 0 else 0.0
    ci_low = mean_delta - half_width
    ci_high = mean_delta + half_width

    if projected_hours > max_projected_hours:
        return {
            "promote": False,
            "reason": f"projected_hours {projected_hours:.2f}h exceeds {max_projected_hours:.2f}h cap",
            "mean_delta": round(mean_delta, 2),
            "ci_95": [round(ci_low, 2), round(ci_high, 2)],
        }
    if mean_delta < 1.0:
        return {
            "promote": False,
            "reason": f"mean_delta {mean_delta:.2f} < +1.0 task threshold",
            "mean_delta": round(mean_delta, 2),
            "ci_95": [round(ci_low, 2), round(ci_high, 2)],
        }
    if ci_low <= 0.0:
        return {
            "promote": False,
            "reason": f"95% CI [{ci_low:.2f}, {ci_high:.2f}] includes zero",
            "mean_delta": round(mean_delta, 2),
            "ci_95": [round(ci_low, 2), round(ci_high, 2)],
        }
    if holdout_delta is not None and holdout_delta < mean_delta - 1.0:
        return {
            "promote": False,
            "reason": f"holdout_delta {holdout_delta:.2f} regressed vs dev mean_delta {mean_delta:.2f}",
            "mean_delta": round(mean_delta, 2),
            "ci_95": [round(ci_low, 2), round(ci_high, 2)],
        }
    return {
        "promote": True,
        "reason": "all FABLE Phase C statistical and wall-clock gates satisfied",
        "mean_delta": round(mean_delta, 2),
        "ci_95": [round(ci_low, 2), round(ci_high, 2)],
        "projected_hours": round(projected_hours, 2),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("eval_dir", nargs="?", type=Path, default=ROOT / "results" / "kaggle_eval_S1")
    ap.add_argument("--json-out", type=Path, default=None)
    a = ap.parse_args(argv)
    report = audit_run(a.eval_dir)
    if a.json_out:
        a.json_out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    summary_view = {k: v for k, v in report.items() if k != "tasks"}
    print(json.dumps(summary_view, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
