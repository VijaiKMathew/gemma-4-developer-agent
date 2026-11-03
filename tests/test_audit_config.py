from pathlib import Path

from harness.audit_config import audit

AGENT = """name: a
model: gemma-4-31b-it-qat-w4a16-ct
instruction: !include prompts/system.md
tools: [run_command, read_file, get_status, submit_patch]
generate_content_config: !include configs/sampling.yaml
"""


def bundle(root: Path, calls: int, out: int, think: int, thoughts: bool) -> Path:
    b = root / "b"
    (b / "prompts").mkdir(parents=True)
    (b / "configs").mkdir()
    (b / "agent.yaml").write_text(AGENT)
    (b / "prompts" / "system.md").write_text("Fix.\n")
    (b / "configs" / "sampling.yaml").write_text(
        f"temperature: 0.2\ntop_p: 0.95\nmax_output_tokens: {out}\nthinking_config:\n  thinking_budget: {think}\n  include_thoughts: {str(thoughts).lower()}\n"
    )
    (b / "eval_config.yaml").write_text(
        f"evaluation:\n  max_time_minutes: 8.0\n  timeout_seconds: 240\n  max_tool_calls: {calls}\n  max_turns: 80\n"
    )
    return b


def test_reference_regime_has_no_warnings(tmp_path):
    r = audit(bundle(tmp_path, 28, 8192, 4096, True))
    assert r["warnings"] == []


def test_off_regime_is_flagged(tmp_path):
    r = audit(bundle(tmp_path, 10, 1200, 320, False))
    text = " ".join(r["warnings"])
    assert "budget_warning" in text
    assert "max_output_tokens" in text
    assert "include_thoughts" in text
