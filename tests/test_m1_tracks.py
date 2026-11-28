"""Unit and integration tests for Milestone M1 (Features 1–7).

Covers:
1. Feature 1: ADK session-state interpolation (`{problem_description}` + `{hints?}`) & brace safety.
2. Feature 2: Bash scratch prevention & `_prune_untracked_scratch` (nested `tmp/`, `localize.py`
   entry/exit, `edit.py` `EditError`, `test_run.py` timeout) + `install_editor`/`PROTECTED` parity.
3. Feature 3: `vllm 0.19.1` bracket sanitization in `localize.py` + 31B Track A/B sampling & budget parity.
4. Feature 4: `test_run.py` `unittest` auto-fallback/runner + Loop L5 stdlib `trace` edited-hunk coverage.
5. Feature 5: Loop L6 safe clean-candidate checkpointing (temp `GIT_INDEX_FILE` untracked capture +
   non-regression guard across `edit.py`, `test_run.py`, `finalize.py` + rollback hint).
6. Feature 6: E4B sampling (`T=0.50, top_p=0.95, top_k=64, max_output_tokens=8192, thinking_budget=1024`)
   and compact E4B prompt (`<= 3200` chars, zero backticks, no `[` `]`, `A-B`, `"Done."`).
7. Feature 7: 5-bundle script/`SKILL.md` parity, 31B prompt parity, and `loop_engineering` verification.
"""

from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

sys.dont_write_bytecode = True

from harness import audit_config, loop_engineering, official
from harness.build_submission import ROOT, validate_bundle


def _load_script(bundle_dir: Path, name: str):
    sys.dont_write_bytecode = True
    path = bundle_dir / "skills" / "swe" / "scripts" / name
    spec = importlib.util.spec_from_file_location(f"m1_{bundle_dir.name}_{name[:-3]}", path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _init_git_repo(ws: Path, files: dict[str, str]) -> None:
    ws.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-q"], cwd=ws, check=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=ws, check=True)
    subprocess.run(["git", "config", "user.name", "Tester"], cwd=ws, check=True)
    for rel, content in files.items():
        p = ws / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=ws, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=ws, check=True)


def test_f1_adk_prompt_state_interpolation_and_brace_safety():
    for rel in ("submission/prompts/system.md", "submission-e4b/prompts/system.md"):
        txt = (ROOT / rel).read_text(encoding="utf-8")
        assert "`" not in txt
        assert "STATE:" not in txt
        assert "AUTO-VERIFY: PASSED" not in txt
        assert "{problem_description}" in txt
        assert "{hints?}" in txt
        assert "{hints}" not in txt
        for repo_leak in ("fastapi", "rich", "requests", "docs_src", "TextIOBase"):
            assert repo_leak not in txt, f"repo-specific token {repo_leak!r} leaked into {rel}"

    sys_31b = (ROOT / "submission/prompts/system.md").read_text(encoding="utf-8")
    sys_e4b = (ROOT / "submission-e4b/prompts/system.md").read_text(encoding="utf-8")
    assert len(sys_31b) <= 4800
    assert len(sys_e4b) <= 3200
    assert "[" not in sys_e4b and "]" not in sys_e4b

    # Verify against real google.adk.utils.instructions_utils.inject_session_state
    adk_check = """
import asyncio, json
from pathlib import Path
from types import SimpleNamespace
from google.adk.utils.instructions_utils import inject_session_state

async def run():
    for rel in ("submission/prompts/system.md", "submission-e4b/prompts/system.md"):
        tmpl = Path(rel).read_text(encoding="utf-8")
        ctx_no_hints = SimpleNamespace(_invocation_context=SimpleNamespace(
            session=SimpleNamespace(state={"problem_description": "Fix {x} crash"}),
            artifact_service=None,
        ))
        out1 = await inject_session_state(tmpl, ctx_no_hints)
        assert "Fix {x} crash" in out1, rel
        assert '{"query": Q}' in out1, rel
        assert "{problem_description}" not in out1, rel
        assert "{hints?}" not in out1, rel

        ctx_hints = SimpleNamespace(_invocation_context=SimpleNamespace(
            session=SimpleNamespace(state={"problem_description": "Fix bug", "hints": "Check foo.py"}),
            artifact_service=None,
        ))
        out2 = await inject_session_state(tmpl, ctx_hints)
        assert "Fix bug" in out2 and "Check foo.py" in out2, rel
    print("ADK_OK")

asyncio.run(run())
"""
    res = official.run(["-c", adk_check])
    assert res.returncode == 0, f"ADK check failed:\n{res.stdout}\n{res.stderr}"
    assert "ADK_OK" in res.stdout


