"""Tests for the ARGON & FABLE breakthrough roadmap implementations (v2, v3, v4, v5, & v6).

Covers:
1. edit.py 6-tier matcher including high-confidence fuzzy matching (>= 0.92),
   in-memory AST + bytecode pre-commit validation, failed-edit circuit breaker
   (.git/swe_failed_journal), and T-90s (elapsed >= 360s) emergency flush telemetry.
2. localize.py executable body-span detection (Sym.body_start / [body:A-B]) for
   functions with long parameter docstrings, lexical + body-span SOURCE OF #1
   inlining, dual SOURCE OF #1 + SOURCE OF #2 inlining for wrapper+helper pairs,
   module/file-stem anchoring + typing-annotation stop-word filtering, and
   specific [-k test_name] hint extraction in related_tests().
3. finalize.py AST pre-check and expanded scratch file hygiene (*_repro*.py).
4. harness/fable_audit.py 5-axis blocker classification and Phase C statistical
   promotion gate.
5. harness/lora_prep.py panel disjointness verification, QAT-aligned SFT turn
   formatting, and PEFT adapter_config.json validation.
6. v4, v5 & v6 Closed-Loop Engineering upgrades: automatic 5s post-edit pytest smoke
   check with workspace-first PYTHONPATH wheel-shadowing protection (_workspace_env),
   .git/swe/traces/last_smoke.txt persistence into finalize.py, Loop L1 fault-window
   slicing for >65-line functions, Loop L2 in-edit undefined-name warning + oscillation
   guard, Loop L3 FAILURE FRAME line pinpointing, Loop L4 active pre-submit smoke check,
   and zero warnings in harness.audit_config across S11-S23 and E11-E17.
"""

from __future__ import annotations

import importlib.util
import json
import sys
import time
from pathlib import Path

import pytest

sys.dont_write_bytecode = True

from harness import audit_config, fable_audit, loop_engineering, lora_prep
from harness.build_submission import ROOT


def _load_script(bundle_dir: Path, name: str):
    sys.dont_write_bytecode = True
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


def test_localize_body_start_and_dual_source_block():
    localize = _load_script(ROOT / "submission", "localize.py")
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
    s1 = syms[0]
    assert s1.start == 1
    assert s1.body_start == len(src_lines) - len(body_lines) + 1

    helper_lines = [
        "def _split_cells(text: str, cut: int) -> tuple[str, str]:",
        "    pos = int((cut / max(1, len(text))) * len(text))",
        "    return text[:pos], text[pos:]",
    ]
    syms2 = localize.symbols_of("rich/segment.py", "\n".join(helper_lines) + "\n")
    s2 = syms2[0]

    block = localize.source_block(
        [s1, s2],
        "anchored",
        {"fastapi/routing.py": src_lines, "rich/segment.py": helper_lines},
        lit_found=[],
    )
    assert f"SOURCE OF #1 fastapi/routing.py lines {s1.body_start}-{s1.end}" in block
    assert "SOURCE OF #2 rich/segment.py lines 1-3" in block
    assert "def _split_cells" in block


def test_localize_module_stem_anchoring_and_typing_stopwords():
    localize = _load_script(ROOT / "submission", "localize.py")
    null_src = (
        "class NullFile:\n"
        "    def __exit__(self, exc_type: Optional[Type[BaseException]], exc_val: Optional[BaseException], traceback: Optional[TracebackType]) -> None:\n"
        "        pass\n"
    )
    tb_src = (
        "class Traceback:\n"
        "    def extract(cls, exc_type, exc_value, traceback):\n"
        "        notes = getattr(exc_value, '__notes__', None)\n"
        "        return notes\n"
    )
    syms = localize.symbols_of("rich/_null_file.py", null_src) + localize.symbols_of("rich/traceback.py", tb_src)
    idx = localize.Index(syms)
    ident_ranked, anchors = localize.rank_ident(idx, "Exception.__notes__ traceback render")
    assert "rich/traceback.py" in anchors
    assert ident_ranked[0].startswith("rich.traceback.Traceback")

    rt = localize.related_tests(
        [s for s in syms if s.path == "rich/traceback.py"],
        {"tests/test_traceback.py": "def test_SyntaxError():\n    pass\n\ndef test_notes_rendering():\n    Traceback.extract(None, None, None)\n"},
        query="Exception.__notes__ traceback notes",
    )
    assert rt
    assert "[-k test_notes_rendering" in rt[0]


