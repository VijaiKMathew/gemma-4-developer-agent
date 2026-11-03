import hashlib
from pathlib import Path

import pytest

from harness.build_submission import BundleError, build_zip, validate_bundle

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
