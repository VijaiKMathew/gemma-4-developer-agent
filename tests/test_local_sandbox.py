"""Tests for harness/local_sandbox.py (L-1 family parity and L-2 kernel output regrader)."""

from __future__ import annotations

import json
import zipfile
from pathlib import Path

from harness import grade, local_sandbox


def _make_fake_wheel(wheel_dir: Path, filename: str, pkg_dir: str, version: str) -> Path:
    w = wheel_dir / filename
    with zipfile.ZipFile(w, "w") as zf:
        zf.writestr(f"{pkg_dir}/__init__.py", f'__version__ = "{version}"\n')
        zf.writestr(f"{pkg_dir}-{version}.dist-info/METADATA", f"Name: {pkg_dir}\nVersion: {version}\n")
    return w


def test_wheel_pins_prefers_cp313_and_caps_starlette_below_v1(tmp_path):
    wheels = tmp_path / "wheels"
    wheels.mkdir()
    (wheels / "starlette-0.50.0-py3-none-any.whl").write_bytes(b"")
    (wheels / "starlette-1.6.0-py3-none-any.whl").write_bytes(b"")
    (wheels / "charset_normalizer-3.4.9-cp313-cp313-manylinux2014_x86_64.whl").write_bytes(b"")
    (wheels / "charset_normalizer-3.5.1-cp312-cp312-manylinux2014_x86_64.whl").write_bytes(b"")

    pins = local_sandbox.wheel_pins(wheels)
    assert pins["starlette"] == "0.50.0"
    assert pins["charset-normalizer"] == "3.4.9"


def test_resolve_starlette_version_honors_pyproject_bounds(tmp_path):
    wheels = tmp_path / "wheels"
    wheels.mkdir()
    for v in ("0.38.6", "0.46.2", "0.50.0", "0.52.1", "1.6.0"):
        (wheels / f"starlette-{v}-py3-none-any.whl").write_bytes(b"")

    ws1 = tmp_path / "ws1"
    ws1.mkdir()
    (ws1 / "pyproject.toml").write_text('dependencies = ["starlette>=0.40.0,<0.51.0"]\n', encoding="utf-8")
    assert local_sandbox.resolve_starlette_version(ws1, wheels) == "0.50.0"

    ws2 = tmp_path / "ws2"
    ws2.mkdir()
    (ws2 / "pyproject.toml").write_text('dependencies = ["starlette>=0.37.0,<0.47.0"]\n', encoding="utf-8")
    assert local_sandbox.resolve_starlette_version(ws2, wheels) == "0.46.2"


def test_align_workspace_wheels_removes_shadow_pkg_and_swaps_starlette(tmp_path):
    wheels = tmp_path / "wheels"
    wheels.mkdir()
    _make_fake_wheel(wheels, "starlette-0.50.0-py3-none-any.whl", "starlette", "0.50.0")
    _make_fake_wheel(wheels, "pytest-9.1.1-py3-none-any.whl", "pytest", "9.1.1")

    env_dir = tmp_path / "env"
    sp = env_dir / "lib" / "python3.13" / "site-packages"
    (sp / "fastapi").mkdir(parents=True)
    (sp / "fastapi-0.141.1.dist-info").mkdir(parents=True)
    (sp / "fastapi_cli").mkdir(parents=True)
    (sp / "starlette").mkdir(parents=True)
    (sp / "starlette-1.6.0.dist-info").mkdir(parents=True)
    (sp / "pytest-9.2.0.dist-info").mkdir(parents=True)

    ws = tmp_path / "ws"
    ws.mkdir()
    (ws / "pyproject.toml").write_text('dependencies = ["starlette>=0.40.0,<0.51.0"]\n', encoding="utf-8")

    actions = local_sandbox.align_workspace_wheels(env_dir, "fastapi/fastapi", ws, wheel_dir=wheels)
    assert actions.get("removed_shadow_pkg") == "fastapi"
    assert not (sp / "fastapi").exists()
    assert (sp / "fastapi_cli").exists()
    assert actions.get("starlette") == "0.50.0"
    assert (sp / "starlette-0.50.0.dist-info").is_dir()
    assert not (sp / "starlette-1.6.0.dist-info").exists()
    assert actions.get("pytest") == "9.1.1"
    assert (sp / "pytest-9.1.1.dist-info").is_dir()


def test_workspace_pythonpath_resolves_relative_paths(tmp_path, monkeypatch):
    ws = tmp_path / "sub" / "workspace"
    (ws / "src").mkdir(parents=True)
    monkeypatch.chdir(tmp_path)
    rel = Path("sub/workspace")
    pp = grade.workspace_pythonpath(rel)
    parts = pp.split(":")
    assert all(Path(p).is_absolute() for p in parts)


def test_regrade_captured_row_and_kernel_run(tmp_path):
    eval_dir = tmp_path / "eval_run" / "agent_eval"
    eval_dir.mkdir(parents=True)
    (eval_dir / "summary.json").write_text(json.dumps({"tag": "S1", "n": 3, "resolved": 1}), encoding="utf-8")
    rows = [
        {
            "id": "fastapi_11194",
            "repo": "fastapi/fastapi",
            "agent": {
                "resolved": True,
                "exit": 0,
                "error": "",
                "test_output_tail": "4 passed in 0.42s\n",
                "patch": "diff --git a/fastapi/utils.py b/fastapi/utils.py\n--- a/fastapi/utils.py\n+++ b/fastapi/utils.py\n@@ -1 +1 @@\n-x = 1\n+x = 2\n",
            },
            "gold": {"resolved": True},
        },
        {
            "id": "rich_3506",
            "repo": "Textualize/rich",
            "agent": {"resolved": False, "exit": -1, "error": "timeout", "test_output_tail": "", "patch": ""},
            "gold": {"resolved": True},
        },
        {
            "id": "test_only_1",
            "repo": "Textualize/rich",
            "agent": {
                "resolved": False,
                "exit": 0,
                "error": "",
                "test_output_tail": "1 passed in 0.10s\n",
                "patch": "diff --git a/tests/test_x.py b/tests/test_x.py\n--- a/tests/test_x.py\n+++ b/tests/test_x.py\n@@ -1 +1 @@\n-assert False\n+assert True\n",
            },
            "gold": {"resolved": True},
        },
    ]
    (eval_dir / "per_task.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")

    rep = local_sandbox.regrade_kernel_run(eval_dir.parent, run_live_if_snapshot=False)
    assert rep["n"] == 3
    assert rep["kernel_resolved"] == 1
    assert rep["regraded_resolved"] == 1
    assert rep["agreement"] == 3
    assert rep["agreement_rate"] == 1.0
