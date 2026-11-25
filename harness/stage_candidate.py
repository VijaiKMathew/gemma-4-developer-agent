#!/usr/bin/env python3
"""Stage a candidate bundle into submission/ with atomic tracking and preflight verification.

Usage:
    uv run python -m harness.stage_candidate --tag S51
    uv run python -m harness.stage_candidate --tag S50 --dry-run
"""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CANDIDATES = ROOT / "candidates"
SUBMISSION = ROOT / "submission"
TAG_BREADCRUMB = ROOT / "build" / ".active_candidate_tag"


def stage(tag: str, dry_run: bool = False) -> int:
    tag = tag.upper().strip()
    cand_dir = CANDIDATES / tag
    if not cand_dir.is_dir():
        # Check subdirectories
        matches = list(CANDIDATES.glob(f"**/{tag}"))
        if matches:
            cand_dir = matches[0]
        else:
            print(f"❌ Error: Candidate {tag} not found under {CANDIDATES}")
            return 1

    bundle_dir = cand_dir / "bundle"
    src_dir = bundle_dir if bundle_dir.is_dir() else cand_dir

    # Verify essential files
    required = ["agent.yaml", "prompts/system.md"]
    missing = [req for req in required if not (src_dir / req).is_file()]
    if missing:
        print(f"❌ Error: Candidate {tag} missing required files: {missing}")
        return 1

    print(f"🚀 Staging Candidate {tag} from: {src_dir}")
    if dry_run:
        print(f"✨ [Dry-Run] Would copy files into: {SUBMISSION}")
        print(f"✨ [Dry-Run] Would write active tag '{tag}' to: {TAG_BREADCRUMB}")
        return 0

    # Clean existing submission contents
    SUBMISSION.mkdir(parents=True, exist_ok=True)
    for item in SUBMISSION.iterdir():
        if item.name.startswith(".git"):
            continue
        if item.is_dir():
            shutil.rmtree(item)
        else:
            item.unlink()

    # Copy files
    for item in src_dir.iterdir():
        if item.name == "MANIFEST.json" or item.name.startswith("."):
            continue
        target = SUBMISSION / item.name
        if item.is_dir():
            shutil.copytree(item, target)
        else:
            shutil.copy2(item, target)

    TAG_BREADCRUMB.write_text(f"{tag}\n", encoding="utf-8")
    print(f"✅ Successfully staged Candidate {tag} into {SUBMISSION}")
    print(f"📌 Active tag recorded: {tag}")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tag", required=True, help="Candidate tag to stage into submission/ (e.g. S50, S51)")
    ap.add_argument("--dry-run", action="store_true", help="Inspect what would be staged without modifying files")
    args = ap.parse_args(argv)
    return stage(args.tag, args.dry_run)


if __name__ == "__main__":
    sys.exit(main())
