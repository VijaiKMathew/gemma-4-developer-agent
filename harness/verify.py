"""Verify every frozen candidate: structure, official compile, and recorded sha."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

from harness import build_submission

ROOT = Path(__file__).resolve().parent.parent
CANDIDATES = ROOT / "candidates"


def main() -> int:
    failures = 0
    for man_path in sorted(CANDIDATES.glob("*/MANIFEST.json")):
        tag = man_path.parent.name
        manifest = json.loads(man_path.read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as td:
            try:
                info = build_submission.build(man_path.parent / "bundle", Path(td), "dev")
            except Exception as e:  # noqa: BLE001 - one failing candidate must not abort the audit of the rest
                print(f"{tag:>4}  FAIL  {type(e).__name__}: {e}")
                failures += 1
                continue
        ok = info["zip_sha256"] == manifest["zip_sha256"]
        print(
            f"{tag:>4}  {'OK' if ok else 'SHA MISMATCH'}  {info['zip_sha256'][:12]}  "
            f"{info['models']}  {info['worst_case_hours']} h  tools={len(info['official']['tools'])}"
        )
        failures += 0 if ok else 1
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