def test_f2_scratch_pruning_on_localize_edit_error_and_timeout(tmp_path, monkeypatch, capsys):
    localize = _load_script(ROOT / "submission", "localize.py")
    edit = _load_script(ROOT / "submission", "edit.py")
    test_run = _load_script(ROOT / "submission", "test_run.py")

    ws = tmp_path / "ws"
    _init_git_repo(
        ws,
        {
            "pkg/__init__.py": "",
            "pkg/mod.py": "def compute_total(x):\n    return x + 1\n",
            "tests/test_mod.py": (
                "import time\n"
                "from pkg.mod import compute_total\n\n"
                "def test_slow():\n"
                "    time.sleep(1.5)\n"
                "    assert compute_total(1) == 2\n"
            ),
        },
    )

    # 1. localize.py prunes top-level and nested tmp/ scratch files, keeping real new source files
    (ws / "repro_tmp.py").write_text("print(1)\n", encoding="utf-8")
    (ws / "tmp").mkdir()
    (ws / "tmp" / "check_x.py").write_text("print(2)\n", encoding="utf-8")
    (ws / "debug_1.py").write_text("print(3)\n", encoding="utf-8")
    (ws / "pkg" / "new_mod.py").write_text("def helper():\n    return 7\n", encoding="utf-8")

    rc_loc = localize.main(["--query", "compute_total", "--root", str(ws)])
    capsys.readouterr()
    assert rc_loc == 0
    assert not (ws / "repro_tmp.py").exists()
    assert not (ws / "tmp" / "check_x.py").exists()
    assert not (ws / "tmp").exists()
    assert not (ws / "debug_1.py").exists()
    assert (ws / "pkg" / "new_mod.py").is_file()

    # 2. edit.py prunes scratch even when EditError is raised
    (ws / "debug_2.py").write_text("x = 1\n", encoding="utf-8")
    (ws / "tmp").mkdir(exist_ok=True)
    (ws / "tmp" / "repro_inside.py").write_text("x = 2\n", encoding="utf-8")
    monkeypatch.setattr(edit, "read_payload", lambda: "<<<<<<< SEARCH\nmissing_line\n=======\nok\n>>>>>>> REPLACE\n")
    rc_edit = edit.main(["--root", str(ws), "pkg/mod.py"])
    capsys.readouterr()
    assert rc_edit == 1
    assert not (ws / "debug_2.py").exists()
    assert not (ws / "tmp" / "repro_inside.py").exists()

    # 3. test_run.py prunes scratch on TimeoutExpired
    (ws / "repro_to.py").write_text("x = 3\n", encoding="utf-8")
    (ws / "tmp").mkdir(exist_ok=True)
    (ws / "tmp" / "check_to.py").write_text("x = 4\n", encoding="utf-8")
    monkeypatch.chdir(ws)
    monkeypatch.setattr(test_run, "TEST_TIMEOUT_S", 0.2)
    rc_tr = test_run.main(["tests/test_mod.py", "-x", "-q"])
    out_tr = capsys.readouterr().out
    assert rc_tr == 124
    assert "TIMEOUT:" in out_tr
    assert not (ws / "repro_to.py").exists()
    assert not (ws / "tmp" / "check_to.py").exists()


