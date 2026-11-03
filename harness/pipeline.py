"""Background evaluation pipeline.

Waits for the running 4xL4 kernel, downloads its results, then pushes the next
candidate kernel and waits for that one. Intended to run under nohup:

    nohup uv run python -m harness.pipeline \
        --current S1 --next S2:kernels/agent_eval_s2 > logs/pipeline.log 2>&1 &
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KERNEL = "vijaikm/g4-agent-eval"
BUILD = ROOT / "build"


def kaggle(*args: str, timeout: int = 900) -> str:
    exe = shutil.which("kaggle")
    if not exe:
        raise RuntimeError("kaggle CLI not found")
    r = subprocess.run([exe, *args], capture_output=True, text=True, timeout=timeout, check=False)
    if r.returncode != 0:
        raise RuntimeError(f"kaggle {' '.join(args)}: {(r.stderr or r.stdout)[-800:]}")
    return r.stdout


def status() -> str:
    out = kaggle("kernels", "status", KERNEL)
    return out.strip().splitlines()[-1] if out.strip() else "UNKNOWN"


def wait(timeout_h: float = 8.0, poll_s: int = 120) -> str:
    deadline = time.time() + timeout_h * 3600
    while time.time() < deadline:
        s = status()
        print(f"[{time.strftime('%H:%M:%S')}] {s}", flush=True)
        if "COMPLETE" in s.upper():
            return "COMPLETE"
        if "ERROR" in s.upper() or "CANCEL" in s.upper():
            return "ERROR"
        time.sleep(poll_s)
    return "TIMEOUT"


def download(tag: str) -> Path:
    out = BUILD / f"kernel_{tag}"
    out.mkdir(parents=True, exist_ok=True)
    kaggle("kernels", "output", KERNEL, "-p", str(out), "--force")
    summary = out / "agent_eval" / "summary.json"
    if summary.exists():
        print(json.dumps(json.loads(summary.read_text()), indent=1), flush=True)
    return out


def push(kernel_dir: Path) -> None:
    kaggle("kernels", "push", "-p", str(kernel_dir))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--current", required=True, help="tag of the kernel already running")
    ap.add_argument("--next", action="append", default=[], metavar="TAG:KERNEL_DIR")
    ap.add_argument("--poll-seconds", type=int, default=120)
    a = ap.parse_args(argv)
    s = wait(poll_s=a.poll_seconds)
    if s != "COMPLETE":
        print(f"current kernel ended with {s}; stopping", flush=True)
        return 1
    download(a.current)
    for spec in a.next:
        tag, _, kernel_dir = spec.partition(":")
        push(ROOT / kernel_dir)
        s = wait(poll_s=a.poll_seconds)
        if s != "COMPLETE":
            print(f"{tag} kernel ended with {s}", flush=True)
            return 1
        download(tag)
    return 0


if __name__ == "__main__":
    sys.exit(main())
