#!/usr/bin/env python3
"""Targeted pytest runner with workspace PYTHONPATH, -o addopts=, traceback compression,
Before/After Test-Delta (Loop L5), scratch pruning, and Outdated-Test Guard. Stdlib only."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time

MAX_OUT_CHARS = 2400
TEST_TIMEOUT_S = 90
TOOLS_DIR = os.environ.get("SWE_TOOLS_DIR")

SCRATCH = re.compile(
    r"(^|/)(repro\w*|reproduce\w*|debug\w*|scratch\w*|tmp\w*|temp\w*|check_\w+|verify\w*|try_\w+|"
    r"poc\w*|issue_\d+\w*|\w+_repro\w*|\w+_scratch\w*|\w+_debug\w*|\w+_check\w*|\w+_verify\w*|\w+_poc\w*|\w+_bug\w*|nohup)\.(py|sh|txt|log|out|json)$|"
    r"\.(orig|rej|bak|swp|patch|diff)$|^tmp/"
)
_PYTEST_NOISE_RX = re.compile(
    r"^(?:={3,}|-{3,}|_{3,}|platform |cachedir:|rootdir:|configfile:|plugins:|collected \d+ item|"
    r"\s*File \".*(?:_pytest|pluggy|pytest)/|\s*in _pytest|\s*in pluggy)"
)
_FAILED_NODE_RX = re.compile(r"^FAILED\s+([^\s]+)", re.M)


def _workspace_env(root: str) -> dict[str, str]:
    """Prepend /workspace/src, /workspace/lib, and /workspace to PYTHONPATH so site-packages wheels never shadow edits."""
    paths: list[str] = []
    for dname in ("src", "lib"):
        cand = os.path.join(root, dname)
        if os.path.isdir(cand) and cand not in paths:
            paths.append(cand)
    if root not in paths:
        paths.append(root)
    old_pp = os.environ.get("PYTHONPATH", "")
    if old_pp:
        paths.append(old_pp)
    return {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONPATH": os.pathsep.join(paths)}


def _prune_untracked_scratch(root: str) -> None:
    try:
        r = subprocess.run(
            ["git", "status", "--porcelain=v1"],
            cwd=root,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=5,
        )
        for line in r.stdout.splitlines():
            if line.startswith("?? "):
                path = line[3:].strip()
                if SCRATCH.search(path):
                    p = os.path.join(root, path)
                    if os.path.isfile(p):
                        try:
                            os.remove(p)
                        except OSError:
                            pass
    except Exception:
        pass


def compress_traceback(raw: str) -> str:
    """Strip pytest header/plugin noise while preserving both the primary assertion and final summary."""
    kept: list[str] = []
    for ln in raw.splitlines():
        s = ln.strip()
        if not s:
            continue
        if _PYTEST_NOISE_RX.match(s):
            if "short test summary" in s or "passed" in s or "failed" in s or "FAILURES" in s:
                kept.append(ln)
            continue
        kept.append(ln)
    out = "\n".join(kept)
    if len(out) > MAX_OUT_CHARS:
        head_n = MAX_OUT_CHARS // 2
        tail_n = MAX_OUT_CHARS - head_n - 20
        out = out[:head_n] + "\n...[trimmed]...\n" + out[-tail_n:]
    return out


def extract_failure_frame(raw: str) -> str:
    """Extract the primary file:line failure location from pytest output."""
    m = re.search(r"([^\s:]+\.py):(\d+):\s*(.+)", raw)
    if m:
        return f"{m.group(1)}:{m.group(2)} -> {m.group(3).strip()[:100]}"
    return ""


def _record_recap(root: str, item: str) -> str:
    try:
        tr_dir = os.path.join(TOOLS_DIR or os.path.join(root, ".git", "swe"), "traces")
        os.makedirs(tr_dir, exist_ok=True)
        r_file = os.path.join(tr_dir, "recap.txt")
        existing: list[str] = []
        if os.path.isfile(r_file):
            with open(r_file, encoding="utf-8", errors="replace") as fh:
                existing = [ln.strip() for ln in fh if ln.strip()]
        if not existing or existing[-1] != item:
            existing.append(item)
        with open(r_file, "w", encoding="utf-8") as fh:
            fh.write("\n".join(existing[-6:]) + "\n")
        return " ; ".join(existing[-4:])[:280]
    except OSError:
        return ""


def _update_test_delta(root: str, target: str, returncode: int, raw_out: str) -> str:
    """Loop L5: Track Before/After Test-Delta across runs to distinguish regressions from pre-existing failures."""
    tr_dir = os.path.join(TOOLS_DIR or os.path.join(root, ".git", "swe"), "traces")
    delta_file = os.path.join(tr_dir, "test_delta.json")
    failed_nodes = sorted(set(_FAILED_NODE_RX.findall(raw_out)))
    prev_failed: list[str] = []
    try:
        if os.path.isfile(delta_file):
            data = json.loads(open(delta_file, encoding="utf-8").read())
            prev_failed = list(data.get(target, {}).get("failed", []))
        else:
            data = {}
    except Exception:
        data = {}
    data[target] = {"rc": returncode, "failed": failed_nodes}
    try:
        os.makedirs(tr_dir, exist_ok=True)
        with open(delta_file, "w", encoding="utf-8") as fh:
            json.dump(data, fh)
    except OSError:
        pass
    if returncode == 0 and prev_failed:
        return f"\n[TEST-DELTA: FIXED {len(prev_failed)} previously failing test(s)]"
    if returncode != 0 and prev_failed:
        new_fail = [n for n in failed_nodes if n not in prev_failed]
        if new_fail:
            return f"\n[TEST-DELTA: {len(new_fail)} NEW regression(s): {', '.join(new_fail[:3])}]"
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
    env = _workspace_env(root)
    cmd = [sys.executable, "-m", "pytest", "--tb=short", "--no-header", "-o", "addopts=", *args]
    try:
        r = subprocess.run(cmd, cwd=root, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=TEST_TIMEOUT_S)
        if r.returncode in (2, 4):
            fallback = [sys.executable, "-m", "pytest", "--tb=short", "--no-header", *args]
            r = subprocess.run(fallback, cwd=root, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=TEST_TIMEOUT_S)
        _prune_untracked_scratch(root)
        raw = r.stdout or ""
        out = compress_traceback(raw)
        print(out)
        target_label = next((a for a in args if a.endswith(".py")), args[0])
        delta_note = _update_test_delta(root, target_label, r.returncode, raw)
        if delta_note:
            print(delta_note)
        if r.returncode != 0:
            frame = extract_failure_frame(raw)
            if frame:
                print(f"\n[FAILURE FRAME: {frame}]")
            print("[OUTDATED-TEST GUARD: if this test explicitly asserts the OLD buggy behavior requested to change, do NOT revert your fix.]")
        recap = _record_recap(root, f"test {target_label}={'PASS' if r.returncode == 0 else f'RC{r.returncode}'}")
        if recap:
            print(f"[RECAP: {recap}]")
        alarm = _empty_patch_alarm(root)
        if alarm:
            print(alarm)
        return r.returncode
    except subprocess.TimeoutExpired:
        print(f"TIMEOUT: pytest exceeded {TEST_TIMEOUT_S}s. Narrow with -k <test_name> or proceed to finalize.py.")
        return 124


if __name__ == "__main__":
    sys.exit(main())