def test_f3_localize_bracket_sanitization_and_31b_sampling(tmp_path, capsys):
    localize = _load_script(ROOT / "submission", "localize.py")
    ws = tmp_path / "ws"
    _init_git_repo(
        ws,
        {
            "pkg/__init__.py": "",
            "pkg/json_codec.py": (
                "class JsonEncoder:\n"
                "    def encode_list(self, items: list[str]) -> str:\n"
                "        return ','.join(items)\n"
            ),
        },
    )

    cleaned = localize.clean_query("- [x] Checklist item\nJsonEncoder Json[list[str]]")
    assert "[" not in cleaned and "]" not in cleaned
    assert "Checklist item" not in cleaned
    assert "JsonEncoder" in cleaned

    for argv in (
        ["--query", "JsonEncoder[list[str]]", "--k", "[12]", "--root", str(ws)],
        ["[--query", "JsonEncoder]", "--k", "10", "--root", str(ws)],
    ):
        rc = localize.main(argv)
        out = capsys.readouterr().out
        assert rc == 0
        assert "JsonEncoder" in out

    # Track A (submission/) sampling comments & values
    s1_txt = (ROOT / "submission/configs/sampling.yaml").read_text(encoding="utf-8")
    assert "S59" in s1_txt
    assert "T=0.55" not in s1_txt and "thinking_budget: 1536" not in s1_txt
    s1_cfg = yaml.safe_load(s1_txt)
    assert s1_cfg == {
        "temperature": 0.60,
        "top_p": 0.95,
        "top_k": 64,
        "max_output_tokens": 8192,
        "thinking_config": {"thinking_budget": 2048, "include_thoughts": True},
    }

    # Track B (submission-s2/) sampling & eval_config
    s2_cfg = yaml.safe_load((ROOT / "submission-s2/configs/sampling.yaml").read_text(encoding="utf-8"))
    assert s2_cfg == {
        "temperature": 0.35,
        "top_p": 0.95,
        "top_k": 64,
        "max_output_tokens": 8192,
        "thinking_config": {"thinking_budget": 1536, "include_thoughts": True},
    }
    s2_eval = yaml.safe_load((ROOT / "submission-s2/eval_config.yaml").read_text(encoding="utf-8"))["evaluation"]
    assert s2_eval["max_time_minutes"] == 5.0
    assert s2_eval["timeout_seconds"] == 240
    assert s2_eval["max_tool_calls"] == 28
    assert s2_eval["max_turns"] == 80


def test_f4_test_run_unittest_fallback_and_trace_hunk_coverage(tmp_path, monkeypatch, capsys):
    test_run = _load_script(ROOT / "submission", "test_run.py")
    ws = tmp_path / "ws"
    _init_git_repo(
        ws,
        {
            "pkg/__init__.py": "",
            "pkg/calc.py": (
                "def add(a, b):\n"
                "    return a + b\n"
            ),
            "tests/test_u.py": (
                "import unittest\n"
                "from pkg.calc import add\n\n"
                "class CalcSuite(unittest.TestCase):\n"
                "    def test_add_ok(self):\n"
                "        self.assertEqual(add(2, 3), 5)\n\n"
                "    def test_fail_demo(self):\n"
                "        self.assertEqual(add(2, 3), 6)\n"
            ),
            "tests/test_unrelated.py": (
                "def test_smoke_unrelated():\n"
                "    assert 1 + 1 == 2\n"
            ),
        },
    )
    monkeypatch.chdir(ws)

    # 1. Explicit unittest runner: pass & fail + Test-Delta + FAILURE FRAME + <=2400 compress_traceback
    rc_u_pass = test_run.main(["--runner", "unittest", "tests/test_u.py", "-x", "-q", "-k", "test_add_ok"])
    out_u_pass = capsys.readouterr().out
    assert rc_u_pass == 0

    rc_u_fail = test_run.main(["--runner", "unittest", "tests/test_u.py", "-x", "-q"])
    out_u_fail = capsys.readouterr().out
    assert rc_u_fail != 0
    assert "[FAILURE FRAME:" in out_u_fail
    delta_data = json.loads((ws / ".git" / "swe" / "traces" / "test_delta.json").read_text(encoding="utf-8"))
    assert delta_data["tests/test_u.py"]["failed"]

    # 2. Simulated missing pytest ("No module named pytest") auto-falls back to unittest
    orig_run_trace = test_run._run_with_hunk_trace

    def _fake_no_pytest(root_arg, env_arg, runner_arg, run_args, edited_exec):
        if runner_arg == "pytest":
            return 1, f"{sys.executable}: No module named pytest", {}
        return orig_run_trace(root_arg, env_arg, runner_arg, run_args, edited_exec)

    monkeypatch.setattr(test_run, "_run_with_hunk_trace", _fake_no_pytest)
    rc_auto = test_run.main(["tests/test_u.py", "-x", "-q", "-k", "test_add_ok"])
    out_auto = capsys.readouterr().out
    assert rc_auto == 0
    assert "[TEST-DELTA: FIXED" in out_auto
    monkeypatch.undo()
    monkeypatch.chdir(ws)

    # 3. Loop L5 stdlib trace edited-hunk coverage
    (ws / "pkg" / "calc.py").write_text(
        "def add(a, b):\n"
        "    if a < 0:\n"
        "        return -99\n"
        "    return a + b\n",
        encoding="utf-8",
    )
    # Test that doesn't call add() -> 0/2 WARNING (lines 2-3 inserted before unchanged line 4)
    rc_zero = test_run.main(["tests/test_unrelated.py", "-x", "-q"])
    out_zero = capsys.readouterr().out
    assert rc_zero == 0
    assert "[HUNK-COVERAGE: WARNING 0/2 edited lines executed in pkg/calc.py:2-3" in out_zero

    # Test that executes line 2 (`if a < 0:`) but misses line 3 (`return -99`) -> 1/2
    rc_part = test_run.main(["--runner", "unittest", "tests/test_u.py", "-k", "test_add_ok"])
    out_part = capsys.readouterr().out
    assert rc_part == 0
    assert "[HUNK-COVERAGE: 1/2 edited lines executed; unexecuted: pkg/calc.py:3]" in out_part
    assert len(test_run.compress_traceback(out_part)) <= 2400

    # Replace line 2-4 with an always-executed edit (`return a + b + 0`) -> full coverage
    (ws / "pkg" / "calc.py").write_text(
        "def add(a, b):\n"
        "    total = a + b\n"
        "    return total\n",
        encoding="utf-8",
    )
    rc_full = test_run.main(["--runner", "unittest", "tests/test_u.py", "-k", "test_add_ok"])
    out_full = capsys.readouterr().out
    assert rc_full == 0
    assert "[HUNK-COVERAGE: 2/2 edited lines executed]" in out_full


