import hashlib
import importlib.util
import re
import sys
from pathlib import Path

import pytest

sys.dont_write_bytecode = True

from harness.build_submission import ROOT, BundleError, build_zip, stage, validate_bundle

AGENT = """name: t
model: gemma-4-31b-it-qat-w4a16-ct
instruction: !include prompts/system.md
tools: [run_command, read_file, get_status, submit_patch]
skills: [skills/swe]
generate_content_config: !include configs/sampling.yaml
"""

SAMPLING = """temperature: 0.2
top_p: 0.95
max_output_tokens: 8192
thinking_config: {thinking_budget: 2048, include_thoughts: true}
"""

EVAL = """evaluation:
  max_time_minutes: 5.0
  timeout_seconds: 60
  max_tool_calls: 20
  max_turns: 60
"""


def _load_script(name: str):
    path = ROOT / "submission" / "skills" / "swe" / "scripts" / name
    spec = importlib.util.spec_from_file_location(name[:-3], path)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


def make_bundle(root: Path) -> Path:
    b = root / "bundle"
    (b / "prompts").mkdir(parents=True)
    (b / "configs").mkdir()
    (b / "skills" / "swe").mkdir(parents=True)
    (b / "agent.yaml").write_text(AGENT)
    (b / "prompts" / "system.md").write_text("Fix the issue.\n")
    (b / "configs" / "sampling.yaml").write_text(SAMPLING)
    (b / "eval_config.yaml").write_text(EVAL)
    (b / "skills" / "swe" / "SKILL.md").write_text("---\nname: swe\ndescription: test\n---\n# swe\n")
    return b


def test_valid_bundle_passes(tmp_path):
    info = validate_bundle(make_bundle(tmp_path))
    assert info["models"] == ["gemma-4-31b-it-qat-w4a16-ct"]
    assert info["worst_case_hours"] == 11.25


def test_live_submission_bundles_validate():
    info_main = validate_bundle(ROOT / "submission")
    assert info_main["models"] == ["gemma-4-31b-it-qat-w4a16-ct"]
    assert info_main["eval"]["max_tool_calls"] <= 28
    assert info_main["worst_case_hours"] <= 17.25
    info_e4b = validate_bundle(ROOT / "submission-e4b")
    assert info_e4b["models"] == ["gemma-4-e4b-it-qat-w4a16-ct"]


def test_edit_blank_lines_tier_and_localize_call_graph(tmp_path):
    edit = _load_script("edit.py")
    localize = _load_script("localize.py")

    file_lines = [
        "def compute(x):\n",
        "    if x is None:\n",
        "\n",
        "        return 0\n",
        "    return x + 1\n",
    ]
    search = [
        "    if x is None:\n",
        "        return 0\n",
    ]
    tier, hits = edit.find(file_lines, search)
    assert tier == "blank lines"
    assert len(hits) == 1
    assert hits[0][0] == 1 and hits[0][1] == 4

    # Verify 1-hop call graph boost in localize.py
    src = "def entry_point(a):\n    return _helper_calc(a)\n\ndef _helper_calc(v):\n    return v * 2\n"
    syms = localize.symbols_of("pkg/mod.py", src)
    idx = localize.Index(syms)
    ident, _ = localize.rank_ident(idx, "entry_point")
    calls = localize.rank_call_graph(idx, ident)
    assert "pkg.mod._helper_calc" in calls

    # Verify install_editor copies both edit.py and finalize.py
    ws = tmp_path / "workspace"
    (ws / ".git").mkdir(parents=True)
    msg = localize.install_editor(str(ws))
    assert "EDITOR READY" in msg
    assert (ws / ".git" / "swe" / "edit.py").is_file()
    assert (ws / ".git" / "swe" / "finalize.py").is_file()


def test_stage_copies_files_as_files(tmp_path):
    staged = stage(make_bundle(tmp_path), tmp_path / "staged")
    assert (staged / "agent.yaml").is_file()
    assert (staged / "prompts" / "system.md").is_file()
    assert (staged / "skills" / "swe" / "SKILL.md").is_file()