def test_finalize_scratch_regex_and_ast_check():
    finalize = _load_script(ROOT / "submission", "finalize.py")
    assert finalize.SCRATCH.search("rich_repro.py")
    assert finalize.SCRATCH.search("repro_issue.py")
    assert not finalize.SCRATCH.search("rich/traceback.py")


def test_lora_prep_disjointness_sft_formatter_and_adapter_validator(tmp_path):
    panel_file = tmp_path / "panel.json"
    panel_file.write_text(
        json.dumps({"tasks": [{"instance_id": "rich_3521", "repo": "Textualize/rich"}]}),
        encoding="utf-8",
    )
    clean_jsonl = tmp_path / "train.jsonl"
    clean_jsonl.write_text(
        json.dumps({"instance_id": "django_11001", "repo": "django/django"}) + "\n",
        encoding="utf-8",
    )
    res_ok = lora_prep.verify_panel_disjointness([clean_jsonl], panel_file)
    assert res_ok["disjoint"] is True
    assert res_ok["total_records"] == 1

    leak_jsonl = tmp_path / "leak.jsonl"
    leak_jsonl.write_text(
        json.dumps({"instance_id": "rich_3521", "repo": "Textualize/rich"}) + "\n",
        encoding="utf-8",
    )
    res_bad = lora_prep.verify_panel_disjointness([leak_jsonl], panel_file)
    assert res_bad["disjoint"] is False
    assert "rich_3521" in res_bad["overlapping_task_ids"]

    turn = lora_prep.format_sft_turn(
        thought=" ".join([f"w{i}" for i in range(220)]),
        state_line="EDIT | rich/segment.py:165-215 | fix _split_cells",
        tool_name="run_command",
        tool_args={"command": "python3 /workspace/.git/swe/edit.py rich/segment.py <<'EOF'\nEOF"},
        max_thought_words=180,
    )
    assert turn.startswith("<|channel>thought\n")
    assert "w179" in turn and "w180" not in turn
    assert "<channel|>STATE: EDIT | rich/segment.py:165-215 | fix _split_cells\n" in turn
    assert "<|tool_call>call:run_command{command:<|\"|>" in turn

    valid_cfg = {
        "peft_type": "LORA",
        "r": 16,
        "lora_alpha": 16,
        "target_modules": ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
    }
    assert lora_prep.validate_adapter_config(valid_cfg) == []

    bad_cfg = {
        "peft_type": "LORA",
        "r": 64,
        "lora_alpha": 32,
        "target_modules": ["q_proj", "embed_tokens"],
        "modules_to_save": ["lm_head"],
    }
    errs = lora_prep.validate_adapter_config(bad_cfg)
    assert len(errs) == 5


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

    assert not fable_audit.evaluate_promotion_gate([17.0, 18.0], 16.0, 8.0)["promote"]
    assert not fable_audit.evaluate_promotion_gate([16.0, 16.5, 16.2], 16.0, 8.0)["promote"]
    assert not fable_audit.evaluate_promotion_gate([18.0, 18.5, 19.0], 16.0, 11.5)["promote"]
    ok_gate = fable_audit.evaluate_promotion_gate([18.0, 18.0, 19.0], 16.0, 8.5, holdout_delta=1.5)
    assert ok_gate["promote"] is True


