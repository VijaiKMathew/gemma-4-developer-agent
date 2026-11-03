"""Tests for the ARGON & FABLE breakthrough roadmap implementations.

Covers:
1. edit.py 6-tier matcher including high-confidence fuzzy matching (>= 0.92),
   in-memory AST + bytecode pre-commit validation, failed-edit circuit breaker
   (.git/swe_failed_journal), and T-90s (elapsed >= 360s) emergency flush telemetry.
2. localize.py executable body-span detection (Sym.body_start / [body:A-B]) for
   functions with long parameter docstrings, lexical + body-span SOURCE OF #1
   inlining, and .git/swe/traces/localize.txt write-through.
3. harness/fable_audit.py 5-axis blocker classification and Phase C statistical
   promotion gate.
4. Exact script and prompt parity between submission/ and submission-e4b/.
"""

from __future__ import annotations

import importlib.util
import json
import sys
import time
from pathlib import Path

import pytest

sys.dont_write_bytecode = True

from harness import fable_audit
from harness.build_submission import ROOT


def _load_script(bundle_dir: Path, name: str):
    path = bundle_dir / "skills" / "swe" / "scripts" / name
    spec = importlib.util.spec_from_file_location(f"{bundle_dir.name}_{name[:-3]}", path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_edit_fuzzy_match_tier_and_indentation_preservation():
    edit = _load_script(ROOT / "submission", "edit.py")
    file_lines = [
        "class Router:",
        "    def dispatch(self, request_obj, response_cls):",
        "        if request_obj.headers.get('x-forwarded-proto') == 'https':",
        "            return response_cls(status=200, secure=True)",
        "        return response_cls(status=200, secure=False)",
    ]
    # Minor 1-char typo in search ('x-forwarded-prot' instead of 'x-forwarded-proto')
    # with shifted indentation -> similarity > 0.95, unique match
    search = [
        "if request_obj.headers.get('x-forwarded-prot') == 'https':",
        "    return response_cls(status=200, secure=True)",
    ]
    tier, hits = edit.find(file_lines, search)
    assert tier.startswith("fuzzy similarity"), f"expected fuzzy tier, got {tier}"
    assert len(hits) == 1
    start, end, reindent = hits[0]
    assert (start, end) == (2, 4)
    assert reindent("if True:") == "        if True:"


def test_edit_circuit_breaker_on_repeated_failed_search(tmp_path):
    edit = _load_script(ROOT / "submission", "edit.py")
    ws = tmp_path / "workspace"
    (ws / ".git" / "swe").mkdir(parents=True)
    target = ws / "pkg.py"
    target.write_text("def alpha():\n    return 1\n", encoding="utf-8")

    bad_block = edit.parse_blocks(
        "<<<<<<< SEARCH\ndef completely_missing_function(x, y):\n    return x + y\n=======\ndef replacement():\n    return 0\n>>>>>>> REPLACE"
    )
    lines = ["def alpha():", "    return 1"]
    with pytest.raises(edit.EditError, match="SEARCH not found"):
        edit.apply_blocks(lines, bad_block, "pkg.py", root=str(ws))

    # Second identical attempt must trip the circuit breaker
    with pytest.raises(edit.EditError, match="CIRCUIT BREAKER: identical failed SEARCH block"):
        edit.apply_blocks(lines, bad_block, "pkg.py", root=str(ws))


def test_edit_ast_precommit_validation_blocks_syntax_error():
    edit = _load_script(ROOT / "submission", "edit.py")
    err = edit.compile_error(["def broken(x:", "    return x"], "mod.py")
    assert err is not None
    assert "line" in err


def test_telemetry_emergency_flush_trigger(tmp_path):
    edit = _load_script(ROOT / "submission", "edit.py")
    localize = _load_script(ROOT / "submission", "localize.py")
    ws = tmp_path / "workspace"
    swe = ws / ".git" / "swe"
    swe.mkdir(parents=True)
    (swe / "t0").write_text(str(time.time() - 375.0), encoding="utf-8")
    (swe / "calls").write_text("7", encoding="utf-8")

    footer_e = edit._telemetry(str(ws))
    assert "EMERGENCY FLUSH (T-90s)" in footer_e
    footer_l = localize.telemetry_footer(str(ws), advice="normal advice")
    assert "EMERGENCY FLUSH (T-90s)" in footer_l


def test_localize_body_start_and_lexical_source_block():
    localize = _load_script(ROOT / "submission", "localize.py")
    # Simulate a FastAPI-style function with >70 lines of parameter annotations/docstring
    # followed by a short 6-line executable body.
    param_lines = [f"    param_{i}: int = {i}," for i in range(70)]
    body_lines = [
        "    if param_0 < 0:",
        "        raise ValueError('negative')",
        "    result = param_0 + param_1",
        "    return result",
    ]
    src_lines = ["def big_router_init(", *param_lines, ") -> int:", '    """Docstring line."""', *body_lines]
    src = "\n".join(src_lines) + "\n"
    syms = localize.symbols_of("fastapi/routing.py", src)
    assert len(syms) == 1
    s = syms[0]
    assert s.start == 1
    assert s.body_start == len(src_lines) - len(body_lines) + 1
    assert (s.end - s.body_start + 1) == len(body_lines)

    # Even though total lines (77) > SOURCE_MAX_LINES (65) and mode is 'lexical' with no literals,
    # source_block should emit the compact executable body!
    block = localize.source_block([s], "lexical", {"fastapi/routing.py": src_lines}, lit_found=[])
    assert f"SOURCE OF #1 fastapi/routing.py lines {s.body_start}-{s.end}" in block
    assert "raise ValueError('negative')" in block


def test_fable_audit_trace_classification_and_promotion_gate(tmp_path):
    trace_dir = tmp_path / "agent_eval" / "results" / "traces"
    trace_dir.mkdir(parents=True)
    (tmp_path / "agent_eval" / "summary.json").write_text(
        json.dumps({"tag": "T1", "agent_phase_s_mean": 180.0}), encoding="utf-8"
    )
    row = {
        "id": "demo_1",
        "repo": "demo/repo",
        "agent": {"resolved": False, "duration_s": 300.0, "patch": "", "error": "Agent exceeded session timeout"},
        "gold": {"resolved": True},
    }
    (tmp_path / "agent_eval" / "per_task.jsonl").write_text(json.dumps(row) + "\n", encoding="utf-8")
    trace = {
        "schema_version": "ATIF-v1.7",
        "steps": [
            {"step_id": 1, "source": "system", "message": "sys", "extra": {"timestamp": 1000.0}},
            {
                "step_id": 2,
                "source": "agent",
                "message": "Reading file without STATE breadcrumb",
                "metrics": {"prompt_tokens": 15000, "completion_tokens": 1400},
                "tool_calls": [
                    {
                        "function_name": "read_file",
                        "arguments": {"filepath": "a.py", "start_line": 1, "end_line": 50},
                        "extra": {"timestamp": 1050.0},
                    }
                ],
                "observation": {"content": "EDIT NOT APPLIED"},
            },
        ],
    }
    (trace_dir / "trace_demo_1.json").write_text(json.dumps(trace), encoding="utf-8")

    rep = fable_audit.audit_run(tmp_path)
    assert rep["failed_solvable"] == 1
    assert rep["failed_blocker_taxonomy"]["procrastination_horizon_exhaustion"] == 1
    assert rep["failed_blocker_taxonomy"]["compaction_amnesia"] == 1
    assert rep["failed_blocker_taxonomy"]["tool_mangling_parser_deadlock"] == 1
    assert rep["restatement_spike_tasks"] == 1

    # Statistical promotion gate checks
    assert not fable_audit.evaluate_promotion_gate([17.0, 18.0], 16.0, 8.0)["promote"]
    assert not fable_audit.evaluate_promotion_gate([16.0, 16.5, 16.2], 16.0, 8.0)["promote"]
    assert not fable_audit.evaluate_promotion_gate([18.0, 18.5, 19.0], 16.0, 11.5)["promote"]
    ok_gate = fable_audit.evaluate_promotion_gate([18.0, 18.0, 19.0], 16.0, 8.5, holdout_delta=1.5)
    assert ok_gate["promote"] is True


def test_submission_and_e4b_script_and_prompt_parity():
    for script in ("edit.py", "localize.py", "finalize.py"):
        main_txt = (ROOT / "submission" / "skills" / "swe" / "scripts" / script).read_text(encoding="utf-8")
        e4b_txt = (ROOT / "submission-e4b" / "skills" / "swe" / "scripts" / script).read_text(encoding="utf-8")
        assert main_txt == e4b_txt, f"submission and submission-e4b diverged on {script}"

    sys_main = (ROOT / "submission" / "prompts" / "system.md").read_text(encoding="utf-8")
    sys_e4b = (ROOT / "submission-e4b" / "prompts" / "system.md").read_text(encoding="utf-8")
    assert sys_main == sys_e4b
    assert "`" not in sys_main, "system.md must not contain backticks (prevents vLLM gemma4 parser backtick splits)"
    assert "STATE: <phase: LOCALIZE|EDIT|VERIFY|SUBMIT>" in sys_main
    assert "MANDATORY FIRST EDIT CHECKPOINT" in sys_main
    assert "EMERGENCY FLUSH" in sys_main
