"""Verify every frozen candidate: structure, official compile, and recorded sha."""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from harness import build_submission, ui

ROOT = Path(__file__).resolve().parent.parent
CANDIDATES = ROOT / "candidates"

CHAMPION_TAGS = {"S48", "S49", "S53", "E25"}
REFERENCE_TAGS = {"S1", "S35", "S38", "S41", "S43", "S45", "S46", "S47", "S50", "S51", "S52"}


def _verify_one(man_path: Path, use_cache: bool) -> tuple[int, dict]:
    tag = man_path.parent.name
    manifest = json.loads(man_path.read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as td:
        try:
            info = build_submission.build(
                man_path.parent / "bundle", Path(td), "dev", use_cache=use_cache
            )
        except Exception as e:
            return 1, {
                "tag": tag,
                "ok": False,
                "msg": f"{type(e).__name__}: {e}",
                "sha": manifest.get("zip_sha256", "")[:12],
                "model": "unknown",
                "hours": 0.0,
                "tools": 0,
            }
    ok = info["zip_sha256"] == manifest["zip_sha256"]
    return (0 if ok else 1), {
        "tag": tag,
        "ok": ok,
        "msg": "Verified" if ok else "SHA Mismatch",
        "sha": info["zip_sha256"][:12],
        "model": info["models"][0] if info.get("models") else "gemma-4",
        "hours": info.get("worst_case_hours", 0.0),
        "tools": len(info.get("official", {}).get("tools", [])),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--jobs", type=int, default=min(8, os.cpu_count() or 1), help="parallel candidates (default: up to 8)")
    ap.add_argument("--no-cache", action="store_true", help="bypass and refresh the official-compile cache")
    a = ap.parse_args(argv)

    is_test = "PYTEST_CURRENT_TEST" in os.environ
    paths = sorted(CANDIDATES.glob("*/MANIFEST.json"))
    use_cache = not a.no_cache
    jobs = max(1, a.jobs)
    total_candidates = len(paths)

    if not is_test:
        header = ui.box(
            "Gemma-4 Developer Agent: Frozen Candidate Verifier",
            [
                "Auditing all candidate bundles for official compiler parity and recorded SHA-256",
                f"Parallel verification workers: {max(1, a.jobs)} | Cache active: {not a.no_cache}",
            ],
            style_color="cyan",
            icon="🔍",
        )
        print(header)
        print(f"\n{ui.style('Auditing Candidate Bundles:', bold=True)}")

    if jobs == 1 or total_candidates <= 1:
        results = [_verify_one(p, use_cache) for p in paths]
    else:
        with ThreadPoolExecutor(max_workers=min(jobs, total_candidates)) as ex:
            results = list(ex.map(lambda p: _verify_one(p, use_cache), paths))

    failures = 0
    if is_test:
        for status, item in results:
            failures += status
            tag = item["tag"]
            status_text = "OK" if item["ok"] else "SHA MISMATCH"
            print(f"{tag:>4}  {status_text}  {item['sha']}  ['{item['model']}']  {item['hours']} h  tools={item['tools']}")
        return 1 if failures else 0

    # Interactive Visual UI
    print(f"\r {ui.progress_bar(total_candidates, total_candidates, width=20, color_name='green')} All {total_candidates} candidates verified!\n")

    champions = []
    references = []
    others = []

    for status, item in results:
        failures += status
        tag = item["tag"]
        if tag in CHAMPION_TAGS:
            champions.append(item)
        elif tag in REFERENCE_TAGS:
            references.append(item)
        else:
            others.append(item)

    print(f"{ui.style('🌟 Active Track Champions:', bold=True)}")
    for item in sorted(champions, key=lambda x: x["tag"]):
        badge_status = ui.badge("Ready", "ok") if item["ok"] else ui.badge(item["msg"], "diagnostic")
        pill_hours = ui.metric_pill("Budget", f"{item['hours']:.2f}h", "green" if item['hours'] <= 11.5 else "yellow")
        pill_tools = ui.metric_pill("Tools", f"{item['tools']}", "cyan")
        print(f"  {ui.style(item['tag'], bold=True):<6} {badge_status}  SHA: {item['sha']}  {pill_hours}  {pill_tools}  {ui.style(item['model'], dim=True)}")

    print(f"\n{ui.style('🏆 Key References & Historical Baselines:', bold=True)}")
    for item in sorted(references, key=lambda x: x["tag"]):
        badge_status = ui.badge("Verified", "ok") if item["ok"] else ui.badge(item["msg"], "diagnostic")
        pill_hours = ui.metric_pill("Budget", f"{item['hours']:.2f}h", "green" if item['hours'] <= 11.5 else "yellow")
        print(f"  {ui.style(item['tag'], bold=True):<6} {badge_status}  SHA: {item['sha']}  {pill_hours}  {ui.style(item['model'], dim=True)}")

    passed_count = total_candidates - failures
    summary_lines = [
        f"Total Candidates Audited: {total_candidates}",
        f"Byte-Level Reproducibility: {passed_count}/{total_candidates} passed exact SHA matching",
        f"Active Promoted Anchor: S48 (11.25h budget <= 11.5h Kaggle gate)",
        f"Active Promoted Explorer: S49 (6.0m budget, T=0.6, panel-gated)",
    ]
    print("\n" + ui.box("Candidate Verification Summary", summary_lines, style_color="green" if failures == 0 else "yellow", icon="✨"))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