def test_v4_v5_v6_closed_loop_engineering(tmp_path):
    edit = _load_script(ROOT / "submission", "edit.py")
    localize = _load_script(ROOT / "submission", "localize.py")
    finalize = _load_script(ROOT / "submission", "finalize.py")

    # 1. Reverse caller + base-class inheritance indexing in localize.py v4
    src_proxy = (
        "import io\n"
        "class FileProxy(io.TextIOBase):\n"
        "    def write_proxy(self, data: str) -> int:\n"
        "        return _low_level_flush(data)\n"
        "\n"
        "def _low_level_flush(payload: str) -> int:\n"
        "    return len(payload)\n"
    )
    syms = localize.symbols_of("rich/file_proxy.py", src_proxy)
    idx = localize.Index(syms)
    assert "rich.file_proxy.FileProxy" in idx.by_base_lower["textiobase"]
    assert "rich.file_proxy.FileProxy.write_proxy" in idx.by_caller["_low_level_flush"]

    ident_ranked, anchors = localize.rank_ident(idx, "TextIOBase isatty")
    assert "TextIOBase" in anchors
    assert ident_ranked[0].startswith("rich.file_proxy.FileProxy")

    cg_ranked = localize.rank_call_graph(idx, ["rich.file_proxy._low_level_flush"])
    assert "rich.file_proxy.FileProxy.write_proxy" in cg_ranked

    # 2. Automatic 5-second post-edit pytest smoke check in edit.py v4/v5/v6
    ws = tmp_path / "workspace"
    (ws / ".git" / "swe" / "traces").mkdir(parents=True)
    (ws / "pkg").mkdir()
    (ws / "pkg" / "__init__.py").write_text("", encoding="utf-8")
    (ws / "pkg" / "calc.py").write_text("def add(a, b):\n    return a - b\n", encoding="utf-8")
    (ws / "tests").mkdir()
    (ws / "tests" / "test_calc.py").write_text(
        "from pkg.calc import add\n\ndef test_add_basic():\n    assert add(2, 3) == 5\n",
        encoding="utf-8",
    )
    (ws / ".git" / "swe" / "traces" / "top_test.txt").write_text("tests/test_calc.py\ttest_add_basic\n", encoding="utf-8")

    fail_smoke = edit.auto_smoke_test(str(ws), "pkg/calc.py")
    assert "AUTO-VERIFY: FAILED (tests/test_calc.py -k test_add_basic)" in fail_smoke

    (ws / "pkg" / "calc.py").write_text("def add(a, b):\n    return a + b\n", encoding="utf-8")
    pass_smoke = edit.auto_smoke_test(str(ws), "pkg/calc.py")
    assert "AUTO-VERIFY: PASSED (tests/test_calc.py -k test_add_basic)" in pass_smoke

    # 3. AST undefined-name check in finalize.py v4/v5 + TypeAlias builtin fix
    assert "TypeAlias" in finalize.BUILTINS_SET
    assert " TypeAlias" not in finalize.BUILTINS_SET
    bad_src = (
        "from __future__ import annotations\n"
        "import os\n\n"
        "def compute(items: list[UnknownTypeAnnotation]) -> int:\n"
        "    vals = [x * 2 for x in items]\n"
        "    if not vals:\n"
        "        return missing_helper_fn(os.getcwd())\n"
        "    return sum(vals)\n"
    )
    undef = finalize.ast_undefined_errors(bad_src.encode("utf-8"), "pkg/calc.py")
    assert len(undef) == 1
    assert "undefined name 'missing_helper_fn' in compute()" in undef[0]

    # 4. v5 _workspace_env PYTHONPATH wheel-shadowing protection & last_smoke.txt trace persistence
    ws_env = edit._workspace_env(str(ws))
    assert ws_env["PYTHONPATH"].startswith(str(ws))
    assert (ws / ".git" / "swe" / "traces" / "last_smoke.txt").is_file()
    assert "PASSED (tests/test_calc.py -k test_add_basic)" in (
        ws / ".git" / "swe" / "traces" / "last_smoke.txt"
    ).read_text(encoding="utf-8")

    # 5. v6 Closed-Loop Engineering (L1 fault-window slicing, L2 oscillation/undef guard, L3 failure frame, L4 finalize smoke check)
    loop_rep = loop_engineering.verify_inner_loops(ROOT / "submission")
    assert loop_rep["all_loops_verified"] is True
    proj_rep = loop_engineering.project_leaderboard_from_panel(ROOT / "results" / "kaggle_eval_S1")
    assert proj_rep["exceeds_top10_threshold"] is True

    osc1 = edit.check_oscillation(str(ws), "pkg/calc.py", ["def add(a, b):", "    return a + b"])
    assert osc1 == ""
    osc2 = edit.check_oscillation(str(ws), "pkg/calc.py", ["def add(a, b):", "    return a + b"])
    assert "LOOP WARNING" in osc2

    ew = edit.edit_undef_warning(["def bad(x):", "    return nonexistent_symbol(x)"], "pkg/calc.py")
    assert "WARNING (UNDEFINED NAME)" in ew
    assert "nonexistent_symbol" in ew

    ff = edit.extract_failure_frame(str(ws), "pkg/calc.py", '  File "/workspace/pkg/calc.py", line 2, in add\nAssertionError')
    assert "FAILURE FRAME in pkg/calc.py line 2" in ff


