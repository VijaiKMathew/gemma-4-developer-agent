"""Create the grader-compatible Python 3.13 environment used by ``official_check``.

The competition wheelhouse ships the four official packages as pure-Python wheels.
``swegemma`` declares heavy optional runtime dependencies (torch/transformers) that
local compilation does not need, so it is installed with ``--no-deps`` and only the
imports actually used by ``swegemma.config`` / ``swegemma.harness.agent_runner`` are
provided.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VENV = ROOT / "third_party" / "venv"
WHEELS = ROOT / "data" / "wheels"

OFFICIAL_WHEELS = [
    "google_adk-1.36.1-py3-none-any.whl",
    "adk_eval_core-0.1.0-py3-none-any.whl",
    "adk_submission-0.2.13-py3-none-any.whl",
]
# swegemma is installed separately with --no-deps; these are its non-heavy imports.
SWEGEMMA_DEPS = [
    "cachetools>=5.0.0",
    "docker>=7.0.0",
    "litellm>=1.0.0",
    "networkx>=3.0",
    "numpy>=1.26.0",
    "pandas>=2.0.0",
    "pydantic>=2.0.0",
    "python-dotenv>=1.0.0",
    "pyyaml>=6.0.0",
    "requests>=2.28.0",
    "rich>=13.0.0",
]


def _run(*cmd: str, timeout: int = 900) -> None:
    print("+", " ".join(cmd))
    r = subprocess.run(cmd, timeout=timeout, check=False)
    if r.returncode != 0:
        raise SystemExit(r.returncode)


def main() -> int:
    missing = [w for w in OFFICIAL_WHEELS if not (WHEELS / w).exists()]
    if missing or not (WHEELS / "swegemma-0.2.11-py3-none-any.whl").exists():
        print("missing wheels; run `uv run python -m harness.fetch_data --wheelhouse`", file=sys.stderr)
        return 1
    if VENV.exists():
        shutil.rmtree(VENV)
    VENV.parent.mkdir(parents=True, exist_ok=True)
    _run("uv", "venv", "--python", "3.13", str(VENV))
    py = VENV / "bin" / "python"
    _run("uv", "pip", "install", "--python", str(py), *[str(WHEELS / w) for w in OFFICIAL_WHEELS])
    _run("uv", "pip", "install", "--python", str(py), *SWEGEMMA_DEPS)
    _run("uv", "pip", "install", "--python", str(py), "--no-deps", str(WHEELS / "swegemma-0.2.11-py3-none-any.whl"))
    code = (
        "import adk_submission, adk_eval_core, swegemma, google.adk, litellm;"
        "print('adk_submission', adk_submission.__version__ if hasattr(adk_submission,'__version__') else 'ok');"
        "print('swegemma', swegemma.__version__ if hasattr(swegemma,'__version__') else 'ok');"
        "print('google-adk', google.adk.__version__ if hasattr(google.adk,'__version__') else 'ok')"
    )
    _run(str(py), "-c", code)
    print(f"official environment ready: {VENV}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
