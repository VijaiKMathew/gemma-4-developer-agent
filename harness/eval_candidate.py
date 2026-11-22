"""Generate (and optionally push) a 4xL4 evaluation kernel for a frozen candidate.

    uv run python -m harness.eval_candidate --tag S1 --panel solvable --n 21
    uv run python -m harness.eval_candidate --tag S1 --panel solvable --n 21 --push
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "kernels" / "agent_eval" / "build.py"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--panel", default="solvable")
    ap.add_argument("--n", type=int, default=21)
    ap.add_argument("--model", choices=["31b", "e4b", "12b"], default="31b")
    ap.add_argument("--gold-only", action="store_true")
    ap.add_argument("--force", action="store_true", help="force replacing panel.json before previous was downloaded")
    ap.add_argument("--push", action="store_true")
    a = ap.parse_args(argv)
    cmd = [sys.executable, str(BUILD), "--tag", a.tag, "--panel", a.panel, "--n", str(a.n), "--model", a.model]
    if a.gold_only:
        cmd.append("--gold-only")
    if a.force:
        cmd.append("--force")
    subprocess.run(cmd, check=True, cwd=ROOT)
    if a.push:
        exe = shutil.which("kaggle")
        if not exe:
            raise SystemExit("kaggle CLI not found")
        subprocess.run([exe, "kernels", "push", "-p", str(ROOT / "kernels" / "agent_eval")], check=True)
    print(f"generated eval kernel for {a.tag} on {a.panel} ({a.n}); push={a.push}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