def test_submission_variants_parity_and_zero_audit_warnings():
    variants = ["submission-e4b", "submission-s2", "submission-s3", "submission-s5"]
    variants_31b = ["submission-s2", "submission-s3", "submission-s5"]
    for script in ("edit.py", "localize.py", "test_run.py", "finalize.py"):
        main_txt = (ROOT / "submission" / "skills" / "swe" / "scripts" / script).read_text(encoding="utf-8")
        for v in variants:
            v_txt = (ROOT / v / "skills" / "swe" / "scripts" / script).read_text(encoding="utf-8")
            assert main_txt == v_txt, f"submission and {v} diverged on {script}"

    sys_main = (ROOT / "submission" / "prompts" / "system.md").read_text(encoding="utf-8")
    sys_e4b = (ROOT / "submission-e4b" / "prompts" / "system.md").read_text(encoding="utf-8")
    skill_main = (ROOT / "submission" / "skills" / "swe" / "SKILL.md").read_text(encoding="utf-8")
    for v in variants:
        skill_v = (ROOT / v / "skills" / "swe" / "SKILL.md").read_text(encoding="utf-8")
        assert skill_main == skill_v, f"submission and {v} diverged on SKILL.md"
    for v in variants_31b:
        sys_v = (ROOT / v / "prompts" / "system.md").read_text(encoding="utf-8")
        assert sys_main == sys_v, f"submission and {v} diverged on 31B system.md"

    assert "`" not in sys_main, "system.md must not contain backticks (prevents vLLM gemma4 parser backtick splits)"
    assert "`" not in skill_main, "SKILL.md must not contain backticks"
    assert "STATE:" not in sys_main, "system.md must not bloat turns with STATE: breadcrumb rules"
    assert "STATE:" not in skill_main, "SKILL.md must not bloat turns with STATE: breadcrumb rules"
    assert "AUTO-VERIFY: PASSED" not in sys_main
    assert len(sys_main) <= 4800, f"system.md must stay <= 4800 chars, got {len(sys_main)}"
    assert ("SOURCE OF #2" in sys_main) or ("Phase 1: Locate" in sys_main)
    assert ("[body:start-end]" in sys_main) or ("Phase 2: Reproduce First" in sys_main)
    assert ("Proxy delegation rule" in sys_main) or ("Universal Python protocol rules" in sys_main)
    assert "isatty" in sys_main
    assert "{problem_description}" in sys_main
    assert "{hints?}" in sys_main

    assert len(sys_e4b) <= 3200, f"submission-e4b/prompts/system.md must be <= 3200 chars, got {len(sys_e4b)}"
    assert "`" not in sys_e4b
    assert "[" not in sys_e4b and "]" not in sys_e4b
    assert "STATE:" not in sys_e4b
    assert "AUTO-VERIFY: PASSED" not in sys_e4b
    assert "{problem_description}" in sys_e4b
    assert "{hints?}" in sys_e4b
    assert "A-B" in sys_e4b
    assert "Done." in sys_e4b
    assert "Outdated-test rule" in sys_e4b

    for target in (
        ROOT / "submission",
        ROOT / "submission-e4b",
        ROOT / "submission-s2",
        ROOT / "submission-s3",
        ROOT / "submission-s5",
        ROOT / "candidates" / "S11" / "bundle",
        ROOT / "candidates" / "S12" / "bundle",
        ROOT / "candidates" / "S13" / "bundle",
        ROOT / "candidates" / "S14" / "bundle",
        ROOT / "candidates" / "S15" / "bundle",
        ROOT / "candidates" / "S16" / "bundle",
        ROOT / "candidates" / "S17" / "bundle",
        ROOT / "candidates" / "S18" / "bundle",
        ROOT / "candidates" / "S19" / "bundle",
        ROOT / "candidates" / "S20" / "bundle",
        ROOT / "candidates" / "S21" / "bundle",
        ROOT / "candidates" / "S22" / "bundle",
        ROOT / "candidates" / "S23" / "bundle",
        ROOT / "candidates" / "S24" / "bundle",
        ROOT / "candidates" / "S25" / "bundle",
        ROOT / "candidates" / "S26" / "bundle",
        ROOT / "candidates" / "S27" / "bundle",
        ROOT / "candidates" / "S28" / "bundle",
        ROOT / "candidates" / "S29" / "bundle",
        ROOT / "candidates" / "S30" / "bundle",
        ROOT / "candidates" / "S31" / "bundle",
        ROOT / "candidates" / "S32" / "bundle",
        ROOT / "candidates" / "S33" / "bundle",
        ROOT / "candidates" / "S34" / "bundle",
        ROOT / "candidates" / "S35" / "bundle",
        ROOT / "candidates" / "S36" / "bundle",
        ROOT / "candidates" / "S37" / "bundle",
        ROOT / "candidates" / "S38" / "bundle",
        ROOT / "candidates" / "S39" / "bundle",
        ROOT / "candidates" / "S40" / "bundle",
        ROOT / "candidates" / "S41" / "bundle",
        ROOT / "candidates" / "S42" / "bundle",
        ROOT / "candidates" / "E11" / "bundle",
        ROOT / "candidates" / "E12" / "bundle",
        ROOT / "candidates" / "E13" / "bundle",
        ROOT / "candidates" / "E14" / "bundle",
        ROOT / "candidates" / "E15" / "bundle",
        ROOT / "candidates" / "E17" / "bundle",
        ROOT / "candidates" / "E16" / "bundle",
        ROOT / "candidates" / "E18" / "bundle",
        ROOT / "candidates" / "E19" / "bundle",
        ROOT / "candidates" / "E20" / "bundle",
        ROOT / "candidates" / "E21" / "bundle",
        ROOT / "candidates" / "E22" / "bundle",
        ROOT / "candidates" / "E23" / "bundle",
        ROOT / "candidates" / "E24" / "bundle",
        ROOT / "candidates" / "E25" / "bundle",
    ):
        rep = audit_config.audit(target)
        assert not rep["warnings"], f"unexpected audit warnings on {target}: {rep['warnings']}"


def test_v15_swarm_command_and_dual_track_gates():
    from harness import swarm_command

    rep = swarm_command.run_swarm_command()
    # Note: Until M2 updates harness/swarm_command.py:33-65 to distinguish 31B vs E4B prompt parity,
    # explorer_1_codebase_parity flags only the intentional E4B prompt specialization (`submission-e4b:system.md`).
    e1 = rep["explorers"]["explorer_1_parity"]
    assert e1["audit_warnings"] == []
    assert e1["zero_backticks_in_prompt"] is True
    assert e1["compaction_safe_under_8000b"] is True
    assert set(e1["variant_drift"]) <= {"submission-e4b:system.md"}
    assert rep["explorers"]["explorer_2_loops_cohorts"]["status"] == "PASS"
    assert rep["explorers"]["explorer_3_track_a_public"]["status"] == "PASS"
    assert rep["explorers"]["explorer_4_track_b_private"]["status"] == "PASS"
    assert rep["explorers"]["explorer_3_track_a_public"]["candidate"] == "S41"
    assert rep["explorers"]["explorer_4_track_b_private"]["track_b_main_candidate"] == "S42"
    assert rep["explorers"]["explorer_4_track_b_private"]["track_b_small_model_candidate"] == "E25"

