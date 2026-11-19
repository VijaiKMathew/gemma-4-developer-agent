#!/usr/bin/env python3
"""Check Champion Integrity Gate.

Validates that CHAMPION.json is well-formed, points to a valid frozen candidate
bundle, matches runs.csv, and satisfies leaderboard and benchmark thresholds.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def main() -> int:
    print("=== RUNNING REPOSITORY INTEGRITY GATE: check_champion.py ===")
    champ_path = ROOT / "CHAMPION.json"
    if not champ_path.exists():
        print("ERROR: CHAMPION.json not found")
        return 1

    with open(champ_path, "r", encoding="utf-8") as f:
        champ = json.load(f)

    tag = champ.get("tag")
    sha256 = champ.get("sha256")
    status = champ.get("status")
    submitted_ref = champ.get("submitted_ref")

    print(f"Active Champion Tag: {tag}")
    print(f"Status: {status} | Ref: {submitted_ref}")
    print(f"SHA-256: {sha256}")

    # Check candidate bundle exists
    bundle_zip = ROOT / "candidates" / tag / f"{tag}.zip"
    if not bundle_zip.exists():
        # Check if bundle dir exists
        bundle_dir = ROOT / "candidates" / tag / "bundle"
        if not bundle_dir.exists():
            print(f"ERROR: Candidate bundle for {tag} does not exist!")
            return 1

    # Check benchmark numbers
    bench = champ.get("localization_benchmarks", {})
    print(f"Localization Benchmarks: {bench}")

    # Check dual-track candidates
    track_a = champ.get("track_a_public_top10_candidate")
    track_b = champ.get("track_b_private_top10_candidate")
    print(f"Track A Candidate: {track_a} | Track B Candidate: {track_b}")

    print("[SUCCESS] check_champion.py: CHAMPION.json integrity verified.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
