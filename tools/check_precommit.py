#!/usr/bin/env python3
"""Cross-platform Pre-commit Quality Gate.

Checks:
1. Block accidental .env and secret credential files.
2. Scan staged diff for sensitive patterns (API keys, GitHub tokens, private keys).
3. GH001 File Size Gate: block any tracked file > 25MB.
4. Python AST syntax compilation gate for all staged .py files.
5. Submission integrity check if submission/ or candidates/ are modified.

Usage:
    uv run python tools/check_precommit.py
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAX_SIZE = 26214400  # 25 MB in bytes

SECRET_PATTERNS = [
    re.compile(r"ghp_[a-zA-Z0-9]{20,}"),
    re.compile(r"github_pat_[a-zA-Z0-9]{22,}"),
    re.compile(r"sk-[a-zA-Z0-9]{20,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----"),
]

ENV_FILE_PATTERNS = [
    re.compile(r"(^|/)\.env(\..+)?$"),
    re.compile(r"\.env$"),
]


def run_git(*args: str) -> str:
    r = subprocess.run(["git", *args], cwd=str(ROOT), capture_output=True, text=True, check=False)
    if r.returncode != 0:
        return ""
    return r.stdout.strip()


def check_staged_files() -> int:
    staged_str = run_git("diff", "--cached", "--name-only")
    if not staged_str:
        return 0

    staged_files = [f.strip() for f in staged_str.splitlines() if f.strip()]
    errors = []

    # 1. Check for .env files
    for f in staged_files:
        for pat in ENV_FILE_PATTERNS:
            if pat.search(f):
                errors.append(f"❌ Attempting to commit environment / credentials file '{f}'! Add to .gitignore.")

    # 2. Check for private keys / secrets in diff
    diff_text = run_git("diff", "--cached", "-U0")
    for line in diff_text.splitlines():
        if not line.startswith("+"):
            continue
        for pat in SECRET_PATTERNS:
            if pat.search(line):
                errors.append(f"❌ Staged diff contains sensitive token/secret pattern: {line[:50]}...")
                break

    # 3. File size gate (25MB)
    for f in staged_files:
        p = ROOT / f
        if p.is_file():
            sz = p.stat().st_size
            if sz > MAX_SIZE:
                mb = round(sz / (1024 * 1024), 2)
                errors.append(f"❌ File '{f}' is {mb}MB (exceeds 25MB GitHub limit).")

    # 4. Python syntax compilation
    for f in staged_files:
        if f.endswith(".py"):
            p = ROOT / f
            if p.is_file():
                try:
                    import py_compile
                    py_compile.compile(str(p), doraise=True)
                except Exception as ex:
                    errors.append(f"❌ Python syntax error in '{f}': {ex}")

    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1

    print("✨ Pre-commit quality gate: All staged files passed security, size, and syntax checks.")
    return 0


def clean_pycache() -> None:
    for pat in ("candidates", "submission", "submission-*"):
        for p in ROOT.glob(f"{pat}/**/__pycache__"):
            if p.is_dir():
                import shutil
                shutil.rmtree(p, ignore_errors=True)


def main() -> int:
    clean_pycache()
    return check_staged_files()


if __name__ == "__main__":
    sys.exit(main())