def test_zip_is_deterministic(tmp_path):
    b = make_bundle(tmp_path)
    a = build_zip(b)
    b2 = make_bundle(tmp_path / "again")
    c = build_zip(b2)
    assert hashlib.sha256(a).hexdigest() == hashlib.sha256(c).hexdigest()


def test_disallowed_extension_rejected(tmp_path):
    b = make_bundle(tmp_path)
    (b / "weights.bin").write_bytes(b"x")
    with pytest.raises(BundleError, match="disallowed extension"):
        validate_bundle(b)


def test_include_escape_rejected(tmp_path):
    b = make_bundle(tmp_path)
    outside = tmp_path / "outside.md"
    outside.write_text("secret")
    (b / "agent.yaml").write_text(AGENT.replace("prompts/system.md", "../outside.md"))
    with pytest.raises(BundleError, match="escapes the bundle"):
        validate_bundle(b)


def test_model_mismatch_rejected(tmp_path):
    b = make_bundle(tmp_path)
    (b / "agent.yaml").write_text(AGENT.replace("gemma-4-31b-it-qat-w4a16-ct", "gpt-4"))
    with pytest.raises(BundleError, match="models must be exactly"):
        validate_bundle(b)


def test_budget_overrun_rejected(tmp_path):
    b = make_bundle(tmp_path)
    (b / "eval_config.yaml").write_text(EVAL.replace("5.0", "30.0").replace("60", "300"))
    with pytest.raises(BundleError, match="worst case"):
        validate_bundle(b)


def test_multiple_root_configs_rejected(tmp_path):
    b = make_bundle(tmp_path)
    (b / "root_agent.yaml").write_text(AGENT)
    with pytest.raises(BundleError, match="exactly one root config"):
        validate_bundle(b)


def test_audit_config_zero_warnings():
    from harness.audit_config import audit
    r_main = audit(ROOT / "submission")
    assert not r_main["warnings"], f"submission warnings: {r_main['warnings']}"
    r_e4b = audit(ROOT / "submission-e4b")
    assert not r_e4b["warnings"], f"submission-e4b warnings: {r_e4b['warnings']}"


def test_empty_patch_task_exclusion():
    from harness.panel import EMPTY_PATCH_TASKS, select, task_ids
    filtered = task_ids("discriminating", exclude_empty_patch=True)
    assert not (set(filtered) & EMPTY_PATCH_TASKS)
    sel = select("discriminating", n=10, seed=0, exclude_empty_patch=True)
    assert not (set(sel) & EMPTY_PATCH_TASKS)


def test_script_install_and_protected_parity():
    loc_src = (ROOT / "submission" / "skills" / "swe" / "scripts" / "localize.py").read_text()
    fin_src = (ROOT / "submission" / "skills" / "swe" / "scripts" / "finalize.py").read_text()
    edit_src = (ROOT / "submission" / "skills" / "swe" / "scripts" / "edit.py").read_text()

    loc_m = re.search(r"def install_editor\(root: str\) -> str:.*?(?=\n# ----|\ndef |\Z)", loc_src, re.DOTALL)
    fin_m = re.search(r"def install_editor\(root: str\) -> str:.*?(?=\ndef |\Z)", fin_src, re.DOTALL)
    assert loc_m and fin_m
    assert loc_m.group(0).strip() == fin_m.group(0).strip(), "install_editor mismatch between localize.py and finalize.py"

    edit_m = re.search(r"PROTECTED\s*=\s*re\.compile\(.*?\)", edit_src, re.DOTALL)
    fin_m_p = re.search(r"PROTECTED\s*=\s*re\.compile\(.*?\)", fin_src, re.DOTALL)
    assert edit_m and fin_m_p
    assert edit_m.group(0) == fin_m_p.group(0), "PROTECTED regex mismatch between edit.py and finalize.py"
