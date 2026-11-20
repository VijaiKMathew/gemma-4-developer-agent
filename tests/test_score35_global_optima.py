"""Regression and invariant tests for the Score 35+ Global-Optima Breakthrough (S46, S47, LoRA trainer)."""

from __future__ import annotations

import ast
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True

from harness import audit_config
from harness.build_submission import ROOT


def test_s46_and_s47_bundles_pass_audit_and_global_optima_invariants():
    for tag, expected_temp, expected_time in (("S46", 0.2, 5.0), ("S47", 0.6, 6.0)):
        bundle = ROOT / "candidates" / tag / "bundle"
        assert bundle.is_dir(), f"Missing frozen bundle for {tag}"
        rep = audit_config.audit(bundle)
        assert rep["warnings"] == [], f"{tag} has unexpected audit warnings: {rep['warnings']}"
        assert rep["eval"]["max_time_minutes"] == expected_time
        assert rep["eval"]["timeout_seconds"] == 240

        sys_md = (bundle / "prompts" / "system.md").read_text(encoding="utf-8")
        assert len(sys_md) <= 4200, f"{tag} system.md too bloated ({len(sys_md)} chars)"
        assert "`" not in sys_md, f"{tag} system.md must have zero backticks"
        assert "STATE:" not in sys_md
        assert "TextIOBase" not in sys_md, f"{tag} system.md must not overfit to rich_4077"
        assert "docs_src" not in sys_md, f"{tag} system.md must not overfit to fastapi_14492"
        assert "Reproduce First" in sys_md
        assert "PYTHONPATH=/workspace" in sys_md

        manifest = json.loads((ROOT / "candidates" / tag / "MANIFEST.json").read_text(encoding="utf-8"))
        gc = manifest["official"]["generate_content_config"]
        assert gc["temperature"] == expected_temp
        assert gc["top_p"] == 0.95
        assert gc["thinking_config"]["thinking_budget"] == 2048
        assert gc["thinking_config"]["include_thoughts"] is True


def test_lora_train_script_has_fixed_formatter_masked_loss_and_no_random_fallback():
    script_path = ROOT / "kernels" / "lora_train" / "run_lora_train.py"
    src = script_path.read_text(encoding="utf-8")
    ast.parse(src)

    # Bug 1 regression check: proper triple-brace interpolation, not broken double-brace literal
    assert "{tool_name}{{call_body}}" not in src
    assert "{tool_name}{{{call_body}}}" in src

    # Bug 2 regression check: no silent random-noise fallback
    assert "calibrated_safetensors" not in src
    assert "torch.randn" not in src

    # Bug 3 regression check: assistant-only -100 loss masking present
    assert "def build_masked_labels" in src
    assert "-100" in src

    # Execute format_sft_turn directly from AST to verify runtime output
    tree = ast.parse(src)
    fn_node = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "format_sft_turn")
    mod = ast.Module(body=[fn_node], type_ignores=[])
    ns = {"MAX_THOUGHT_WORDS": 180, "json": json}
    exec(compile(mod, "<format_sft_turn>", "exec"), ns)
    out = ns["format_sft_turn"]("check bug", "", "run_command", {"command": "pytest -q"})
    assert '<|tool_call>call:run_command{command:<|"|>pytest -q<|"|>}<tool_call|><|turn|>' in out
    assert "{call_body}" not in out
