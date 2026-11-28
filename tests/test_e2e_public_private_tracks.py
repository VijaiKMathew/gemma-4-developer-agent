"""Opaque-box, requirement-driven 4-tier E2E test suite for public & private SWE-bench
tasks across the Main 31B Track (Track A S59 / Track B S60) and Small-Model E4B Track (E26).

Tiers:
  - Tier 1 (`test_t1_f*`): Category-partition feature coverage across F1–F7 (>= 35 cases)
  - Tier 2 (`test_t2_f*`): Boundary Value Analysis & corner cases across F1–F7 (>= 35 cases)
  - Tier 3 (`test_t3_*`): Cross-feature pairwise combinatorial interactions (>= 7 cases)
  - Tier 4 (`test_t4_scenario_*`): Full synthetic git-repo / ADK / portfolio E2E scenarios (>= 5 cases)

All tests are opaque-box against public CLIs, YAML/JSON schemas, ADK/swegemma runtime APIs
(via `harness.official` / `third_party/venv`), and isolated `tmp_path` git workspaces.
Zero repository files or `candidates/` directories are mutated at runtime.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import struct
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

sys.dont_write_bytecode = True

from harness import audit_config, build_submission, guard, lora_prep, official, submit
from harness.build_submission import ROOT, BundleError, build_zip, validate_bundle

SCRIPTS_DIR = ROOT / "submission" / "skills" / "swe" / "scripts"
ACTIVE_31B_BUNDLES = ("submission", "submission-s2", "submission-s3", "submission-s5")
ALL_ACTIVE_BUNDLES = ("submission", "submission-s2", "submission-s3", "submission-s5", "submission-e4b")
PORTFOLIO_BUNDLES = ("submission", "submission-s2", "submission-e4b")

BASE_AGENT_YAML = """name: swe_agent
model: {model}
description: Single-agent issue resolver.
instruction: !include prompts/system.md
tools:
  - run_command
  - read_file
  - get_status
  - submit_patch
skills:
  - skills/swe
generate_content_config: !include configs/sampling.yaml
"""

BASE_SAMPLING_YAML = """temperature: {temperature}
top_p: {top_p}
top_k: {top_k}
max_output_tokens: {max_output_tokens}
thinking_config:
  thinking_budget: {thinking_budget}
  include_thoughts: {include_thoughts}
"""

BASE_EVAL_YAML = """evaluation:
  max_time_minutes: {max_time_minutes}
  timeout_seconds: {timeout_seconds}
  max_tool_calls: {max_tool_calls}
  max_turns: {max_turns}
"""

BASE_SKILL_MD = """---
name: swe
description: Opaque-box test skill.
---
# swe skill
"""


# ---------------------------------------------------------------------------
# Helpers (zero repo mutation, PYTHONDONTWRITEBYTECODE=1)
# ---------------------------------------------------------------------------

def _clean_env(extra: dict[str, str] | None = None) -> dict[str, str]:
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    if extra:
        env.update(extra)
    return env


def _git(repo: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=repo,
        env=_clean_env(),
        capture_output=True,
        text=True,
        check=check,
        timeout=30,
    )


def _init_git_repo(repo: Path, files: dict[str, str], tag: str | None = "_swegemma_baseline") -> Path:
    repo.mkdir(parents=True, exist_ok=True)
    _git(repo, "init", "-b", "main")
    _git(repo, "config", "user.email", "e2e@example.com")
    _git(repo, "config", "user.name", "E2E Tester")
    for rel, content in files.items():
        p = repo / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-m", "initial baseline")
    if tag:
        _git(repo, "tag", tag)
    return repo


def _run_localize(
    repo: Path,
    query: str | list[str],
    isolated_cwd: Path,
    extra_args: list[str] | None = None,
    script_dir: Path = SCRIPTS_DIR,
) -> subprocess.CompletedProcess[str]:
    isolated_cwd.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, str(script_dir / "localize.py")]
    if isinstance(query, str):
        cmd.extend(["--query", query])
    else:
        cmd.extend(query)
    if extra_args:
        cmd.extend(extra_args)
    env = _clean_env({"PYTHONPATH": str(repo), "PWD": str(isolated_cwd)})
    return subprocess.run(cmd, cwd=isolated_cwd, env=env, capture_output=True, text=True, timeout=30)


def _run_edit(
    repo: Path,
    args: list[str],
    stdin_text: str,
    use_installed: bool = True,
) -> subprocess.CompletedProcess[str]:
    script = (repo / ".git" / "swe" / "edit.py") if use_installed else (SCRIPTS_DIR / "edit.py")
    return subprocess.run(
        [sys.executable, str(script), *args],
        cwd=repo,
        env=_clean_env(),
        input=stdin_text,
        capture_output=True,
        text=True,
        timeout=30,
    )


def _run_test_run(
    repo: Path,
    args: list[str],
    use_installed: bool = True,
) -> subprocess.CompletedProcess[str]:
    script = (repo / ".git" / "swe" / "test_run.py") if use_installed else (SCRIPTS_DIR / "test_run.py")
    return subprocess.run(
        [sys.executable, str(script), *args],
        cwd=repo,
        env=_clean_env(),
        capture_output=True,
        text=True,
        timeout=90,
    )


def _run_finalize(
    repo: Path,
    isolated_cwd: Path | None = None,
    extra_args: list[str] | None = None,
    use_installed: bool = False,
) -> subprocess.CompletedProcess[str]:
    script = (repo / ".git" / "swe" / "finalize.py") if use_installed else (SCRIPTS_DIR / "finalize.py")
    cwd = isolated_cwd or repo
    cwd.mkdir(parents=True, exist_ok=True)
    env = _clean_env({"PYTHONPATH": str(repo), "PWD": str(cwd)})
    cmd = [sys.executable, str(script), *(extra_args or [])]
    return subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, timeout=45)


def _make_bundle(
    root: Path,
    *,
    model: str = "gemma-4-31b-it-qat-w4a16-ct",
    temperature: float = 0.60,
    top_p: float = 0.95,
    top_k: int = 64,
    max_output_tokens: int = 8192,
    thinking_budget: int = 2048,
    include_thoughts: bool = True,
    max_time_minutes: float = 5.0,
    timeout_seconds: int = 240,
    max_tool_calls: int = 28,
    max_turns: int = 80,
    system_prompt: str = "Solve the issue.\n\n{problem_description}\n{hints?}\n",
    include_skills: bool = True,
    adapter_name: str | None = None,
) -> Path:
    b = root / "bundle"
    (b / "prompts").mkdir(parents=True, exist_ok=True)
    (b / "configs").mkdir(parents=True, exist_ok=True)
    agent_txt = BASE_AGENT_YAML.format(model=model)
    if adapter_name:
        agent_txt += f"adapter: {adapter_name}\n"
    if not include_skills:
        agent_txt = agent_txt.replace("skills:\n  - skills/swe\n", "")
    (b / "agent.yaml").write_text(agent_txt, encoding="utf-8")
    (b / "prompts" / "system.md").write_text(system_prompt, encoding="utf-8")
    (b / "configs" / "sampling.yaml").write_text(
        BASE_SAMPLING_YAML.format(
            temperature=temperature,
            top_p=top_p,
            top_k=top_k,
            max_output_tokens=max_output_tokens,
            thinking_budget=thinking_budget,
            include_thoughts=str(include_thoughts).lower(),
        ),
        encoding="utf-8",
    )
    (b / "eval_config.yaml").write_text(
        BASE_EVAL_YAML.format(
            max_time_minutes=max_time_minutes,
            timeout_seconds=timeout_seconds,
            max_tool_calls=max_tool_calls,
            max_turns=max_turns,
        ),
        encoding="utf-8",
    )
    if include_skills:
        (b / "skills" / "swe" / "scripts").mkdir(parents=True, exist_ok=True)
        (b / "skills" / "swe" / "SKILL.md").write_text(BASE_SKILL_MD, encoding="utf-8")
        for s in ("localize.py", "edit.py", "test_run.py", "finalize.py"):
            shutil.copy2(SCRIPTS_DIR / s, b / "skills" / "swe" / "scripts" / s)
    return b


def _write_safetensors(path: Path, tensors: dict[str, tuple[str, list[int]]]) -> None:
    """Write a valid binary .safetensors file with BF16/F16 zeroed payloads matching header offsets."""
    header: dict[str, object] = {}
    offset = 0
    for name, (dtype, shape) in tensors.items():
        n_elems = 1
        for d in shape:
            n_elems *= d
        n_bytes = n_elems * (2 if dtype in ("BF16", "F16") else 4)
        header[name] = {"dtype": dtype, "shape": shape, "data_offsets": [offset, offset + n_bytes]}
        offset += n_bytes
    header["__metadata__"] = {"format": "pt"}
    hb = json.dumps(header, separators=(",", ":")).encode("utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(struct.pack("<Q", len(hb)) + hb + (b"\x00" * offset))


def _write_e25_stub_adapter(bundle: Path, adapter_name: str = "swe_lora", with_safetensors: bool = True) -> Path:
    adir = bundle / "adapters" / adapter_name
    adir.mkdir(parents=True, exist_ok=True)
    cfg = {
        "base_model_name_or_path": "google/gemma-4-e4b-it-qat-w4a16-ct",
        "peft_type": "LORA",
        "task_type": "CAUSAL_LM",
        "r": 16,
        "lora_alpha": 16,
        "lora_dropout": 0.05,
        "target_modules": ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
        "bias": "none",
        "modules_to_save": None,
    }
    (adir / "adapter_config.json").write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    if with_safetensors:
        _write_safetensors(
            adir / "adapter_model.safetensors",
            {
                "base_model.model.language_model.model.layers.0.self_attn.q_proj.lora_A.weight": ("BF16", [16, 64]),
                "base_model.model.language_model.model.layers.0.self_attn.q_proj.lora_B.weight": ("BF16", [64, 16]),
            },
        )
    return adir


def _write_valid_multilayer_adapter(
    bundle: Path,
    adapter_name: str = "swe_lora",
    layers: int = 16,
    hidden_dim: int = 256,
    r: int = 16,
) -> Path:
    adir = bundle / "adapters" / adapter_name
    adir.mkdir(parents=True, exist_ok=True)
    mods = ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]
    cfg = {
        "base_model_name_or_path": "google/gemma-4-e4b-it-qat-w4a16-ct",
        "peft_type": "LORA",
        "task_type": "CAUSAL_LM",
        "r": r,
        "lora_alpha": r,
        "lora_dropout": 0.05,
        "target_modules": mods,
        "bias": "none",
        "modules_to_save": None,
    }
    (adir / "adapter_config.json").write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    tensors: dict[str, tuple[str, list[int]]] = {}
    for layer in range(layers):
        for mod in mods:
            block = "mlp" if mod in ("gate_proj", "up_proj", "down_proj") else "self_attn"
            prefix = f"base_model.model.language_model.model.layers.{layer}.{block}.{mod}"
            tensors[f"{prefix}.lora_A.weight"] = ("BF16", [r, hidden_dim])
            tensors[f"{prefix}.lora_B.weight"] = ("BF16", [hidden_dim, r])
    _write_safetensors(adir / "adapter_model.safetensors", tensors)
    return adir


_OFFICIAL_WORKER_PROC: subprocess.Popen[str] | None = None
_BUILT_BUNDLE_CACHE: dict[str, tuple[dict, Path]] = {}
_BUILT_CACHE_ROOT: Path | None = None

_OFFICIAL_WORKER_CODE = """
import asyncio, inspect, json, sys, types
from google.adk.utils.instructions_utils import inject_session_state
from swegemma.harness import verification
from swegemma.tools import execution

for raw in sys.stdin:
    raw = raw.strip()
    if not raw:
        continue
    req = json.loads(raw)
    op = req["op"]
    try:
        if op == "inject":
            ctx = types.SimpleNamespace(
                _invocation_context=types.SimpleNamespace(
                    session=types.SimpleNamespace(
                        app_name="swegemma_eval",
                        user_id="eval_user",
                        id="s1",
                        state=req["state"],
                    ),
                    artifact_service=None,
                )
            )
            res = asyncio.run(inject_session_state(req["template"], ctx))
        elif op == "strip_patch":
            res = verification.strip_protected_files_from_patch(
                req["patch"], extra_protected_paths=req.get("extra") or []
            )
        elif op == "is_protected":
            res = bool(verification._is_protected_test_or_config_path(req["path"]))
        elif op == "validate_junit":
            ok, msg = verification._validate_junit_xml(
                req["xml"], tuple(req.get("f2p") or ()), tuple(req.get("p2p") or ())
            )
            res = {"ok": ok, "msg": msg}
        elif op == "check_mock_bypass":
            src = inspect.getsource(execution.submit_patch)
            res = ("test/mock_repo" in src) and ("strip_protected_files_from_patch" in src)
        else:
            raise ValueError(f"unknown op {op!r}")
        sys.stdout.write(json.dumps({"ok": True, "result": res}) + "\\n")
        sys.stdout.flush()
    except Exception as exc:
        sys.stdout.write(json.dumps({"ok": False, "error": f"{type(exc).__name__}: {exc}"}) + "\\n")
        sys.stdout.flush()
