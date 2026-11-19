#!/usr/bin/env python3
"""Check Secrets Integrity Gate.

Scans the repository to ensure no private credentials, API keys, bearer tokens,
or private access tokens have been leaked or committed.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

SECRET_PATTERNS = [
    (re.compile(r"(?i)(?:api_key|apikey|secret_key|private_key)\s*[:=]\s*['\"][0-9a-zA-Z\-_]{20,}['\"]"), "API Key assignment"),
    (re.compile(r"ghp_[0-9a-zA-Z]{36}"), "GitHub Personal Access Token"),
    (re.compile(r"hf_[0-9a-zA-Z]{34,}"), "HuggingFace Token"),
    (re.compile(r"AIza[0-9A-Za-z\-_]{35}"), "Google Cloud / Gemini API Key"),
    (re.compile(r"-----BEGIN (?:RSA|OPENSSH|EC|DSA)? PRIVATE KEY-----"), "Private Key Header"),
]

EXCLUDE_DIRS = {".git", ".venv", ".mypy_cache", ".pytest_cache", ".ruff_cache", "__pycache__", "data/wheels"}

def main() -> int:
    print("=== RUNNING REPOSITORY INTEGRITY GATE: check_secrets.py ===")
    leak_found = False

    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        # Skip excluded dirs
        if any(part in EXCLUDE_DIRS for part in path.parts):
            continue
        if path.suffix in {".pyc", ".png", ".jpg", ".zip", ".safetensors", ".parquet"}:
            continue

        try:
            content = path.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue

        for pat, desc in SECRET_PATTERNS:
            match = pat.search(content)
            if match:
                # Exclude known false positives in tests or docs
                matched_text = match.group(0)
                if "fake" in matched_text.lower() or "example" in matched_text.lower() or "test" in matched_text.lower():
                    continue
                print(f"[SECURITY ALERT] Possible {desc} found in {path.relative_to(ROOT)}: {matched_text[:15]}...")
                leak_found = True

    if leak_found:
        print("[FAIL] check_secrets.py: Potential secret leak detected!")
        return 1
    else:
        print("[SUCCESS] check_secrets.py: Clean. Zero credential leaks detected.")
        return 0

if __name__ == "__main__":
    sys.exit(main())
