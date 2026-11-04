"""Locate the grader-compatible environment without executing the venv symlink.

On macOS the sandbox can reject executing ``third_party/venv/bin/python`` (a symlink).
``pyvenv.cfg`` records the base interpreter, and the site-packages directory can be
prepended via ``PYTHONPATH`` instead.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VENV = ROOT / "third_party" / "venv"


def site_packages() -> Path:
    return VENV / "lib" / "python3.13" / "site-packages"


def base_python() -> Path:
    cfg = VENV / "pyvenv.cfg"
    if not cfg.exists():
        raise RuntimeError("third_party/venv missing; run `uv run python -m harness.setup_official`")
    for line in cfg.read_text(encoding="utf-8").splitlines():
        if line.startswith("home = "):
            home = Path(line.split("=", 1)[1].strip())
            for name in ("python3.13", "python3", "python"):
                candidate = home / name
                if candidate.exists():
                    return candidate
    raise RuntimeError(f"could not find base interpreter in {cfg}")


def env() -> dict[str, str]:
    e = {**os.environ}
    e["PYTHONPATH"] = str(site_packages()) + (os.pathsep + e["PYTHONPATH"] if e.get("PYTHONPATH") else "")
    e["PYTHONNOUSERSITE"] = "1"
    e["LITELLM_LOCAL_MODEL_COST_MAP"] = "True"
    return e


def run(args: list[str], timeout: int = 600) -> subprocess.CompletedProcess[str]:
    return subprocess.run([str(base_python()), *args], capture_output=True, text=True, timeout=timeout, env=env(), check=False)
