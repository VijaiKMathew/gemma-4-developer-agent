"""Background evaluation pipeline.

Waits for the running 4xL4 kernel, downloads its results, then pushes the next
candidate kernel and waits for that one. Intended to run under nohup:

    nohup uv run python -m harness.pipeline \
        --current S1 --next S2:kernels/agent_eval_s2 > logs/pipeline.log 2>&1 &
"""

from __future__ import annotations

import argparse
import json
import re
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


def download(tag: str, retries: int = 5, retry_delay_s: int = 120) -> Path:
    """Fetch kernel outputs and prove they belong to `tag`.

    All eval candidates share one kernel id, so `kernels output` returns whatever
    version is newest; status can briefly lag a push. Never overwrite the
    previous results unless the fresh download's summary.json says it is for this
    tag, otherwise a stale/mismatched panel could feed the budget gate or report.
    """
    safe = re.sub(r"[^A-Za-z0-9._-]", "_", tag)[:64] or "unknown"
    out = BUILD / f"kernel_{safe}"
    staging = BUILD / f"kernel_{safe}.new"
    for attempt in range(retries):
        if staging.exists():
            shutil.rmtree(staging)
        staging.mkdir(parents=True, exist_ok=True)
        try:
            kaggle("kernels", "output", KERNEL, "-p", str(staging), "--force")
            summary = staging / "agent_eval" / "summary.json"
            got_tag = json.loads(summary.read_text(encoding="utf-8")).get("tag")
        except (OSError, ValueError) as e:
            shutil.rmtree(staging, ignore_errors=True)
            raise RuntimeError(f"download for {tag}: cannot read agent_eval/summary.json: {e}") from None
        if got_tag == tag:
            if out.exists():
                shutil.rmtree(out)
            staging.replace(out)
            print(json.dumps(json.loads((out / "agent_eval" / "summary.json").read_text()), indent=1), flush=True)
            return out
        print(
            f"[{time.strftime('%H:%M:%S')}] download attempt {attempt + 1}: summary tag {got_tag!r} != {tag!r}",
            flush=True,
        )
        shutil.rmtree(staging, ignore_errors=True)
        if attempt + 1 < retries:
            time.sleep(retry_delay_s)
    raise RuntimeError(f"kernel outputs never matched tag {tag}; refusing to reuse stale results in {out}")


def push(kernel_dir: Path) -> str | None:
    out = kaggle("kernels", "push", "-p", str(kernel_dir))
    m = re.search(r"version (\d+)", out)
    print(f"pushed {kernel_dir.name}" + (f" as version {m.group(1)}" if m else ""), flush=True)
    if not m:
        print("warning: could not parse pushed kernel version; relying on tag-verified download", flush=True)
    time.sleep(60)  # let status transition off the previous version's COMPLETE
    return m.group(1) if m else None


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
        if not kernel_dir:
            print(f"bad --next spec {spec!r}; expected TAG:KERNEL_DIR", flush=True)
            return 1
        push(ROOT / kernel_dir)
        s = wait(poll_s=a.poll_seconds)
        if s != "COMPLETE":
            print(f"{tag} kernel ended with {s}", flush=True)
            return 1
        download(tag)
    return 0


if __name__ == "__main__":
    sys.exit(main())
