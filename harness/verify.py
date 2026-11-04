"""Verify every frozen candidate: structure, official compile, and recorded sha."""

from __future__ import annotations

import argparse
import json
import os
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from harness import build_submission

ROOT = Path(__file__).resolve().parent.parent
CANDIDATES = ROOT / "candidates"


def _verify_one(man_path: Path, use_cache: bool) -> tuple[int, str]:
    tag = man_path.parent.name
    manifest = json.loads(man_path.read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as td:
        try:
            info = build_submission.build(
                man_path.parent / "bundle", Path(td), "dev", use_cache=use_cache
            )
        except Exception as e:  # noqa: BLE001 - one failing candidate must not abort the audit of the rest
            return 1, f"{tag:>4}  FAIL  {type(e).__name__}: {e}"
    ok = info["zip_sha256"] == manifest["zip_sha256"]
    line = (
        f"{tag:>4}  {'OK' if ok else 'SHA MISMATCH'}  {info['zip_sha256'][:12]}  "
        f"{info['models']}  {info['worst_case_hours']} h  tools={len(info['official']['tools'])}"
    )
    return 0 if ok else 1, line


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--jobs", type=int, default=min(8, os.cpu_count() or 1), help="parallel candidates (default: up to 8)")
    ap.add_argument("--no-cache", action="store_true", help="bypass and refresh the official-compile cache")
    a = ap.parse_args(argv)

    paths = sorted(CANDIDATES.glob("*/MANIFEST.json"))
    use_cache = not a.no_cache
    jobs = max(1, a.jobs)
    if jobs == 1 or len(paths) <= 1:
        results = [_verify_one(p, use_cache) for p in paths]
    else:
        with ThreadPoolExecutor(max_workers=min(jobs, len(paths))) as ex:
            results = list(ex.map(lambda p: _verify_one(p, use_cache), paths))

    failures = 0
    for status, line in results:
        print(line)
        failures += status
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
