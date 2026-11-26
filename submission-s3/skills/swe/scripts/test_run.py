#!/usr/bin/env python3
"""Targeted pytest runner with traceback compression, failure frame extraction, and Outdated-Test Guard. Stdlib only."""
from __future__ import annotations

import os
import re
import subprocess
import sys
import time

MAX_OUT_CHARS = 2400
TOOLS_DIR = os.environ.get("SWE_TOOLS_DIR")


def compress_traceback(raw: str) -> str:
    """Compress verbose pytest output while preserving failure frames, assertions, and summary."""
    lines = raw.splitlines()
    kept: list[str] = []
    for ln in lines:
        s = ln.strip()
        if not s:
            continue
        if s.startswith(("=", "_")) and len(s) > 12:
            if "FAILURES" in s or "ERRORS" in s or "short test summary" in s or "passed" in s or "failed" in s:
                kept.append(ln)
            continue
        kept.append(ln)
    out = "\n".join(kept)
    if len(out) > MAX_OUT_CHARS:
        out = out[-MAX_OUT_CHARS:]
    return out


def extract_failure_frame(raw: str) -> str:
    """Extract the primary file:line failure location from pytest output."""
    m = re.search(r"([^\s:]+\.py):(\d+):\s*(.+)", raw)
    if m:
        return f"{m.group(1)}:{m.group(2)} -> {m.group(3).strip()[:100]}"
    return ""


def _empty_patch_alarm(root: str) -> str:
    d = TOOLS_DIR or os.path.join(root, ".git", "swe")
    t0_file = os.path.join(d, "t0")
    elapsed = 0.0
    try:
        if os.path.exists(t0_file):
            with open(t0_file) as fh:
                elapsed = max(0.0, time.time() - float(fh.read().strip()))
    except Exception:
        pass
    if elapsed < 120.0:
        return ""
    try:
        r = subprocess.run(["git", "status", "--porcelain=v1"], cwd=root, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, timeout=5)
        if not r.stdout.strip():
            return f"\n[NO EDIT YET: patch=0B | elapsed={elapsed:.0f}s — apply your minimal source edit immediately]"
    except Exception:
        pass
    return ""


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    if not args:
        print("Usage: python3 /workspace/.git/swe/test_run.py tests/path/test_x.py -x -q [-k keyword]")
        return 2
    root = os.getcwd()
    cmd = [sys.executable, "-m", "pytest", "--tb=short", *args]
    try:
        r = subprocess.run(cmd, cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=60)
        out = compress_traceback(r.stdout or "")
        print(out)
        if r.returncode != 0:
            frame = extract_failure_frame(r.stdout or "")
            if frame:
                print(f"\n[FAILURE FRAME: {frame}]")
            print("[OUTDATED-TEST GUARD: if this test explicitly asserts the OLD buggy behavior requested to change, do NOT revert your fix.]")
        alarm = _empty_patch_alarm(root)
        if alarm:
            print(alarm)
        return r.returncode
    except subprocess.TimeoutExpired:
        print("TIMEOUT: pytest exceeded 60s. Narrow with -k <test_name> or proceed to finalize.py.")
        return 124


if __name__ == "__main__":
    sys.exit(main())
