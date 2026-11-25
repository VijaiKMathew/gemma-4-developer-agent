"""Regression and invariant tests for the v17 Top-10 Loop-Engineering & Swarm Breakthrough (S52 Track A, S51 Track B)."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

sys.dont_write_bytecode = True

from harness import audit_config, loop_engineering, swarm_command
from harness.build_submission import ROOT


def _load_bundle_script(bundle_dir: Path, name: str):
    path = bundle_dir / "skills" / "swe" / "scripts" / name
    spec = importlib.util.spec_from_file_location(f"v17_{bundle_dir.name}_{name[:-3]}", path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_edit_scratch_creation_guard_blocks_repro_scripts_but_allows_legit_modules(tmp_path: Path):
    (tmp_path / ".git").mkdir()
    edit = _load_bundle_script(ROOT / "submission", "edit.py")

    for bad_name in ("check_field.py", "repro_issue.py", "debug_bug.py", "poc_issue.py", "tmp/helper.py"):
        with pytest.raises(edit.EditError, match="scratch/repro script"):
            edit.run([bad_name], "print('hi')\n", str(tmp_path))
        assert not (tmp_path / bad_name).exists()

    # Legitimate new source module inside a package is still allowed
    (tmp_path / "pkg").mkdir()
    rc = edit.run(["pkg/new_helper.py"], "def helper() -> int:\n    return 42\n", str(tmp_path))
    assert rc == 0
    assert (tmp_path / "pkg" / "new_helper.py").is_file()


def test_edit_compress_traceback_strips_pytest_boilerplate():
    edit = _load_bundle_script(ROOT / "submission", "edit.py")
    noisy = (
        "============================= test session starts ==============================\n"
        "platform linux -- Python 3.13.0, pytest-8.3.0, pluggy-1.5.0\n"
        "cachedir: .pytest_cache\n"
        "rootdir: /workspace\n"
        "plugins: anyio-4.0\n"
        "collected 12 items\n"
        '  File "/usr/lib/python3.13/site-packages/_pytest/runner.py", line 341, in from_call\n'
        '  File "/workspace/rich/traceback.py", line 142, in extract\n'
        "E   AssertionError: assert \"['a']\" == ['a']\n"
        "FAILED tests/test_traceback.py::test_notes - AssertionError\n"
    )
    compact = edit.compress_traceback(noisy, max_lines=6)
    assert "platform linux" not in compact
    assert "cachedir:" not in compact
    assert "_pytest/runner.py" not in compact
    assert "AssertionError" in compact
    assert "rich/traceback.py" in compact


def test_localize_companion_sites_line_surfaces_distant_same_file_hunks():
    loc = _load_bundle_script(ROOT / "submission", "localize.py")
    top = [
        loc.Sym("pkg.mod.first_fn", "first_fn", "pkg/mod.py", 20, 50, "def first_fn():", "", "", False),
        loc.Sym("pkg.mod.nearby_fn", "nearby_fn", "pkg/mod.py", 60, 80, "def nearby_fn():", "", "", False),
        loc.Sym("pkg.mod.distant_fn", "distant_fn", "pkg/mod.py", 210, 245, "def distant_fn():", "", "", False),
        loc.Sym("pkg.other.other_fn", "other_fn", "pkg/other.py", 300, 320, "def other_fn():", "", "", False),
    ]
    line = loc.companion_sites_line(top, min_gap=100)
    assert line.startswith("COMPANION SITES (>100L from #1):")
    assert "pkg/mod.py:210-245 (distant_fn)" in line
    assert "nearby_fn" not in line
    assert "other_fn" not in line


def test_s52_and_s51_bundles_pass_v17_invariants():
    specs = (
        ("S52", 0.2, 5.0, 2048, 11.25),
        ("S51", 0.7, 6.5, 4096, 14.25),
        ("S53", 0.6, 5.0, 2048, 11.25),
    )
    for tag, exp_temp, exp_time, exp_think, exp_hours in specs:
        bundle = ROOT / "candidates" / tag / "bundle"
        assert bundle.is_dir(), f"Missing bundle for {tag}"
        rep = audit_config.audit(bundle)
        assert rep["warnings"] == [], f"{tag} audit warnings: {rep['warnings']}"
        assert rep["eval"]["max_time_minutes"] == exp_time
        assert rep["eval"]["max_tool_calls"] == 28
        assert rep["eval"]["max_turns"] == 80
        assert rep["eval"]["timeout_seconds"] == 240

        sys_md = (bundle / "prompts" / "system.md").read_text(encoding="utf-8")
        assert len(sys_md) <= 4000
        assert "`" not in sys_md
        assert "Outdated-test rule" in sys_md
        assert "COMPANION SITES" in sys_md
        assert "check_*.py" in sys_md

        loops = loop_engineering.verify_inner_loops(bundle)
        assert loops["all_loops_verified"] is True
        assert loops["v17_horizon_scratch_traceback_recap"] is True

        manifest = json.loads((ROOT / "candidates" / tag / "MANIFEST.json").read_text(encoding="utf-8"))
        assert manifest["worst_case_hours"] == exp_hours
        gc = manifest["official"]["generate_content_config"]
        assert gc["temperature"] == exp_temp
        assert gc["top_p"] == 0.95
        assert gc["thinking_config"]["thinking_budget"] == exp_think
        assert gc["thinking_config"]["include_thoughts"] is True


def test_v17_top10_swarm_5_agents_all_pass():
    rep = swarm_command.run_v17_top10_swarm()
    assert rep["swarm_command_version"] == "v17.0-top10-loop-swarm"
    assert rep["all_agents_verified"] is True
    assert rep["arbiter_verdict"]["ready_for_top100_and_top10"] is True
    assert rep["arbiter_verdict"]["track_a_public_top10"]["tag"] == "S52"
    assert rep["arbiter_verdict"]["track_b_private_top10"]["tag"] == "S51"
    sens = rep["agents"]["agent_5_portfolio"]["empirical_sensitivity_58_tasks"]
    assert set(sens.keys()) == {"p=0.15", "p=0.20", "p=0.24", "p=0.26"}