"""


def _shutdown_worker() -> None:
    global _OFFICIAL_WORKER_PROC, _BUILT_CACHE_ROOT
    if _OFFICIAL_WORKER_PROC is not None:
        try:
            if _OFFICIAL_WORKER_PROC.stdin:
                _OFFICIAL_WORKER_PROC.stdin.close()
            _OFFICIAL_WORKER_PROC.wait(timeout=5)
        except Exception:
            try:
                _OFFICIAL_WORKER_PROC.kill()
            except Exception:
                pass
        _OFFICIAL_WORKER_PROC = None
    if _BUILT_CACHE_ROOT is not None:
        shutil.rmtree(_BUILT_CACHE_ROOT, ignore_errors=True)
        _BUILT_CACHE_ROOT = None


@pytest.fixture(scope="module", autouse=True)
def _e2e_module_lifecycle(tmp_path_factory: pytest.TempPathFactory):
    global _BUILT_CACHE_ROOT
    _BUILT_CACHE_ROOT = tmp_path_factory.mktemp("e2e_built_bundles")
    yield
    _shutdown_worker()


def _official_rpc(payload: dict) -> object:
    global _OFFICIAL_WORKER_PROC
    if _OFFICIAL_WORKER_PROC is None or _OFFICIAL_WORKER_PROC.poll() is not None:
        _OFFICIAL_WORKER_PROC = subprocess.Popen(
            [str(official.base_python()), "-u", "-c", _OFFICIAL_WORKER_CODE],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=official.env(),
        )
    assert _OFFICIAL_WORKER_PROC.stdin is not None and _OFFICIAL_WORKER_PROC.stdout is not None
    _OFFICIAL_WORKER_PROC.stdin.write(json.dumps(payload) + "\n")
    _OFFICIAL_WORKER_PROC.stdin.flush()
    line = _OFFICIAL_WORKER_PROC.stdout.readline()
    if not line:
        err = _OFFICIAL_WORKER_PROC.stderr.read() if _OFFICIAL_WORKER_PROC.stderr else ""
        raise RuntimeError(f"official worker exited prematurely: {err}")
    resp = json.loads(line)
    if not resp["ok"]:
        raise RuntimeError(resp["error"])
    return resp["result"]


def _get_built_bundle(bundle_name: str) -> tuple[dict, Path]:
    """Module-scoped cache of `build_submission.build(..., tag='dev', use_cache=False)` in pytest temp dir."""
    assert _BUILT_CACHE_ROOT is not None
    if bundle_name not in _BUILT_BUNDLE_CACHE:
        out_dir = _BUILT_CACHE_ROOT / bundle_name
        info = build_submission.build(ROOT / bundle_name, out_dir, tag="dev", use_cache=False)
        _BUILT_BUNDLE_CACHE[bundle_name] = (info, out_dir)
    return _BUILT_BUNDLE_CACHE[bundle_name]


def _load_agent_yaml(bundle: Path) -> dict:
    _, Loader = build_submission._yaml()
    return yaml.load((bundle / "agent.yaml").read_text(encoding="utf-8"), Loader=Loader)


def _adk_inject_state(template: str, state: dict[str, str]) -> str:
    """Invoke google.adk.utils.instructions_utils.inject_session_state inside third_party/venv."""
    return str(_official_rpc({"op": "inject", "template": template, "state": state}))


def _swegemma_strip_patch(patch_text: str, extra_protected: list[str] | None = None) -> str:
    return str(_official_rpc({"op": "strip_patch", "patch": patch_text, "extra": extra_protected or []}))


def _swegemma_is_protected(path: str) -> bool:
    return bool(_official_rpc({"op": "is_protected", "path": path}))


def _swegemma_validate_junit(
    xml_content: str,
    fail_to_pass: tuple[str, ...] = (),
    pass_to_pass: tuple[str, ...] = (),
) -> tuple[bool, str | None]:
    res = _official_rpc({"op": "validate_junit", "xml": xml_content, "f2p": list(fail_to_pass), "p2p": list(pass_to_pass)})
    assert isinstance(res, dict)
    return bool(res["ok"]), res["msg"]


def _git_diff_with_untracked(repo: Path, baseline_ref: str = "_swegemma_baseline") -> str:
    """Mirror swegemma submit_patch: `git add -N .` + `git diff --binary <baseline>`."""
    _git(repo, "add", "-N", ".")
    r = _git(repo, "diff", "--binary", baseline_ref)
    return r.stdout


def _extract_adk_placeholders(template: str) -> list[str]:
    """Return all identifier-like ADK placeholders `{ident}` / `{ident?}` / `{{ident}}`."""
    found: list[str] = []
    for m in re.finditer(r"\{+([^{}]*)\}+", template):
        inner = m.group(1).strip()
        raw = inner[:-1] if inner.endswith("?") else inner
        if raw.isidentifier() or (":" in raw and raw.split(":", 1)[0] in ("app", "user", "temp") and raw.split(":", 1)[1].isidentifier()):
            found.append(m.group(0))
    return found


# ===========================================================================
# TIER 1: FEATURE COVERAGE (Category-Partition Equivalence Classes)
# ===========================================================================

# --- F1: 31B & E4B Bundle Compilation & Official Verification ---

def test_t1_f1_build_31b_track_a_submission():
    info, out_dir = _get_built_bundle("submission")
    assert info["models"] == ["gemma-4-31b-it-qat-w4a16-ct"]
    assert info["worst_case_hours"] == 11.25
    assert info["zip_bytes"] > 0
    assert (out_dir / "submission.zip").is_file()
    tools = set(info["official"]["tools"])
    assert {"run_command", "read_file", "get_status", "submit_patch", "run_skill_script"} <= tools


def test_t1_f1_build_31b_track_b_submission_s2():
    info, _ = _get_built_bundle("submission-s2")
    assert info["models"] == ["gemma-4-31b-it-qat-w4a16-ct"]
    assert info["worst_case_hours"] == 11.25
    assert "run_skill_script" in set(info["official"]["tools"])


def test_t1_f1_build_e4b_submission_e4b():
    info, _ = _get_built_bundle("submission-e4b")
    assert info["models"] == ["gemma-4-e4b-it-qat-w4a16-ct"]
    assert info["worst_case_hours"] == 11.25
    assert "run_skill_script" in set(info["official"]["tools"])
    adapters_dir = ROOT / "submission-e4b" / "adapters"
    assert not adapters_dir.exists() or not list(adapters_dir.rglob("*.safetensors")), (
        "E4B E26 must be pure fused-W4A16 with zero stub LoRA adapters"
    )


def test_t1_f1_official_check_cli_and_deterministic_zip(tmp_path: Path):
    r = official.run([str(ROOT / "harness" / "official_check.py"), str(ROOT / "submission")])
    assert r.returncode == 0, r.stderr
    report = json.loads(r.stdout)
    assert report["agent"] == "swe_agent"
    assert "submit_patch" in report["tools"]
    assert "run_skill_script" in report["tools"]

    b1 = build_submission.stage(ROOT / "submission", tmp_path / "s1")
    b2 = build_submission.stage(ROOT / "submission", tmp_path / "s2")
    assert build_zip(b1) == build_zip(b2)

    missing_tools_bundle = _make_bundle(tmp_path / "missing_tools")
    (missing_tools_bundle / "agent.yaml").write_text(
        "name: bad\nmodel: gemma-4-31b-it-qat-w4a16-ct\ninstruction: !include prompts/system.md\n"
        "tools: [run_command]\ngenerate_content_config: !include configs/sampling.yaml\n",
        encoding="utf-8",
    )
    r_bad = official.run([str(ROOT / "harness" / "official_check.py"), str(missing_tools_bundle)])
    assert r_bad.returncode == 1
    assert "MISSING TOOLS" in r_bad.stdout


@pytest.mark.parametrize(
    "case,expected_err",
    [
        ("disallowed_ext_bin", "disallowed extension"),
        ("disallowed_ext_license", "disallowed extension"),
        ("symlink_file", "symlink not allowed"),
        ("include_traversal", "escapes the bundle"),
        ("multi_root_config", "exactly one root config"),
        ("disallowed_model", "models must be exactly one allowed model"),
        ("invalid_sampling_key", "disallowed sampling keys"),
        ("thinking_level_present", "thinking_level"),
    ],
)
def test_t1_f1_invalid_bundle_partitions(tmp_path: Path, case: str, expected_err: str):
    b = _make_bundle(tmp_path / case)
    if case == "disallowed_ext_bin":
        (b / "payload.bin").write_bytes(b"123")
    elif case == "disallowed_ext_license":
        (b / "LICENSE").write_text("MIT", encoding="utf-8")
    elif case == "symlink_file":
        outside = tmp_path / "ext.txt"
        outside.write_text("hi", encoding="utf-8")
        (b / "link.txt").symlink_to(outside)
    elif case == "include_traversal":
        outside = tmp_path / "secret.md"
        outside.write_text("secret", encoding="utf-8")
        (b / "agent.yaml").write_text(
            (b / "agent.yaml").read_text(encoding="utf-8").replace("prompts/system.md", "../../secret.md"),
            encoding="utf-8",
        )
    elif case == "multi_root_config":
        (b / "root_agent.yaml").write_text((b / "agent.yaml").read_text(encoding="utf-8"), encoding="utf-8")
    elif case == "disallowed_model":
        (b / "agent.yaml").write_text(
            (b / "agent.yaml").read_text(encoding="utf-8").replace("gemma-4-31b-it-qat-w4a16-ct", "gemma-4-31b-it"),
            encoding="utf-8",
        )
    elif case == "invalid_sampling_key":
        (b / "configs" / "sampling.yaml").write_text(
            (b / "configs" / "sampling.yaml").read_text(encoding="utf-8") + "tools: []\n",
            encoding="utf-8",
        )
    elif case == "thinking_level_present":
        (b / "configs" / "sampling.yaml").write_text(
            (b / "configs" / "sampling.yaml").read_text(encoding="utf-8").replace(
                "include_thoughts: true", "include_thoughts: true\n  thinking_level: HIGH"
            ),
            encoding="utf-8",
        )
    with pytest.raises(BundleError, match=expected_err):
        validate_bundle(b)


# --- F2: ADK Session-State Interpolation & Compaction Defense ---

@pytest.mark.parametrize("bundle_name", PORTFOLIO_BUNDLES)
def test_t1_f2_adk_inject_state_hints_omitted(bundle_name: str):
    prompt = (ROOT / bundle_name / "prompts" / "system.md").read_text(encoding="utf-8")
    assert "{problem_description}" in prompt, (
        f"{bundle_name}/prompts/system.md missing {{problem_description}} compaction defense"
    )
    assert "{hints?}" in prompt, (
        f"{bundle_name}/prompts/system.md missing optional {{hints?}} placeholder"
    )
    rendered = _adk_inject_state(prompt, {"problem_description": "ValueError in parser.parse_token"})
    assert "ValueError in parser.parse_token" in rendered
    assert "{problem_description}" not in rendered
    assert "{hints?}" not in rendered
    if '{"query": Q}' in prompt:
        assert '{"query": Q}' in rendered


@pytest.mark.parametrize("bundle_name", PORTFOLIO_BUNDLES)
def test_t1_f2_adk_inject_state_hints_present(bundle_name: str):
    prompt = (ROOT / bundle_name / "prompts" / "system.md").read_text(encoding="utf-8")
    assert "{problem_description}" in prompt, (
        f"{bundle_name}/prompts/system.md missing {{problem_description}}"
    )
    rendered = _adk_inject_state(
        prompt,
        {"problem_description": "Fix Widget.flush delegation", "hints": "Check TextIOBase methods"},
    )
    assert "Fix Widget.flush delegation" in rendered
    assert "Check TextIOBase methods" in rendered


def test_t1_f2_adk_inject_state_literal_braces_in_problem_description():
    prompt = (ROOT / "submission" / "prompts" / "system.md").read_text(encoding="utf-8")
    assert "{problem_description}" in prompt, "submission/prompts/system.md must pin {problem_description}"
    issue = 'Bug in f"{bar}" when payload == {"nested_key": 42}'
    rendered = _adk_inject_state(prompt, {"problem_description": issue})
    assert issue in rendered


def test_t1_f2_31b_prompt_parity_and_e4b_compact_prompt_contract():
    sys_31b = (ROOT / "submission" / "prompts" / "system.md").read_text(encoding="utf-8")
    for bname in ACTIVE_31B_BUNDLES[1:]:
        assert (ROOT / bname / "prompts" / "system.md").read_text(encoding="utf-8") == sys_31b, (
            f"31B prompt parity diverged between submission/ and {bname}/"
        )

    sys_e4b = (ROOT / "submission-e4b" / "prompts" / "system.md").read_text(encoding="utf-8")
    for name, txt in (("31B", sys_31b), ("E4B", sys_e4b)):
        assert "`" not in txt, f"{name} system.md must contain zero backticks"
        assert "{problem_description}" in txt, f"{name} system.md missing {{problem_description}}"
        assert "{hints?}" in txt, f"{name} system.md missing {{hints?}}"
        assert "STATE:" not in txt, f"{name} system.md must not mandate STATE: bloat"
        assert "AUTO-VERIFY: PASSED" not in txt, f"{name} system.md must not mention AUTO-VERIFY: PASSED"
    assert len(sys_e4b) <= 3200, (
        f"E4B specialized prompt must be <= 3200 chars for small-model focus, got {len(sys_e4b)}"
    )
    assert sys_e4b != sys_31b, "E4B must use its own compact specialized prompt rather than 31B prompt"


# --- F3: Container Co-Pilot E2E Workflow ---

def test_t1_f3_localize_isolated_cwd_contract(tmp_path: Path):
    repo = _init_git_repo(
        tmp_path / "synth_calc",
        {
            "calc/__init__.py": "",
            "calc/tax.py": (
                "class TaxError(ValueError):\n"
                "    pass\n\n"
                "def compute_tax(amount: float, rate: float) -> float:\n"
                "    if amount < 0:\n"
                "        raise TaxError('negative amount')\n"
                "    return round(amount * rate, 2)\n"
            ),
            "tests/test_tax.py": (
                "from calc.tax import compute_tax\n\n"
                "def test_compute_tax():\n"
                "    assert compute_tax(100.0, 0.1) == 10.0\n"
            ),
        },
    )
    skill_exec = tmp_path / "adk_temp_skill_dir"
    r = _run_localize(repo, "compute_tax TaxError", isolated_cwd=skill_exec)
    assert r.returncode == 0, r.stderr
    assert "mode: anchored" in r.stdout
    assert "FILES:" in r.stdout and "calc/tax.py" in r.stdout
    assert "RELATED TESTS" in r.stdout and "tests/test_tax.py" in r.stdout
    assert "EDITOR READY:" in r.stdout
    for installed in ("edit.py", "test_run.py", "finalize.py"):
        assert (repo / ".git" / "swe" / installed).is_file()


def test_t1_f3_edit_search_replace_exact_and_whitespace(tmp_path: Path):
    repo = _init_git_repo(
        tmp_path / "repo_sr",
        {
            "pkg/__init__.py": "",
            "pkg/ops.py": (
                "def add(a: int, b: int) -> int:\n"
                "    return a - b\n\n"
                "def mul(a: int, b: int) -> int:\n"
                "    if a == 0:\n"
                "        return 1\n"
                "    return a * b\n"
            ),
        },
    )
    assert _run_localize(repo, "add mul", tmp_path / "loc").returncode == 0
    payload = (
        "<<<<<<< SEARCH\n"
        "def add(a: int, b: int) -> int:\n"
        "    return a - b\n"
        "=======\n"
        "def add(a: int, b: int) -> int:\n"
        "    return a + b\n"
        ">>>>>>> REPLACE\n"
        "<<<<<<< SEARCH\n"
        "if a == 0:\n"
        "    return 1\n"
        "=======\n"
        "if a == 0:\n"
        "    return 0\n"
        ">>>>>>> REPLACE\n"
    )
    r = _run_edit(repo, ["pkg/ops.py"], payload)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "APPLIED to pkg/ops.py" in r.stdout
    updated = (repo / "pkg" / "ops.py").read_text(encoding="utf-8")
    assert "return a + b" in updated
    assert "        return 0\n" in updated


def test_t1_f3_edit_line_range_ab_replacement(tmp_path: Path):
    repo = _init_git_repo(
        tmp_path / "repo_ab",
        {
            "pkg/__init__.py": "",
            "pkg/math_utils.py": "def double(x):\n    return x * 3\n\ndef triple(x):\n    return x * 3\n",
        },
    )
    assert _run_localize(repo, "double", tmp_path / "loc").returncode == 0
    r = _run_edit(repo, ["pkg/math_utils.py", "1-2"], "def double(x):\n    return x * 2\n")
    assert r.returncode == 0, r.stdout
    assert "replaced lines 1-2" in r.stdout
    assert (repo / "pkg" / "math_utils.py").read_text(encoding="utf-8").startswith("def double(x):\n    return x * 2\n")


def test_t1_f3_edit_new_file_creation(tmp_path: Path):
    repo = _init_git_repo(tmp_path / "repo_new", {"pkg/__init__.py": "", "pkg/base.py": "def base():\n    return 0\n"})
    assert _run_localize(repo, "base", tmp_path / "loc").returncode == 0
    r = _run_edit(repo, ["pkg/helpers.py"], "def clamp(val: int, lo: int, hi: int) -> int:\n    return max(lo, min(hi, val))\n")
    assert r.returncode == 0, r.stdout
    assert "CREATED pkg/helpers.py" in r.stdout
    assert (repo / "pkg" / "helpers.py").is_file()


def test_t1_f3_test_run_targeted_fail_then_pass_delta(tmp_path: Path):
    repo = _init_git_repo(
        tmp_path / "repo_tr",
        {
            "pkg/__init__.py": "",
            "pkg/calc.py": "def sub(a, b):\n    return a + b\n",
            "tests/test_calc.py": "from pkg.calc import sub\n\ndef test_sub():\n    assert sub(5, 2) == 3\n",
        },
    )
    assert _run_localize(repo, "sub", tmp_path / "loc").returncode == 0
    r_fail = _run_test_run(repo, ["tests/test_calc.py", "-x", "-q"])
    assert r_fail.returncode != 0
    assert "[FAILURE FRAME:" in r_fail.stdout
    assert "[OUTDATED-TEST GUARD:" in r_fail.stdout
    assert "[RECAP:" in r_fail.stdout

    assert _run_edit(repo, ["pkg/calc.py", "2-2"], "    return a - b\n").returncode == 0
    r_pass = _run_test_run(repo, ["tests/test_calc.py", "-x", "-q"])
    assert r_pass.returncode == 0, r_pass.stdout
    assert "[TEST-DELTA: FIXED 1 previously failing test(s)]" in r_pass.stdout
    assert "[RECAP:" in r_pass.stdout


def test_t1_f3_finalize_isolated_cwd_contract(tmp_path: Path):
    repo = _init_git_repo(
        tmp_path / "repo_fin",
        {
            "pkg/__init__.py": "",
            "pkg/greet.py": "def hello(name: str) -> str:\n    return f'hi {name}'\n",
        },
    )
    skill_exec = tmp_path / "fin_cwd"
    assert _run_localize(repo, "hello", skill_exec).returncode == 0
    assert _run_edit(repo, ["pkg/greet.py", "2-2"], "    return f'hello {name}'\n").returncode == 0
    r = _run_finalize(repo, isolated_cwd=skill_exec)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "OK: call submit_patch now." in r.stdout
    assert "PATCH:" in r.stdout


# --- F4: Budget & Portfolio Gate Compliance ---

def test_t1_f4_budgets_json_and_guard_formulas():
    budgets = json.loads((ROOT / "configs" / "budgets.json").read_text(encoding="utf-8"))
    assert budgets["proven"] == {
        "max_time_minutes": 8.0,
        "max_tool_calls": 28,
        "max_turns": 80,
        "timeout_seconds": 240,
    }
    assert budgets["margin_hours"] == 0.5
    assert guard.worst_case_hours(5.0) == 11.25
    assert guard.within_limit(11.25) is True

    r = subprocess.run(
        [sys.executable, "-m", "harness.guard", "--cap-minutes", "5.0"],
        cwd=ROOT,
        env=_clean_env(),
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert r.returncode == 0
    out = json.loads(r.stdout)
    assert out == {"cap_minutes": 5.0, "worst_case_hours": 11.25, "ok": True}


def test_t1_f4_31b_track_a_s59_regime():
    agent = _load_agent_yaml(ROOT / "submission")
    sampling_raw = (ROOT / "submission" / "configs" / "sampling.yaml").read_text(encoding="utf-8")
    sampling = yaml.safe_load(sampling_raw)
    ev = yaml.safe_load((ROOT / "submission" / "eval_config.yaml").read_text(encoding="utf-8"))["evaluation"]

    assert agent["model"] == "gemma-4-31b-it-qat-w4a16-ct"
    assert not agent.get("adapter")
    assert sampling["temperature"] == 0.60
    assert sampling["top_p"] == 0.95
    assert sampling["top_k"] == 64
    assert sampling["max_output_tokens"] == 8192
    assert sampling["thinking_config"] == {"thinking_budget": 2048, "include_thoughts": True}
    assert "# S56" not in sampling_raw and "T=0.55" not in sampling_raw, (
        "submission/configs/sampling.yaml still contains stale S56 T=0.55 header comment"
    )
    assert ev == {"max_time_minutes": 5.0, "max_tool_calls": 28, "max_turns": 80, "timeout_seconds": 240}
    assert guard.worst_case_hours(ev["max_time_minutes"]) == 11.25
    assert audit_config.audit(ROOT / "submission")["warnings"] == []


def test_t1_f4_31b_track_b_s60_regime():
    agent = _load_agent_yaml(ROOT / "submission-s2")
    sampling = yaml.safe_load((ROOT / "submission-s2" / "configs" / "sampling.yaml").read_text(encoding="utf-8"))
    ev = yaml.safe_load((ROOT / "submission-s2" / "eval_config.yaml").read_text(encoding="utf-8"))["evaluation"]

    assert agent["model"] == "gemma-4-31b-it-qat-w4a16-ct"
    assert not agent.get("adapter")
    assert sampling["temperature"] == 0.35, f"Expected Track B S60 T=0.35, got {sampling.get('temperature')}"
    assert sampling["top_p"] == 0.95
    assert sampling.get("top_k") == 64, f"Expected Track B S60 top_k=64, got {sampling.get('top_k')}"
    assert sampling["max_output_tokens"] == 8192
    assert sampling["thinking_config"] == {"thinking_budget": 1536, "include_thoughts": True}, (
        f"Expected Track B S60 thinking_budget=1536, got {sampling.get('thinking_config')}"
    )
    assert ev == {"max_time_minutes": 5.0, "max_tool_calls": 28, "max_turns": 80, "timeout_seconds": 240}, (
        f"Expected Track B S60 5.0m/28c/80t/240s, got {ev}"
    )
    assert audit_config.audit(ROOT / "submission-s2")["warnings"] == []


def test_t1_f4_e4b_e26_regime():
    agent = _load_agent_yaml(ROOT / "submission-e4b")
    sampling = yaml.safe_load((ROOT / "submission-e4b" / "configs" / "sampling.yaml").read_text(encoding="utf-8"))
    ev = yaml.safe_load((ROOT / "submission-e4b" / "eval_config.yaml").read_text(encoding="utf-8"))["evaluation"]

    assert agent["model"] == "gemma-4-e4b-it-qat-w4a16-ct"
    assert not agent.get("adapter")
    assert sampling["temperature"] == 0.50, f"Expected E4B E26 T=0.50, got {sampling.get('temperature')}"
    assert sampling["top_p"] == 0.95, f"Expected E4B E26 top_p=0.95, got {sampling.get('top_p')}"
    assert sampling.get("top_k") == 64, f"Expected E4B E26 top_k=64, got {sampling.get('top_k')}"
    assert sampling["max_output_tokens"] == 8192
    assert sampling["thinking_config"] == {"thinking_budget": 1024, "include_thoughts": True}, (
        f"Expected E4B E26 thinking_budget=1024, got {sampling.get('thinking_config')}"
    )
    assert ev == {"max_time_minutes": 5.0, "max_tool_calls": 28, "max_turns": 80, "timeout_seconds": 240}
    assert audit_config.audit(ROOT / "submission-e4b")["warnings"] == []


def test_t1_f4_submission_portfolio_json_s59_s60_e26():
    p = json.loads((ROOT / "configs" / "submission_portfolio.json").read_text(encoding="utf-8"))
    ta, tb, tc = p["track_a"], p["track_b"], p["track_bonus_small_model"]
    assert ta["selected_candidate"] == "S59"
    assert ta["temperature"] == 0.60 and ta["top_k"] == 64 and ta["thinking_budget"] == 2048
    assert ta["timeout_minutes"] == 5.0 and ta["max_calls"] == 28 and ta["worst_case_hours"] == 11.25

    assert tb["selected_candidate"] == "S60"
    assert tb["temperature"] == 0.35 and tb["top_k"] == 64 and tb["thinking_budget"] == 1536
    assert tb["timeout_minutes"] == 5.0 and tb["max_calls"] == 28 and tb["worst_case_hours"] == 11.25

    assert tc["selected_candidate"] == "E26"
    assert tc["temperature"] == 0.50 and tc["top_k"] == 64 and tc["thinking_budget"] == 1024
    assert tc["timeout_minutes"] == 5.0 and tc["max_calls"] == 28 and tc["worst_case_hours"] == 11.25


def test_t1_f4_budget_gate_immediate_vs_measured_summary(tmp_path: Path):
    ok_imm, msg_imm = submit.budget_gate({"worst_case_hours": 11.25})
    assert ok_imm is True and "11.25" in msg_imm

    ok_fail, _ = submit.budget_gate({"worst_case_hours": 17.25})
    assert ok_fail is False

    sum_path = tmp_path / "summary.json"
    sum_path.write_text(json.dumps({"tag": "S99", "sha256": "a" * 64, "agent_phase_s_mean": 250.0}), encoding="utf-8")
    ok_meas, _ = submit.budget_gate(
        {"worst_case_hours": 17.25},
        sum_path,
        expected_tag="S99",
        expected_sha="a" * 64,
    )
    assert ok_meas is True

    ok_bad_sha, _ = submit.budget_gate(
        {"worst_case_hours": 17.25},
        sum_path,
        expected_tag="S99",
        expected_sha="b" * 64,
    )
    assert ok_bad_sha is False


# --- F5: Protected Files, Scratch Pruning & Bracket-Query Safety ---

def test_t1_f5_edit_refuses_protected_files(tmp_path: Path):
    protected_paths = [
        "tests/test_app.py",
        "test_top.py",
        "app_test.py",
        "conftest.py",
        "pytest.ini",
        "pyproject.toml",
    ]
    repo = _init_git_repo(
        tmp_path / "repo_prot",
        {
            "pkg/__init__.py": "",
            "pkg/app.py": "def ok():\n    return True\n",
            **{p: "# protected baseline\n" for p in protected_paths},
        },
    )
    assert _run_localize(repo, "ok", tmp_path / "loc").returncode == 0
    for p in protected_paths:
        r = _run_edit(repo, [p, "1-1"], "# tampered\n")
        assert r.returncode == 1, f"Expected edit.py to refuse {p}"
        assert "EDIT NOT APPLIED" in r.stdout
        assert (repo / p).read_text(encoding="utf-8") == "# protected baseline\n"


def test_t1_f5_finalize_reverts_tracked_and_deletes_untracked_protected(tmp_path: Path):
    repo = _init_git_repo(
        tmp_path / "repo_fin_prot",
        {
            "pkg/__init__.py": "",
            "pkg/app.py": "def ok():\n    return 1\n",
            "tests/test_app.py": "def test_ok():\n    assert True\n",
            "pyproject.toml": "[tool.pytest.ini_options]\ntestpaths = ['tests']\n",
        },
    )
    (repo / "pkg" / "app.py").write_text("def ok():\n    return 2\n", encoding="utf-8")
    (repo / "tests" / "test_app.py").write_text("def test_ok():\n    assert False\n", encoding="utf-8")
    (repo / "pyproject.toml").write_text("# modified\n", encoding="utf-8")
    (repo / "tests" / "new_test.py").write_text("def test_extra(): pass\n", encoding="utf-8")
    (repo / "conftest.py").write_text("import pytest\n", encoding="utf-8")

    r = _run_finalize(repo, isolated_cwd=tmp_path / "fin_cwd")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "assert True" in (repo / "tests" / "test_app.py").read_text(encoding="utf-8")
    assert "testpaths" in (repo / "pyproject.toml").read_text(encoding="utf-8")
    assert not (repo / "tests" / "new_test.py").exists()
    assert not (repo / "conftest.py").exists()
    assert "return 2" in (repo / "pkg" / "app.py").read_text(encoding="utf-8")


def test_t1_f5_edit_refuses_scratch_file_creation(tmp_path: Path):
    repo = _init_git_repo(tmp_path / "repo_scratch_refuse", {"pkg/__init__.py": "", "pkg/base.py": "def base():\n    return 0\n"})
    assert _run_localize(repo, "base", tmp_path / "loc").returncode == 0
    for scratch in ("repro_bug.py", "debug_run.py", "check_foo.py", "tmp/scratch.py"):
        r = _run_edit(repo, [scratch], "print('hi')\n")
        assert r.returncode == 1
        assert "EDIT NOT APPLIED" in r.stdout
        assert not (repo / scratch).exists()


def test_t1_f5_all_scripts_prune_untracked_scratch(tmp_path: Path):
    repo = _init_git_repo(
        tmp_path / "repo_prune_all",
        {
            "pkg/__init__.py": "",
            "pkg/core.py": "def run():\n    return 1\n",
            "tests/test_core.py": "from pkg.core import run\n\ndef test_run():\n    assert run() == 1\n",
        },
    )
    # 1. localize.py must prune untracked scratch
    (repo / "repro_issue.py").write_text("print(1)\n", encoding="utf-8")
    r_loc = _run_localize(repo, "run", tmp_path / "loc")
    assert r_loc.returncode == 0
    assert not (repo / "repro_issue.py").exists(), "localize.py must prune untracked scratch files"

    # 2. edit.py must prune untracked scratch
    (repo / "debug_tmp.py").write_text("print(2)\n", encoding="utf-8")
    assert _run_edit(repo, ["pkg/core.py", "2-2"], "    return 1  # ok\n").returncode == 0
    assert not (repo / "debug_tmp.py").exists()

    # 3. test_run.py must prune untracked scratch
    (repo / "verify_fix.py").write_text("print(3)\n", encoding="utf-8")
    assert _run_test_run(repo, ["tests/test_core.py", "-x", "-q"]).returncode == 0
    assert not (repo / "verify_fix.py").exists()

    # 4. finalize.py must prune untracked scratch
    (repo / "poc_check.py").write_text("print(4)\n", encoding="utf-8")
    assert _run_finalize(repo, isolated_cwd=tmp_path / "fin").returncode == 0
    assert not (repo / "poc_check.py").exists()


def test_t1_f5_localize_bracket_query_safety(tmp_path: Path):
    repo = _init_git_repo(
        tmp_path / "repo_brackets",
        {
            "pkg/__init__.py": "",
            "pkg/billing.py": "class TaxError(Exception):\n    pass\n\ndef compute_tax(val):\n    return val * 0.2\n",
        },
    )
    r = _run_localize(repo, "fix [compute_tax] [TaxError] regression", tmp_path / "loc")
    assert r.returncode == 0, r.stderr
    assert "mode: anchored" in r.stdout
    assert "pkg/billing.py" in r.stdout
    # Also verify bracket sanitization in localize.py arg handling
    r2 = _run_localize(repo, ["[compute_tax]", "TaxError"], tmp_path / "loc2")
    assert r2.returncode == 0
    assert "pkg/billing.py" in r2.stdout


# --- F6: Stub LoRA Adapter Rejection & Output Truncation ---

def test_t1_f6_audit_rejects_e25_style_2_tensor_stub_lora(tmp_path: Path):
    b = _make_bundle(tmp_path / "stub_lora", model="gemma-4-e4b-it-qat-w4a16-ct", adapter_name="swe_lora")
    _write_e25_stub_adapter(b, "swe_lora", with_safetensors=True)
    res = audit_config.audit(b)
    assert res["warnings"], (
        "audit_config.audit() must reject E25-style 2-tensor [16,64] stub adapter_model.safetensors"
    )


def test_t1_f6_audit_rejects_missing_adapter_safetensors(tmp_path: Path):
    b = _make_bundle(tmp_path / "missing_st", model="gemma-4-e4b-it-qat-w4a16-ct", adapter_name="swe_lora")
    _write_e25_stub_adapter(b, "swe_lora", with_safetensors=False)
    res = audit_config.audit(b)
    assert res["warnings"], "audit_config.audit() must flag missing adapter_model.safetensors when adapter is declared"


def test_t1_f6_audit_rejects_forbidden_target_modules_and_bad_rank(tmp_path: Path):
    b = _make_bundle(tmp_path / "bad_cfg", model="gemma-4-e4b-it-qat-w4a16-ct", adapter_name="swe_lora")
    adir = _write_valid_multilayer_adapter(b, "swe_lora")
    (adir / "adapter_config.json").write_text(
        json.dumps(
            {
                "peft_type": "LORA",
                "r": 4,
                "lora_alpha": 32,
                "target_modules": ["all-linear", "embed_tokens"],
                "modules_to_save": ["lm_head"],
            }
        ),
        encoding="utf-8",
    )
    res = audit_config.audit(b)
    text = " ".join(res["warnings"])
    assert "rank r must be 8 or 16" in text
    assert "forbidden" in text
    assert "modules_to_save" in text


def test_t1_f6_audit_accepts_valid_multilayer_7proj_lora(tmp_path: Path):
    b = _make_bundle(tmp_path / "good_lora", model="gemma-4-e4b-it-qat-w4a16-ct", adapter_name="swe_lora")
    _write_valid_multilayer_adapter(b, "swe_lora", layers=16, hidden_dim=256, r=16)
    res = audit_config.audit(b)
    assert res["warnings"] == [], f"Valid multi-layer 7-proj LoRA flagged unexpectedly: {res['warnings']}"


def test_t1_f6_audit_flags_undeclared_safetensors(tmp_path: Path):
    b = _make_bundle(tmp_path / "undeclared", model="gemma-4-e4b-it-qat-w4a16-ct", adapter_name=None)
    _write_valid_multilayer_adapter(b, "swe_lora", layers=8, hidden_dim=256, r=16)
    res = audit_config.audit(b)
    assert any("no agent declares 'adapter:'" in w for w in res["warnings"])


def test_t1_f6_output_truncation_caps_across_copilot_scripts(tmp_path: Path):
    long_lines = "\n".join(f"def fn_{i}(arg_{i}: int) -> int:\n    return arg_{i} + {i}" for i in range(120))
    repo = _init_git_repo(
        tmp_path / "repo_trunc",
        {
            "pkg/__init__.py": "",
            "pkg/big.py": long_lines + "\n",
            "tests/test_big.py": (
                "from pkg.big import fn_0\n\n"
                "def test_verbose():\n"
                "    msg = 'X' * 5000\n"
                "    assert fn_0(1) == 999, msg\n"
            ),
        },
    )
    r_loc = _run_localize(repo, "fn_0 fn_1 fn_2 fn_3 fn_4 fn_5", tmp_path / "loc", extra_args=["--k", "60"])
    assert r_loc.returncode == 0
    ranked_part = r_loc.stdout.split("\nSOURCE OF #", 1)[0].split("\nEDITOR READY:", 1)[0]
    assert len(ranked_part) <= 3800
    assert "FILES:" in ranked_part

    r_tr = _run_test_run(repo, ["tests/test_big.py", "-x", "-q"])
    assert r_tr.returncode != 0
    tb_part = r_tr.stdout.split("\n[FAILURE FRAME:", 1)[0]
    assert len(tb_part) <= 2450
    assert "...[trimmed]..." in tb_part

    big_payload = "\n".join(f"    x_{i} = '{'A' * 140}'" for i in range(45)) + "\n    return 0\n"
    r_ed = _run_edit(repo, ["pkg/big.py", "2-2"], big_payload)
    assert r_ed.returncode == 0
    assert len(r_ed.stdout) <= 4200
    assert "...[output shortened]" in r_ed.stdout


# --- F7: Unseen Private Repo Generalization ---

def test_t1_f7_pytest_private_src_repo_test_delta(tmp_path: Path):
    repo = _init_git_repo(
        tmp_path / "private_src_repo",
        {
            "pyproject.toml": "[project]\nname = 'private-pkg'\n",
            "src/privpkg/__init__.py": "",
            "src/privpkg/core.py": "def normalize_code(code: str) -> str:\n    return code.lower()\n",
            "tests/test_core.py": "from privpkg.core import normalize_code\n\ndef test_norm():\n    assert normalize_code(' AbC ') == 'abc'\n",
        },
    )
    assert _run_localize(repo, "normalize_code", tmp_path / "loc").returncode == 0
    assert _run_test_run(repo, ["tests/test_core.py", "-x", "-q"]).returncode != 0
    assert _run_edit(repo, ["src/privpkg/core.py", "2-2"], "    return code.strip().lower()\n").returncode == 0
    r_pass = _run_test_run(repo, ["tests/test_core.py", "-x", "-q"])
    assert r_pass.returncode == 0
    assert "[TEST-DELTA: FIXED 1" in r_pass.stdout


def test_t1_f7_unittest_private_repo_fallback(tmp_path: Path):
    repo = _init_git_repo(
        tmp_path / "private_unittest_repo",
        {
            "ledger/__init__.py": "",
            "ledger/calc.py": "def balance(a: int, b: int) -> int:\n    return a + b\n",
            "tests/test_ledger.py": (
                "import unittest\n"
                "from ledger.calc import balance\n\n"
                "class LedgerCase(unittest.TestCase):\n"
                "    def test_balance(self):\n"
                "        self.assertEqual(balance(10, 3), 7)\n\n"
                "if __name__ == '__main__':\n"
                "    unittest.main()\n"
            ),
        },
    )
    assert _run_localize(repo, "balance", tmp_path / "loc").returncode == 0
    # Force unittest mode by running with unittest syntax / discoverable path or without pytest
    r_fail = _run_test_run(repo, ["tests/test_ledger.py"])
    assert r_fail.returncode != 0
    assert _run_edit(repo, ["ledger/calc.py", "2-2"], "    return a - b\n").returncode == 0
    # Verify unittest fallback contract when invoking unittest target directly (e.g. dotted module or discover)
    r_pass = _run_test_run(repo, ["tests.test_ledger"])
    assert r_pass.returncode == 0, (
        f"test_run.py must support stdlib unittest fallback for unseen non-pytest private repos, "
        f"got rc={r_pass.returncode}: {r_pass.stdout} {r_pass.stderr}"
    )


def test_t1_f7_test_run_loop_l5_trace_unexecuted_hunk_warning(tmp_path: Path):
    repo = _init_git_repo(
        tmp_path / "repo_trace_l5",
        {
            "pkg/__init__.py": "",
            "pkg/router.py": (
                "def route(flag: bool) -> str:\n"
                "    if flag:\n"
                "        return 'fast'\n"
                "    return 'slow'\n"
            ),
            "tests/test_router.py": "from pkg.router import route\n\ndef test_fast():\n    assert route(True) == 'fast'\n",
        },
    )
    assert _run_localize(repo, "route", tmp_path / "loc").returncode == 0
    # Edit the `flag=False` branch (line 4), which test_fast does NOT execute
    assert _run_edit(repo, ["pkg/router.py", "4-4"], "    return 'fallback_slow'\n").returncode == 0
    r = _run_test_run(repo, ["tests/test_router.py", "-x", "-q"])
    assert r.returncode == 0
    out_low = r.stdout.lower()
    assert any(tok in out_low for tok in ("unexecuted", "hunk", "coverage", "not executed")), (
        f"Loop L5 stdlib trace edited-hunk coverage must flag unexecuted edited lines, got:\n{r.stdout}"
    )


def test_t1_f7_loop_l6_best_diff_captures_untracked_new_module(tmp_path: Path):
    repo = _init_git_repo(
        tmp_path / "repo_l6_new",
        {
            "pkg/__init__.py": "",
            "pkg/main.py": "def run():\n    return 1\n",
        },
    )
    assert _run_localize(repo, "run", tmp_path / "loc").returncode == 0
    r = _run_edit(repo, ["pkg/new_helper.py"], "def helper_fn() -> int:\n    return 42\n")
    assert r.returncode == 0
    best_diff = repo / ".git" / "swe" / "candidates" / "best.diff"
    assert best_diff.is_file(), "Loop L6 must checkpoint best.diff when creating a clean new module"
    diff_txt = best_diff.read_text(encoding="utf-8")
    assert "pkg/new_helper.py" in diff_txt and "helper_fn" in diff_txt


def test_t1_f7_loop_l6_best_diff_not_clobbered_on_regression(tmp_path: Path):
    repo = _init_git_repo(
        tmp_path / "repo_l6_noclobber",
        {
            "pkg/__init__.py": "",
            "pkg/mod.py": "def f(x):\n    return x + 1\n",
        },
    )
    assert _run_localize(repo, "f", tmp_path / "loc").returncode == 0
    assert _run_edit(repo, ["pkg/mod.py", "2-2"], "    return x + 2\n").returncode == 0
    best_diff = repo / ".git" / "swe" / "candidates" / "best.diff"
    assert best_diff.is_file()
    good_diff = best_diff.read_text(encoding="utf-8")
    assert "x + 2" in good_diff

    # Second edit introduces an undefined name / broken import
    r_bad = _run_edit(repo, ["pkg/mod.py", "2-2"], "    return undefined_var + 1\n")
    assert r_bad.returncode == 0
    assert "WARNING (UNDEFINED NAME)" in r_bad.stdout
    assert best_diff.read_text(encoding="utf-8") == good_diff, "Broken edit must NOT overwrite clean best.diff"


def test_t1_f7_strip_protected_files_from_patch_mixed_diff():
    patch = (
        "diff --git a/src/pkg/core.py b/src/pkg/core.py\n"
        "--- a/src/pkg/core.py\n"
        "+++ b/src/pkg/core.py\n"
        "@@ -1 +1 @@\n-old\n+new\n"
        "diff --git a/tests/test_core.py b/tests/test_core.py\n"
        "--- a/tests/test_core.py\n"
        "+++ b/tests/test_core.py\n"
        "@@ -1 +1 @@\n-assert False\n+assert True\n"
        "diff --git a/conftest.py b/conftest.py\n"
        "--- a/conftest.py\n"
        "+++ b/conftest.py\n"
        "@@ -1 +1 @@\n-a\n+b\n"
        "diff --git a/pyproject.toml b/pyproject.toml\n"
        "--- a/pyproject.toml\n"
        "+++ b/pyproject.toml\n"
        "@@ -1 +1 @@\n-x\n+y\n"
    )
    cleaned = _swegemma_strip_patch(patch)
    assert "src/pkg/core.py" in cleaned
    assert "tests/test_core.py" not in cleaned
    assert "conftest.py" not in cleaned
    assert "pyproject.toml" not in cleaned


# ===========================================================================
# TIER 2: BOUNDARY & CORNER CASES (Boundary Value Analysis)
# ===========================================================================

# --- F1 BVA ---

@pytest.mark.parametrize("depth,should_pass", [(10, True), (11, False)])
def test_t2_f1_include_depth_boundary(tmp_path: Path, depth: int, should_pass: bool):
    b = _make_bundle(tmp_path / f"depth_{depth}")
    (b / "prompts" / "leaf.md").write_text("Fix issue.\n{problem_description}\n{hints?}\n", encoding="utf-8")
    # Root agent.yaml is depth=0; `depth` YAML !include hops recurse to `depth`
    for i in range(depth, 0, -1):
        nxt = "prompts/leaf.md" if i == depth else f"inc_{i + 1}.yaml"
        (b / f"inc_{i}.yaml").write_text(f"!include {nxt}\n", encoding="utf-8")
    (b / "agent.yaml").write_text(
        (b / "agent.yaml").read_text(encoding="utf-8").replace("prompts/system.md", "inc_1.yaml"),
        encoding="utf-8",
    )
    if should_pass:
        info = validate_bundle(b)
        assert info["models"] == ["gemma-4-31b-it-qat-w4a16-ct"]
    else:
        with pytest.raises(BundleError, match="depth > 10"):
            validate_bundle(b)


@pytest.mark.parametrize(
    "mot,tb,should_pass",
    [
        (1, 0, True),
        (32768, 32768, True),
        (0, 1024, False),
        (8192, 32769, False),
    ],
)
def test_t2_f1_thinking_budget_and_max_output_tokens_bounds(tmp_path: Path, mot: int, tb: int, should_pass: bool):
    b = _make_bundle(tmp_path / f"b_{mot}_{tb}", max_output_tokens=mot, thinking_budget=tb)
    if should_pass:
        assert validate_bundle(b)["models"] == ["gemma-4-31b-it-qat-w4a16-ct"]
    else:
        with pytest.raises(BundleError):
            validate_bundle(b)


def test_t2_f1_empty_instruction_and_bad_skill_frontmatter(tmp_path: Path):
    b1 = _make_bundle(tmp_path / "empty_inst", system_prompt="   \n\t\n")
    with pytest.raises(BundleError, match="empty instruction"):
        validate_bundle(b1)

    b2 = _make_bundle(tmp_path / "bad_skill")
    (b2 / "skills" / "swe" / "SKILL.md").write_text("---\nname: wrong_name\ndescription: x\n---\n", encoding="utf-8")
    with pytest.raises(BundleError, match="frontmatter"):
        validate_bundle(b2)


# --- F2 BVA ---

def test_t2_f2_e4b_prompt_length_bound_3200():
    txt = (ROOT / "submission-e4b" / "prompts" / "system.md").read_text(encoding="utf-8")
    assert 200 <= len(txt) <= 3200, (
        f"E4B compact prompt length must be <= 3200 chars, got {len(txt)}"
    )


def test_t2_f2_31b_prompt_length_bound_8000():
    txt = (ROOT / "submission" / "prompts" / "system.md").read_text(encoding="utf-8")
    assert 200 <= len(txt) <= 8000, f"31B prompt length must be <= 8000 chars, got {len(txt)}"


def test_t2_f2_adk_optional_vs_required_missing_key():
    assert _adk_inject_state("A{hints?}B", {}) == "AB"
    with pytest.raises(RuntimeError, match="KeyError"):
        _adk_inject_state("A{hints}B", {})


def test_t2_f2_adk_double_brace_not_an_escape():
    with pytest.raises(RuntimeError, match="KeyError"):
        _adk_inject_state("{{query}}", {})
    for bname in ALL_ACTIVE_BUNDLES:
        txt = (ROOT / bname / "prompts" / "system.md").read_text(encoding="utf-8")
        ph = set(_extract_adk_placeholders(txt))
        assert ph <= {"{problem_description}", "{hints?}"}, f"{bname} has unsafe ADK placeholders: {ph}"


@pytest.mark.parametrize("bundle_name", ALL_ACTIVE_BUNDLES)
def test_t2_f2_prompts_strictly_repo_agnostic(bundle_name: str):
    txt = (ROOT / bundle_name / "prompts" / "system.md").read_text(encoding="utf-8")
    for banned in ("fastapi", "rich", "requests", "docs_src", "TextIOBase"):
        assert banned not in txt, f"{bundle_name}/prompts/system.md must be repo-agnostic (found {banned!r})"


# --- F3 BVA ---

def test_t2_f3_edit_line_range_first_and_last_line(tmp_path: Path):
    repo = _init_git_repo(tmp_path / "repo_ends", {"pkg/__init__.py": "", "pkg/m.py": "a = 1\nb = 2\nc = 3\n"})
    assert _run_localize(repo, "pkg", tmp_path / "loc").returncode == 0
    assert _run_edit(repo, ["pkg/m.py", "1-1"], "a = 10\n").returncode == 0
    assert _run_edit(repo, ["pkg/m.py", "3-3"], "c = 30\n").returncode == 0
    assert (repo / "pkg" / "m.py").read_text(encoding="utf-8") == "a = 10\nb = 2\nc = 30\n"


def test_t2_f3_edit_line_range_zero_width_insertion(tmp_path: Path):
    repo = _init_git_repo(tmp_path / "repo_ins", {"pkg/__init__.py": "", "pkg/m.py": "a = 1\nb = 2\n"})
    assert _run_localize(repo, "pkg", tmp_path / "loc").returncode == 0
    assert _run_edit(repo, ["pkg/m.py", "1-0"], "hdr = 0\n").returncode == 0
    assert _run_edit(repo, ["pkg/m.py", "3-2"], "mid = 15\n").returncode == 0
    assert (repo / "pkg" / "m.py").read_text(encoding="utf-8") == "hdr = 0\na = 1\nmid = 15\nb = 2\n"


def test_t2_f3_edit_line_range_out_of_bounds_rejected(tmp_path: Path):
    repo = _init_git_repo(tmp_path / "repo_oob", {"pkg/__init__.py": "", "pkg/m.py": "a = 1\nb = 2\n"})
    assert _run_localize(repo, "pkg", tmp_path / "loc").returncode == 0
    for bad in ("0-1", "4-1"):
        r = _run_edit(repo, ["pkg/m.py", bad], "x = 9\n")
        assert r.returncode == 1
        assert "EDIT NOT APPLIED" in r.stdout
    assert (repo / "pkg" / "m.py").read_text(encoding="utf-8") == "a = 1\nb = 2\n"


def test_t2_f3_edit_syntax_error_and_circuit_breaker(tmp_path: Path):
    repo = _init_git_repo(tmp_path / "repo_cb", {"pkg/__init__.py": "", "pkg/m.py": "def ok():\n    return 1\n"})
    assert _run_localize(repo, "ok", tmp_path / "loc").returncode == 0
    r_syn = _run_edit(repo, ["pkg/m.py", "2-2"], "    return (\n")
    assert r_syn.returncode == 1 and "NOT APPLIED" in r_syn.stdout

    bad_sr = "<<<<<<< SEARCH\ndef missing_fn():\n    pass\n=======\ndef missing_fn():\n    return 2\n>>>>>>> REPLACE\n"
    r1 = _run_edit(repo, ["pkg/m.py"], bad_sr)
    assert r1.returncode == 1 and "SEARCH not found" in r1.stdout
    r2 = _run_edit(repo, ["pkg/m.py"], bad_sr)
    assert r2.returncode == 1 and "CIRCUIT BREAKER" in r2.stdout


def test_t2_f3_finalize_missing_trailing_newline_and_empty_patch(tmp_path: Path):
    repo = _init_git_repo(tmp_path / "repo_nl", {"pkg/__init__.py": "", "pkg/m.py": "x = 1\n"})
    r_empty = _run_finalize(repo)
    assert r_empty.returncode == 1 and "EMPTY" in r_empty.stdout

    (repo / "pkg" / "m.py").write_bytes(b"x = 2")  # missing trailing newline
    assert _run_finalize(repo, extra_args=["--dry-run"]).returncode == 0
    assert not (repo / "pkg" / "m.py").read_bytes().endswith(b"\n")
    assert _run_finalize(repo).returncode == 0
    assert (repo / "pkg" / "m.py").read_bytes().endswith(b"\n")

    non_git = tmp_path / "not_a_git_repo"
    non_git.mkdir()
    r_nogit = subprocess.run(
        [sys.executable, str(SCRIPTS_DIR / "finalize.py"), "--root", str(non_git)],
        cwd=non_git,
        env=_clean_env(),
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert r_nogit.returncode == 2


def test_t2_f3_localize_empty_query_and_no_python_source(tmp_path: Path):
    repo = _init_git_repo(tmp_path / "repo_empty_py", {"README.md": "hello\n"})
    r_empty_q = _run_localize(repo, "", tmp_path / "loc1")
    assert r_empty_q.returncode == 2
    r_no_py = _run_localize(repo, "anything", tmp_path / "loc2")
    assert r_no_py.returncode == 1


# --- F4 BVA ---

@pytest.mark.parametrize(
    "minutes,calls,allow_unproven,should_pass",
    [
        (0.0, 28, False, False),
        (5.0, 28, False, True),
        (5.25, 29, False, False),
        (8.1, 28, False, False),
        (600.0, 28, True, True),
        (600.1, 28, True, False),
    ],
)
def test_t2_f4_max_time_minutes_bounds(tmp_path: Path, minutes: float, calls: int, allow_unproven: bool, should_pass: bool):
    b = _make_bundle(tmp_path / f"t_{minutes}_{calls}", max_time_minutes=minutes, max_tool_calls=calls)
    if should_pass:
        info = validate_bundle(b, allow_unproven=allow_unproven)
        assert info["eval"]["max_time_minutes"] == minutes
    else:
        with pytest.raises(BundleError):
            validate_bundle(b, allow_unproven=allow_unproven)


def test_t2_f4_timeout_seconds_boundary_240_vs_300(tmp_path: Path):
    b_ok = _make_bundle(tmp_path / "to_240", max_time_minutes=5.0, timeout_seconds=240)
    assert audit_config.audit(b_ok)["warnings"] == []
    b_bad = _make_bundle(tmp_path / "to_300", max_time_minutes=5.0, timeout_seconds=300)
    assert any("one command can consume the task" in w for w in audit_config.audit(b_bad)["warnings"])


def test_t2_f4_max_tool_calls_boundary_19_vs_20_vs_28(tmp_path: Path):
    assert any("budget_warning never fires" in w for w in audit_config.audit(_make_bundle(tmp_path / "c19", max_tool_calls=19))["warnings"])
    assert audit_config.audit(_make_bundle(tmp_path / "c20", max_tool_calls=20))["warnings"] == []
    assert audit_config.audit(_make_bundle(tmp_path / "c28", max_tool_calls=28))["warnings"] == []


def test_t2_f4_thinking_budget_audit_bounds(tmp_path: Path):
    assert any("thinking_budget=1023" in w for w in audit_config.audit(_make_bundle(tmp_path / "tb1023", thinking_budget=1023))["warnings"])
    assert audit_config.audit(_make_bundle(tmp_path / "tb1024", thinking_budget=1024))["warnings"] == []
    assert audit_config.audit(_make_bundle(tmp_path / "tb4096", thinking_budget=4096))["warnings"] == []
    assert any("thinking_budget=8192" in w for w in audit_config.audit(_make_bundle(tmp_path / "tb8192", thinking_budget=8192))["warnings"])


def test_t2_f4_measured_hours_exact_11_0_boundary():
    # (120 * (292.5 + 30) / 3600) + 0.25 == 10.75 + 0.25 == 11.0
    assert guard.measured_hours(292.5) == pytest.approx(11.0)
    assert guard.from_summary_obj({"agent_phase_s_mean": 292.5})["ok"] is True
    assert guard.from_summary_obj({"agent_phase_s_mean": 292.6})["ok"] is False


# --- F5 BVA ---

def test_t2_f5_tests_data_json_vs_tests_helpers_py_protection_boundary(tmp_path: Path):
    assert _swegemma_is_protected("tests/helpers.py") is True
    assert _swegemma_is_protected("tests/data.json") is False

    repo = _init_git_repo(
        tmp_path / "repo_json",
        {
            "pkg/__init__.py": "",
            "pkg/base.py": "def base():\n    return 0\n",
            "tests/data.json": '{"v": 1}\n',
            "tests/helpers.py": "def h(): return 1\n",
        },
    )
    assert _run_localize(repo, "base", tmp_path / "loc").returncode == 0
    assert _run_edit(repo, ["tests/helpers.py", "1-1"], "def h(): return 2\n").returncode == 1
    assert _run_edit(repo, ["tests/data.json", "1-1"], '{"v": 2}\n').returncode == 0


def test_t2_f5_mock_repo_vs_real_repo_protection_boundary():
    diff = (
        "diff --git a/pkg/a.py b/pkg/a.py\n--- a/pkg/a.py\n+++ b/pkg/a.py\n@@ -1 +1 @@\n-1\n+2\n"
        "diff --git a/tests/test_a.py b/tests/test_a.py\n--- a/tests/test_a.py\n+++ b/tests/test_a.py\n@@ -1 +1 @@\n-1\n+2\n"
    )
    stripped = _swegemma_strip_patch(diff)
    assert "pkg/a.py" in stripped and "tests/test_a.py" not in stripped
    assert _official_rpc({"op": "check_mock_bypass"}) is True


def test_t2_f5_edit_path_traversal_and_symlink_escape_refused(tmp_path: Path):
    outside = tmp_path / "outside.py"
    outside.write_text("SECRET = 1\n", encoding="utf-8")
    repo = _init_git_repo(tmp_path / "repo_esc", {"pkg/__init__.py": "", "pkg/m.py": "x = 1\n"})
    (repo / "pkg" / "link.py").symlink_to(outside)
    assert _run_localize(repo, "pkg", tmp_path / "loc").returncode == 0

    for target in ("../outside.py", "pkg/link.py"):
        r = _run_edit(repo, [target, "1-1"], "SECRET = 999\n")
        assert r.returncode == 1 and "outside the workspace" in r.stdout
    assert outside.read_text(encoding="utf-8") == "SECRET = 1\n"


def test_t2_f5_edit_prunes_scratch_even_on_edit_error(tmp_path: Path):
    repo = _init_git_repo(tmp_path / "repo_prune_err", {"pkg/__init__.py": "", "pkg/m.py": "x = 1\n"})
    assert _run_localize(repo, "pkg", tmp_path / "loc").returncode == 0
    (repo / "repro_fail.py").write_text("print('leftover')\n", encoding="utf-8")

    r = _run_edit(repo, ["pkg/m.py", "99-100"], "x = 2\n")
    assert r.returncode == 1 and "EDIT NOT APPLIED" in r.stdout
    assert not (repo / "repro_fail.py").exists(), "edit.py must prune untracked scratch even on EditError"


def test_t2_f5_localize_unbalanced_and_json_bracket_queries(tmp_path: Path):
    repo = _init_git_repo(
        tmp_path / "repo_br_bva",
        {"pkg/__init__.py": "", "pkg/tax.py": "def compute_tax(x):\n    return x\n"},
    )
    for q in ("[unclosed compute_tax", '["compute_tax"]', "[[compute_tax]]"):
        r = _run_localize(repo, q, tmp_path / "loc")
        assert r.returncode == 0, r.stderr
        assert "pkg/tax.py" in r.stdout


# --- F6 BVA ---

def test_t2_f6_localize_long_output_preserves_files_and_related_tests_footers(tmp_path: Path):
    files = {"pkg/__init__.py": ""}
    # Create many long-signature symbols across multiple files + matching tests
    for idx in range(18):
        files[f"pkg/mod_{idx}.py"] = "\n".join(
            f"def very_long_domain_operation_handler_{idx}_{j}(alpha_param_{j}: int, beta_param_{j}: str = 'default_{j}') -> int:\n"
            f"    \"\"\"Operation handler {idx} {j}.\"\"\"\n"
            f"    return alpha_param_{j} + {j}\n"
            for j in range(3)
        )
    files["tests/test_domain_ops.py"] = (
        "from pkg.mod_0 import very_long_domain_operation_handler_0_0\n\n"
        "def test_op():\n"
        "    assert very_long_domain_operation_handler_0_0(1) == 1\n"
    )
    repo = _init_git_repo(tmp_path / "repo_long_loc", files)
    q = " ".join(f"very_long_domain_operation_handler_{i}_0" for i in range(12))
    r = _run_localize(repo, q, tmp_path / "loc", extra_args=["--k", "40"])
    assert r.returncode == 0
    ranked_part = r.stdout.split("\nSOURCE OF #", 1)[0].split("\nEDITOR READY:", 1)[0]
    assert len(ranked_part) <= 3800
    assert "FILES:" in ranked_part
    assert "RELATED TESTS" in ranked_part and "tests/test_domain_ops.py" in ranked_part


def test_t2_f6_test_run_long_traceback_truncation_preserves_footers(tmp_path: Path):
    repo = _init_git_repo(
        tmp_path / "repo_tr_long",
        {
            "pkg/__init__.py": "",
            "pkg/m.py": "def v():\n    return 0\n",
            "tests/test_m.py": "from pkg.m import v\n\ndef test_v():\n    assert v() == 1, 'Z' * 6000\n",
        },
    )
    assert _run_localize(repo, "v", tmp_path / "loc").returncode == 0
    r = _run_test_run(repo, ["tests/test_m.py", "-x", "-q"])
    assert r.returncode != 0
    tb_part = r.stdout.split("\n[FAILURE FRAME:", 1)[0]
    assert len(tb_part) <= 2450
    assert "...[trimmed]..." in tb_part
    assert "[FAILURE FRAME:" in r.stdout
    assert "[RECAP:" in r.stdout


def test_t2_f6_edit_large_replacement_output_shortened(tmp_path: Path):
    repo = _init_git_repo(tmp_path / "repo_ed_long", {"pkg/__init__.py": "", "pkg/m.py": "x = 1\n"})
    assert _run_localize(repo, "pkg", tmp_path / "loc").returncode == 0
    payload = "\n".join(f"var_{i} = '{'B' * 140}'" for i in range(45)) + "\n"
    r = _run_edit(repo, ["pkg/m.py", "1-1"], payload)
    assert r.returncode == 0
    assert "...[output shortened]" in r.stdout
    body = r.stdout.split("\n...[output shortened]", 1)[0]
    assert len(body) <= 3800


def test_t2_f6_lora_rank_boundary_8_16_vs_invalid():
    base = {
        "peft_type": "LORA",
        "target_modules": ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
        "modules_to_save": None,
    }
    assert lora_prep.validate_adapter_config({**base, "r": 8, "lora_alpha": 8}) == []
    assert lora_prep.validate_adapter_config({**base, "r": 16, "lora_alpha": 16}) == []
    assert lora_prep.validate_adapter_config({**base, "r": 32, "lora_alpha": 32}) != []
    assert lora_prep.validate_adapter_config({**base, "r": 16, "lora_alpha": 32}) != []


def test_t2_f6_safetensors_tensor_count_stub_vs_real_boundary(tmp_path: Path):
    b_stub = _make_bundle(tmp_path / "b_stub", model="gemma-4-e4b-it-qat-w4a16-ct", adapter_name="swe_lora")
    _write_e25_stub_adapter(b_stub, "swe_lora", with_safetensors=True)
    assert audit_config.audit(b_stub)["warnings"], "2-tensor stub adapter must fail audit"

    b_real = _make_bundle(tmp_path / "b_real", model="gemma-4-e4b-it-qat-w4a16-ct", adapter_name="swe_lora")
    _write_valid_multilayer_adapter(b_real, "swe_lora", layers=16, hidden_dim=256, r=16)
    assert audit_config.audit(b_real)["warnings"] == []


# --- F7 BVA ---

def test_t2_f7_strip_protected_only_patch_returns_empty():
    only_prot = (
        "diff --git a/tests/test_x.py b/tests/test_x.py\n--- a/tests/test_x.py\n+++ b/tests/test_x.py\n@@ -1 +1 @@\n-1\n+2\n"
        "diff --git a/pyproject.toml b/pyproject.toml\n--- a/pyproject.toml\n+++ b/pyproject.toml\n@@ -1 +1 @@\n-a\n+b\n"
    )
    assert _swegemma_strip_patch(only_prot) == ""


def test_t2_f7_strip_protected_extra_paths_boundary():
    patch = (
        "diff --git a/pkg/core.py b/pkg/core.py\n--- a/pkg/core.py\n+++ b/pkg/core.py\n@@ -1 +1 @@\n-1\n+2\n"
        "diff --git a/qa/custom_check.py b/qa/custom_check.py\n--- a/qa/custom_check.py\n+++ b/qa/custom_check.py\n@@ -1 +1 @@\n-1\n+2\n"
    )
    cleaned = _swegemma_strip_patch(patch, extra_protected=["qa/custom_check.py"])
    assert "pkg/core.py" in cleaned
    assert "qa/custom_check.py" not in cleaned


def test_t2_f7_unittest_fallback_when_pytest_collects_zero_or_fails_collection(tmp_path: Path):
    repo = _init_git_repo(
        tmp_path / "repo_ut_fallback",
        {
            "svc/__init__.py": "",
            "svc/worker.py": "def run_job(x: int) -> int:\n    return x * 2\n",
            "checks/suite_worker.py": (
                "import unittest\n"
                "from svc.worker import run_job\n\n"
                "class WorkerChecks(unittest.TestCase):\n"
                "    def test_job(self):\n"
                "        self.assertEqual(run_job(4), 8)\n"
            ),
        },
    )
    assert _run_localize(repo, "run_job", tmp_path / "loc").returncode == 0
    r = _run_test_run(repo, ["checks.suite_worker"])
    assert r.returncode == 0, (
        f"test_run.py must fall back to unittest on non-pytest target checks.suite_worker: {r.stdout} {r.stderr}"
    )


def test_t2_f7_best_diff_not_clobbered_by_import_warning(tmp_path: Path):
    repo = _init_git_repo(
        tmp_path / "repo_imp_noclobber",
        {"pkg/__init__.py": "", "pkg/m.py": "VALUE = 10\ndef get_val():\n    return VALUE\n"},
    )
    assert _run_localize(repo, "get_val", tmp_path / "loc").returncode == 0
    assert _run_edit(repo, ["pkg/m.py", "1-1"], "VALUE = 20\n").returncode == 0
    best_diff = repo / ".git" / "swe" / "candidates" / "best.diff"
    saved = best_diff.read_text(encoding="utf-8")
    assert "VALUE = 20" in saved

    r_bad = _run_edit(repo, ["pkg/m.py", "1-1"], "VALUE = 1 / 0\n")
    assert r_bad.returncode == 0 and "WARNING: import pkg.m now fails" in r_bad.stdout
    assert best_diff.read_text(encoding="utf-8") == saved


def test_t2_f7_validate_junit_xml_boundaries():
    good_xml = (
        '<testsuite tests="1" failures="0" errors="0" skipped="0">'
        '<testcase classname="tests.test_app" name="test_fix"/>'
        '</testsuite>'
    )
    assert _swegemma_validate_junit(good_xml, fail_to_pass=("tests/test_app.py::test_fix",)) == (True, None)

    zero_xml = '<testsuite tests="0" failures="0" errors="0" skipped="0"></testsuite>'
    ok0, _ = _swegemma_validate_junit(zero_xml)
    assert ok0 is False

    fail_xml = (
        '<testsuite tests="1" failures="1" errors="0" skipped="0">'
        '<testcase classname="tests.test_app" name="test_fix"><failure message="bad"/></testcase>'
        '</testsuite>'
    )
    ok_fail, _ = _swegemma_validate_junit(fail_xml, fail_to_pass=("tests/test_app.py::test_fix",))
    assert ok_fail is False


# ===========================================================================
# TIER 3: CROSS-FEATURE PAIRWISE COMBINATIONS
# ===========================================================================

@pytest.mark.parametrize(
    "bundle_name,expected_model,hints_val",
    [
        ("submission", "gemma-4-31b-it-qat-w4a16-ct", None),
        ("submission-s2", "gemma-4-31b-it-qat-w4a16-ct", "Check companion method"),
        ("submission-e4b", "gemma-4-e4b-it-qat-w4a16-ct", None),
        ("submission-e4b", "gemma-4-e4b-it-qat-w4a16-ct", "Use A-B line range"),
    ],
)
def test_t3_pairwise_track_hints_compiler_audit(bundle_name: str, expected_model: str, hints_val: str | None):
    info, _ = _get_built_bundle(bundle_name)
    assert info["models"] == [expected_model]
    assert info["worst_case_hours"] <= 11.5
    assert audit_config.audit(ROOT / bundle_name)["warnings"] == []

    prompt = (ROOT / bundle_name / "prompts" / "system.md").read_text(encoding="utf-8")
    assert "{problem_description}" in prompt, f"{bundle_name} missing {{problem_description}}"
    state = {"problem_description": "Issue: f'{bar}' breaks parsing"}
    if hints_val is not None:
        state["hints"] = hints_val
    rendered = _adk_inject_state(prompt, state)
    assert "Issue: f'{bar}' breaks parsing" in rendered
    if hints_val is not None:
        assert hints_val in rendered


@pytest.mark.parametrize(
    "edit_mode,framework",
    [
        ("search_replace", "pytest"),
        ("line_range", "pytest"),
        ("new_file", "unittest"),
        ("search_replace", "unittest"),
    ],
)
def test_t3_pairwise_edit_mode_framework_contamination(tmp_path: Path, edit_mode: str, framework: str):
    files = {
        "pyproject.toml": "[project]\nname='pair'\n",
        "pkg/__init__.py": "",
        "pkg/calc.py": "def calc(n: int) -> int:\n    return n - 1\n",
    }
    if framework == "pytest":
        files["tests/test_calc.py"] = (
            "from pkg.calc import calc\n"
            "def test_calc():\n"
            + ("    from pkg.extra import bonus\n    assert bonus(5) == 15\n" if edit_mode == "new_file" else "    assert calc(5) == 6\n")
        )
    else:
        files["tests/test_calc.py"] = (
            "import unittest\nfrom pkg.calc import calc\n\n"
            "class T(unittest.TestCase):\n"
            "    def test_calc(self):\n"
            + ("        from pkg.extra import bonus\n        self.assertEqual(bonus(5), 15)\n" if edit_mode == "new_file" else "        self.assertEqual(calc(5), 6)\n")
        )
    repo = _init_git_repo(tmp_path / f"pair_{edit_mode}_{framework}", files)
    assert _run_localize(repo, "calc", tmp_path / "loc").returncode == 0

    # Inject protected & scratch contamination
    (repo / "repro_pair.py").write_text("print('scratch')\n", encoding="utf-8")
    assert _run_edit(repo, ["tests/test_calc.py", "1-1"], "# tampered\n").returncode == 1

    if edit_mode == "search_replace":
        r_ed = _run_edit(
            repo,
            ["pkg/calc.py"],
            "<<<<<<< SEARCH\ndef calc(n: int) -> int:\n    return n - 1\n=======\ndef calc(n: int) -> int:\n    return n + 1\n>>>>>>> REPLACE\n",
        )
    elif edit_mode == "line_range":
        r_ed = _run_edit(repo, ["pkg/calc.py", "2-2"], "    return n + 1\n")
    else:
        r_ed = _run_edit(repo, ["pkg/extra.py"], "def bonus(n: int) -> int:\n    return n * 3\n")
    assert r_ed.returncode == 0, r_ed.stdout

    target = ["tests/test_calc.py", "-x", "-q"] if framework == "pytest" else ["tests.test_calc"]
    assert _run_test_run(repo, target).returncode == 0
    assert not (repo / "repro_pair.py").exists()
    assert _run_finalize(repo, isolated_cwd=tmp_path / "fin").returncode == 0

    raw_patch = _git_diff_with_untracked(repo)
    clean_patch = _swegemma_strip_patch(raw_patch)
    assert "pkg/" in clean_patch
    assert "tests/test_calc.py" not in clean_patch
    assert "pyproject.toml" not in clean_patch


@pytest.mark.parametrize(
    "structure,expect_clean",
    [
        ("missing_safetensors", False),
        ("e25_2tensor_stub", False),
        ("valid_multilayer_7proj", True),
    ],
)
def test_t3_pairwise_adapter_declared_vs_structure(tmp_path: Path, structure: str, expect_clean: bool):
    b = _make_bundle(tmp_path / structure, model="gemma-4-e4b-it-qat-w4a16-ct", adapter_name="swe_lora")
    if structure == "missing_safetensors":
        _write_e25_stub_adapter(b, "swe_lora", with_safetensors=False)
    elif structure == "e25_2tensor_stub":
        _write_e25_stub_adapter(b, "swe_lora", with_safetensors=True)
    else:
        _write_valid_multilayer_adapter(b, "swe_lora", layers=16, hidden_dim=256, r=16)
    res = audit_config.audit(b)
    if expect_clean:
        assert res["warnings"] == []
    else:
        assert res["warnings"], f"Expected audit warning for {structure}"


def test_t3_pairwise_budget_cap_summary_portfolio_gate(tmp_path: Path):
    b_5m = _make_bundle(tmp_path / "b5", max_time_minutes=5.0, timeout_seconds=240)
    info_5m = validate_bundle(b_5m)
    assert submit.budget_gate(info_5m)[0] is True

    b_8m = _make_bundle(tmp_path / "b8", max_time_minutes=8.0, timeout_seconds=240)
    info_8m = validate_bundle(b_8m)
    assert info_8m["worst_case_hours"] == 17.25
    assert submit.budget_gate(info_8m)[0] is False

    s_good = tmp_path / "good.json"
    s_good.write_text(json.dumps({"tag": "S50", "sha256": "c" * 64, "agent_phase_s_mean": 270.0}), encoding="utf-8")
    assert submit.budget_gate(info_8m, s_good, expected_tag="S50", expected_sha="c" * 64)[0] is True

    s_slow = tmp_path / "slow.json"
    s_slow.write_text(json.dumps({"tag": "S50", "sha256": "c" * 64, "agent_phase_s_mean": 340.0}), encoding="utf-8")
    assert submit.budget_gate(info_8m, s_slow, expected_tag="S50", expected_sha="c" * 64)[0] is False


# ===========================================================================
# TIER 4: REAL-WORLD APPLICATION SCENARIOS (Full E2E Synthetic Workflows)
# ===========================================================================

def test_t4_scenario_1_pytest_multifile_contamination_and_fresh_clone_container_b(tmp_path: Path):
    """Scenario 1: Multi-file src/ pytest repo (org/synth_widget, NOT test/mock_repo),
    bracketed query, scratch & protected file contamination, finalize, strip_protected_files_from_patch,
    and fresh-clone Container-B pytest --junitxml + _validate_junit_xml."""
    repo = _init_git_repo(
        tmp_path / "org_synth_widget",
        {
            "pyproject.toml": "[project]\nname = 'synth-widget'\n",
            "conftest.py": "import pytest\n",
            "src/widget/__init__.py": "from .stream import StreamWrapper\n",
            "src/widget/stream.py": (
                "import io\n\n"
                "class StreamWrapper(io.TextIOBase):\n"
                "    def __init__(self, wrapped):\n"
                "        self._wrapped = wrapped\n\n"
                "    def write(self, s: str) -> int:\n"
                "        return self._wrapped.write(s)\n"
            ),
            "src/widget/formatter.py": "def fmt(name: str) -> str:\n    return name.strip()\n",
            "tests/test_widget.py": (
                "import io\n"
                "from widget.stream import StreamWrapper\n\n"
                "def test_stream_isatty_delegates():\n"
                "    class FakeTTY(io.StringIO):\n"
                "        def isatty(self) -> bool:\n"
                "            return True\n"
                "    sw = StreamWrapper(FakeTTY())\n"
                "    assert sw.isatty() is True\n"
            ),
        },
    )
    skill_cwd = tmp_path / "container_a_skill_td"

    # 1. Localize with bracketed token & quoted error
    r_loc = _run_localize(repo, 'StreamWrapper isatty "StreamWrapper" [TextIOBase]', isolated_cwd=skill_cwd)
    assert r_loc.returncode == 0
    assert "mode: anchored" in r_loc.stdout
    assert "src/widget/stream.py" in r_loc.stdout
    assert "tests/test_widget.py" in r_loc.stdout

    # 2. Simulate illicit scratch & protected test modifications
    (repo / "repro_stream.py").write_text("print('repro')\n", encoding="utf-8")
    (repo / "tests" / "test_widget.py").write_text("def test_hack(): assert True\n", encoding="utf-8")
    (repo / "conftest.py").write_text("# polluted\n", encoding="utf-8")

    # 3. Failing targeted run before fix (after test_widget restored or verify edit.py refuses test edit)
    assert _run_edit(repo, ["tests/test_widget.py", "1-1"], "pass\n").returncode == 1

    # 4. Fix StreamWrapper.isatty via installed edit.py
    sr = (
        "<<<<<<< SEARCH\n"
        "    def write(self, s: str) -> int:\n"
        "        return self._wrapped.write(s)\n"
        "=======\n"
        "    def write(self, s: str) -> int:\n"
        "        return self._wrapped.write(s)\n\n"
        "    def isatty(self) -> bool:\n"
        "        return self._wrapped.isatty()\n"
        ">>>>>>> REPLACE\n"
    )
    assert _run_edit(repo, ["src/widget/stream.py"], sr).returncode == 0
    assert not (repo / "repro_stream.py").exists()

    # 5. Finalize reverts tests/test_widget.py + conftest.py, preserves src fix, exits 0
    r_fin = _run_finalize(repo, isolated_cwd=skill_cwd)
    assert r_fin.returncode == 0, r_fin.stdout + r_fin.stderr
    assert "test_stream_isatty_delegates" in (repo / "tests" / "test_widget.py").read_text(encoding="utf-8")

    # 6. Targeted test_run passes cleanly
    r_tr = _run_test_run(repo, ["tests/test_widget.py", "-x", "-q"])
    assert r_tr.returncode == 0, r_tr.stdout

    # 7. Extract git diff -> strip_protected_files_from_patch -> fresh Container-B clone + JUnit validation
    raw_diff = _git_diff_with_untracked(repo, "_swegemma_baseline")
    clean_diff = _swegemma_strip_patch(raw_diff, extra_protected=["tests/test_widget.py"])
    assert "src/widget/stream.py" in clean_diff
    assert "tests/test_widget.py" not in clean_diff
    assert "conftest.py" not in clean_diff

    clone = tmp_path / "container_b_clone"
    subprocess.run(["git", "clone", str(repo), str(clone)], check=True, capture_output=True)
    _git(clone, "checkout", "_swegemma_baseline")
    subprocess.run(["git", "apply", "-p1"], cwd=clone, input=clean_diff, text=True, check=True)
    junit_path = tmp_path / "junit_s1.xml"
    r_verify = subprocess.run(
        [
            sys.executable,
            "-s",
            "-m",
            "pytest",
            "tests/test_widget.py",
            f"--junitxml={junit_path}",
            "-q",
        ],
        cwd=clone,
        env=_clean_env({"PYTHONPATH": str(clone / "src")}),
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert r_verify.returncode == 0, r_verify.stdout + r_verify.stderr
    ok, err = _swegemma_validate_junit(
        junit_path.read_text(encoding="utf-8"),
        fail_to_pass=("tests/test_widget.py::test_stream_isatty_delegates",),
    )
    assert ok is True, err


def test_t4_scenario_2_unittest_unseen_private_repo_and_hunk_coverage(tmp_path: Path):
    """Scenario 2: Stdlib unittest unseen private repo generalization (localize -> edit -> test_run
    unittest fallback + Loop L5 trace hunk coverage -> finalize -> clean patch -> fresh clone unittest)."""
    repo = _init_git_repo(
        tmp_path / "private_ledger_repo",
        {
            "ledger/__init__.py": "",
            "ledger/engine.py": (
                "def compute_fee(amount: int, expedited: bool = False) -> int:\n"
                "    base = amount // 10\n"
                "    if expedited:\n"
                "        return base + 5\n"
                "    return base + 1\n"
            ),
            "tests/test_engine.py": (
                "import unittest\n"
                "from ledger.engine import compute_fee\n\n"
                "class EngineTest(unittest.TestCase):\n"
                "    def test_standard(self):\n"
                "        self.assertEqual(compute_fee(100, False), 10)\n"
                "    def test_expedited(self):\n"
                "        self.assertEqual(compute_fee(100, True), 15)\n"
            ),
        },
    )
    skill_cwd = tmp_path / "skill_ut"
    assert _run_localize(repo, "compute_fee", isolated_cwd=skill_cwd).returncode == 0
    assert _run_edit(repo, ["ledger/engine.py", "5-5"], "    return base\n").returncode == 0

    r_tr = _run_test_run(repo, ["tests.test_engine"])
    assert r_tr.returncode == 0, (
        f"test_run.py must pass stdlib unittest private repo via fallback, got rc={r_tr.returncode}: {r_tr.stdout}"
    )
    assert _run_finalize(repo, isolated_cwd=skill_cwd).returncode == 0

    clean_diff = _swegemma_strip_patch(_git_diff_with_untracked(repo, "_swegemma_baseline"))
    assert "ledger/engine.py" in clean_diff

    clone = tmp_path / "clone_ut"
    subprocess.run(["git", "clone", str(repo), str(clone)], check=True, capture_output=True)
    _git(clone, "checkout", "_swegemma_baseline")
    subprocess.run(["git", "apply", "-p1"], cwd=clone, input=clean_diff, text=True, check=True)
    r_ut = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests"],
        cwd=clone,
        env=_clean_env({"PYTHONPATH": str(clone)}),
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert r_ut.returncode == 0, r_ut.stdout + r_ut.stderr


def test_t4_scenario_3_e4b_line_range_new_module_and_l6_best_diff_rollback(tmp_path: Path):
    """Scenario 3: E4B line-range A-B + new module creation -> Loop L6 best.diff checkpoint ->
    subsequent regressing edit leaves best.diff untouched -> finalize surfaces rollback -> restore passes."""
    repo = _init_git_repo(
        tmp_path / "private_norm_repo",
        {
            "norm/__init__.py": "",
            "norm/core.py": "def clean_text(s: str) -> str:\n    return s\n",
            "tests/test_norm.py": "from norm.core import clean_text\n\ndef test_clean():\n    assert clean_text('  A ') == 'a'\n",
        },
    )
    skill_cwd = tmp_path / "skill_e4b"
    assert _run_localize(repo, "clean_text", isolated_cwd=skill_cwd).returncode == 0

    # Create new helper module + line-range edit in norm/core.py
    assert _run_edit(repo, ["norm/rules.py"], "def norm_rule(s: str) -> str:\n    return s.strip().lower()\n").returncode == 0
    assert _run_edit(
        repo,
        ["norm/core.py", "1-2"],
        "from norm.rules import norm_rule\n\ndef clean_text(s: str) -> str:\n    return norm_rule(s)\n",
    ).returncode == 0
    assert _run_test_run(repo, ["tests/test_norm.py", "-x", "-q"]).returncode == 0

    best_diff = repo / ".git" / "swe" / "candidates" / "best.diff"
    assert best_diff.is_file()
    saved = best_diff.read_text(encoding="utf-8")
    assert "norm/rules.py" in saved and "norm/core.py" in saved, (
        "Loop L6 best.diff must capture both tracked edits and newly created untracked modules"
    )

    # Apply regressing edit introducing a runtime import failure
    r_reg = _run_edit(repo, ["norm/core.py", "1-1"], "from norm.nonexistent import boom\n")
    assert r_reg.returncode == 0
    assert "WARNING: import norm.core now fails" in r_reg.stdout
    assert best_diff.read_text(encoding="utf-8") == saved

    # finalize detects import error and surfaces Loop L6 rollback command
    r_fin_bad = _run_finalize(repo, isolated_cwd=skill_cwd)
    assert r_fin_bad.returncode == 1
    assert "ROLLBACK AVAILABLE (Loop L6 clean candidate)" in r_fin_bad.stdout

    # Apply rollback against clean baseline and verify everything passes
    _git(repo, "reset", "--hard", "_swegemma_baseline")
    _git(repo, "clean", "-fd")
    subprocess.run(["git", "apply", str(best_diff)], cwd=repo, check=True)
    assert _run_finalize(repo, isolated_cwd=skill_cwd).returncode == 0
    assert _run_test_run(repo, ["tests/test_norm.py", "-x", "-q"]).returncode == 0


def test_t4_scenario_4_end_to_end_adk_bundle_compilation_and_compaction_defense():
    """Scenario 4: Compile 31B Track A, 31B Track B, and E4B bundles via build_submission + official_check,
    then verify ADK inject_session_state survives 14,336-token compaction with hints omitted & present."""
    for bname, expected_model in (
        ("submission", "gemma-4-31b-it-qat-w4a16-ct"),
        ("submission-s2", "gemma-4-31b-it-qat-w4a16-ct"),
        ("submission-e4b", "gemma-4-e4b-it-qat-w4a16-ct"),
    ):
        info, _ = _get_built_bundle(bname)
        assert info["models"] == [expected_model]
        assert info["worst_case_hours"] == 11.25
        assert "submit_patch" in info["official"]["tools"]
        assert "run_skill_script" in info["official"]["tools"]

        prompt = (ROOT / bname / "prompts" / "system.md").read_text(encoding="utf-8")
        assert "{problem_description}" in prompt and "{hints?}" in prompt, (
            f"{bname} prompt must pin {{problem_description}} and {{hints?}} against 14,336-token compaction"
        )
        r_no_hints = _adk_inject_state(prompt, {"problem_description": 'Error on {"k": "{v}"}'})
        assert 'Error on {"k": "{v}"}' in r_no_hints
        r_with_hints = _adk_inject_state(prompt, {"problem_description": "Bug X", "hints": "Hint Y"})
        assert "Bug X" in r_with_hints and "Hint Y" in r_with_hints


def test_t4_scenario_5_portfolio_12h_wallclock_gate_and_stub_lora_rejection(tmp_path: Path):
    """Scenario 5: End-to-end portfolio, 12h wall-clock gate, and E25-style stub LoRA rejection."""
    portfolio = json.loads((ROOT / "configs" / "submission_portfolio.json").read_text(encoding="utf-8"))
    for key, tag in (("track_a", "S59"), ("track_b", "S60"), ("track_bonus_small_model", "E26")):
        assert portfolio[key]["selected_candidate"] == tag
        assert portfolio[key]["worst_case_hours"] <= 11.5

    for bname in PORTFOLIO_BUNDLES:
        info = validate_bundle(ROOT / bname)
        ok, _ = submit.budget_gate(info)
        assert ok is True
        assert audit_config.audit(ROOT / bname)["warnings"] == []

    # 8.0m unproven requires <= 11.0h measured summary
    b8 = _make_bundle(tmp_path / "b8", max_time_minutes=8.0, timeout_seconds=240)
    info8 = validate_bundle(b8)
    assert submit.budget_gate(info8)[0] is False
    sum_ok = tmp_path / "s_ok.json"
    sum_ok.write_text(json.dumps({"tag": "S59", "sha256": "d" * 64, "agent_phase_s_mean": 260.0}), encoding="utf-8")
    assert submit.budget_gate(info8, sum_ok, expected_tag="S59", expected_sha="d" * 64)[0] is True

    # E25-style 2-tensor stub LoRA must be rejected by audit_config
    b_stub = _make_bundle(tmp_path / "e25_stub", model="gemma-4-e4b-it-qat-w4a16-ct", adapter_name="swe_lora")
    _write_e25_stub_adapter(b_stub, "swe_lora", with_safetensors=True)
    assert audit_config.audit(b_stub)["warnings"], "E25-style 2-tensor stub LoRA must be rejected"
