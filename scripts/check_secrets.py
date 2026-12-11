#!/usr/bin/env python3
"""Check Secrets Integrity Gate.

Scans the repository to ensure no private credentials, API keys, bearer tokens,
or private access tokens have been leaked or committed.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from harness import ui

SECRET_PATTERNS = [
    (re.compile(r"(?i)(?:api_key|apikey|secret_key|private_key)\s*[:=]\s*['\"][0-9a-zA-Z\-_]{20,}['\"]"), "API Key assignment"),
    (re.compile(r"ghp_[0-9a-zA-Z]{36}"), "GitHub Personal Access Token"),
    (re.compile(r"hf_[0-9a-zA-Z]{34,}"), "HuggingFace Token"),
    (re.compile(r"AIza[0-9A-Za-z\-_]{35}"), "Google Cloud / Gemini API Key"),
    (re.compile(r"-----BEGIN (?:RSA|OPENSSH|EC|DSA)? PRIVATE KEY-----"), "Private Key Header"),
]

EXCLUDE_DIRS = {
    ".git", ".venv", ".mypy_cache", ".pytest_cache", ".ruff_cache",
    "__pycache__", "data", "build", "archive", "node_modules", "graphify-out", "third_party"
}


def main() -> int:
    header = ui.box(
        "Gemma-4 Developer Agent: Secret & Security Scanner",
        [
            "Scanning repository tree for exposed API keys, tokens, and private credentials",
            "Monitored patterns: GitHub PATs, HuggingFace tokens, Gemini/GCP keys, Private RSA",
        ],
        style_color="cyan",
        icon="🛡️",
    )
    print(header)

    leak_found = False
    files_scanned = 0
    scannable_files = []

    for root, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in EXCLUDE_DIRS and not d.startswith(".")]
        for f in files:
            path = Path(root) / f
            if path.suffix in {".pyc", ".png", ".jpg", ".zip", ".safetensors", ".parquet", ".csv"}:
                continue
            scannable_files.append(path)

    total_files = len(scannable_files)
    for idx, path in enumerate(scannable_files, 1):
        try:
            content = path.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        files_scanned += 1

        for pat, desc in SECRET_PATTERNS:
            match = pat.search(content)
            if match:
                matched_text = match.group(0)
                if "fake" in matched_text.lower() or "example" in matched_text.lower() or "test" in matched_text.lower():
                    continue
                rel_path = path.relative_to(ROOT)
                print(f"\n{ui.badge(f'Security Notice: Possible {desc} in {rel_path}', 'diagnostic')}")
                print(f"      {ui.style('Matched token prefix:', fg=ui.YELLOW)} {matched_text[:15]}...")
                leak_found = True

    # Progress Summary
    print(f"\n {ui.progress_bar(files_scanned, total_files, width=24, prefix='Scanned Files:', color_name='green')}  {ui.badge(f'{files_scanned} files inspected', 'ok')}")

    if leak_found:
        print("\n" + ui.box("Security Gate Verdict", ["Potential credential leak detected! Please review and scrub matches above."], style_color="yellow", icon="🛑"))
        return 1
    else:
        verdict_lines = [
            f"Scanned {files_scanned} files across repository workspace",
            "Zero private API keys, PATs, or RSA private keys detected",
            "Status: Safe for public Git commits and Kaggle submissions",
        ]
        print("\n" + ui.box("Security Clearance Verified", verdict_lines, style_color="green", icon="✨"))
        return 0


if __name__ == "__main__":
    sys.exit(main())