def test_f5_loop_l6_safe_checkpoint_and_rollback(tmp_path, monkeypatch, capsys):
    edit = _load_script(ROOT / "submission", "edit.py")
    test_run = _load_script(ROOT / "submission", "test_run.py")
    finalize = _load_script(ROOT / "submission", "finalize.py")

    ws = tmp_path / "ws"
    _init_git_repo(
        ws,
        {
            "pkg/__init__.py": "",
            "pkg/calc.py": "def add(a, b):\n    return a - b\n",
            "tests/test_calc.py": "from pkg.calc import add\n\ndef test_add():\n    assert add(2, 3) == 5\n",
        },
    )
    monkeypatch.chdir(ws)
    monkeypatch.setenv("SWE_DISABLE_AUTO_SMOKE", "1")

    # 1. Apply valid fix + create untracked helper module
    monkeypatch.setattr(
        edit,
        "read_payload",
        lambda: "<<<<<<< SEARCH\ndef add(a, b):\n    return a - b\n=======\nfrom pkg.helper import sum_two\n\ndef add(a, b):\n    return sum_two(a, b)\n>>>>>>> REPLACE\n",
    )
    assert edit.main(["--root", str(ws), "pkg/calc.py"]) == 0
    capsys.readouterr()

    monkeypatch.setattr(edit, "read_payload", lambda: "def sum_two(a, b):\n    return a + b\n")
    assert edit.main(["--root", str(ws), "pkg/helper.py"]) == 0
    capsys.readouterr()

    # 2. Run passing test -> promotes best.diff with test_verified=True & captures untracked pkg/helper.py
    assert test_run.main(["tests/test_calc.py", "-x", "-q"]) == 0
    capsys.readouterr()

    best_diff = ws / ".git" / "swe" / "candidates" / "best.diff"
    best_meta = json.loads((ws / ".git" / "swe" / "candidates" / "best_meta.json").read_text(encoding="utf-8"))
    assert best_diff.is_file()
    passing_diff_txt = best_diff.read_text(encoding="utf-8")
    assert "pkg/calc.py" in passing_diff_txt
    assert "pkg/helper.py" in passing_diff_txt
    assert best_meta["test_verified"] is True and best_meta["test_rc"] == 0

    # Main git index must remain unmutated (pkg/helper.py is still ??)
    st = subprocess.run(["git", "status", "--porcelain=v1"], cwd=ws, capture_output=True, text=True, check=True).stdout
    assert "?? pkg/helper.py" in st

    # 3. Apply a compiling edit that breaks tests -> must NOT overwrite test-verified best.diff
    monkeypatch.setattr(
        edit,
        "read_payload",
        lambda: "<<<<<<< SEARCH\n    return sum_two(a, b)\n=======\n    return a - b\n>>>>>>> REPLACE\n",
    )
    assert edit.main(["--root", str(ws), "pkg/calc.py"]) == 0
    capsys.readouterr()
    assert best_diff.read_text(encoding="utf-8") == passing_diff_txt

    assert test_run.main(["tests/test_calc.py", "-x", "-q"]) == 1
    capsys.readouterr()
    assert best_diff.read_text(encoding="utf-8") == passing_diff_txt

    # Unverified finalize must also preserve test-verified best.diff
    assert finalize.main(["--root", str(ws)]) == 0
    capsys.readouterr()
    assert best_diff.read_text(encoding="utf-8") == passing_diff_txt

    # 4. Syntax error in working tree -> finalize returns 1 and prints ROLLBACK AVAILABLE
    (ws / "pkg" / "calc.py").write_text("def add(a, b):\n    return (\n", encoding="utf-8")
    rc_fin_err = finalize.main(["--root", str(ws)])
    out_fin_err = capsys.readouterr().out
    assert rc_fin_err == 1
    assert "ROLLBACK AVAILABLE (Loop L6 clean candidate)" in out_fin_err

    # Verify best.diff cleanly applies to HEAD
    subprocess.run(["git", "checkout", "--", "pkg/calc.py"], cwd=ws, check=True)
    (ws / "pkg" / "helper.py").unlink()
    apply_chk = subprocess.run(["git", "apply", "--check", str(best_diff)], cwd=ws, capture_output=True, text=True)
    assert apply_chk.returncode == 0, apply_chk.stderr


def test_f6_e4b_sampling_and_compact_prompt():
    e4b_cfg = yaml.safe_load((ROOT / "submission-e4b/configs/sampling.yaml").read_text(encoding="utf-8"))
    assert e4b_cfg == {
        "temperature": 0.50,
        "top_p": 0.95,
        "top_k": 64,
        "max_output_tokens": 8192,
        "thinking_config": {"thinking_budget": 1024, "include_thoughts": True},
    }
    e4b_prompt = (ROOT / "submission-e4b/prompts/system.md").read_text(encoding="utf-8")
    assert len(e4b_prompt) <= 3200
    assert "`" not in e4b_prompt
    assert "[" not in e4b_prompt and "]" not in e4b_prompt
    assert "A-B" in e4b_prompt
    assert "Done." in e4b_prompt
    assert "Outdated-test rule" in e4b_prompt
    assert "{problem_description}" in e4b_prompt
    assert "{hints?}" in e4b_prompt

    info = validate_bundle(ROOT / "submission-e4b")
    assert info["models"] == ["gemma-4-e4b-it-qat-w4a16-ct"]
    assert not audit_config.audit(ROOT / "submission-e4b")["warnings"]


def test_f7_five_bundle_script_parity_and_loop_engineering():
    all_bundles = ("submission", "submission-e4b", "submission-s2", "submission-s3", "submission-s5")
    for rel in (
        "skills/swe/SKILL.md",
        "skills/swe/scripts/localize.py",
        "skills/swe/scripts/edit.py",
        "skills/swe/scripts/test_run.py",
        "skills/swe/scripts/finalize.py",
    ):
        ref = (ROOT / "submission" / rel).read_bytes()
        for b in all_bundles[1:]:
            assert (ROOT / b / rel).read_bytes() == ref, f"{b}/{rel} diverged from submission/{rel}"

    ref_prompt = (ROOT / "submission/prompts/system.md").read_bytes()
    for b in ("submission-s2", "submission-s3", "submission-s5"):
        assert (ROOT / b / "prompts/system.md").read_bytes() == ref_prompt

    for b in ("submission", "submission-s2", "submission-e4b"):
        rep = loop_engineering.verify_inner_loops(ROOT / b)
        assert rep["all_loops_verified"] is True, f"{b}: {rep}"
        assert rep["v17_horizon_scratch_traceback_recap"] is True, f"{b}: {rep}"
        assert rep["v21_test_run_delta_and_checkpoint"] is True, f"{b}: {rep}"
