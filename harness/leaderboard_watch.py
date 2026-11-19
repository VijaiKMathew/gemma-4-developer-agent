#!/usr/bin/env python3
"""Live Kaggle Leaderboard Watch & Rank Inspector.

Always downloads or fetches the latest live competition leaderboard from Kaggle
to verify current rank, score, team standings, and gap to Top-10.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import shutil
import subprocess
import tempfile
import zipfile
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
COMP = "gemma-4-developer-agent"
DEFAULT_USER = "vijaikm"
DEFAULT_TEAM = "VijaiKurianMathew"


def kaggle_cli(*args: str, timeout: int = 60) -> subprocess.CompletedProcess[str]:
    exe = shutil.which("kaggle")
    if not exe:
        raise RuntimeError("Kaggle CLI not installed or not in PATH.")
    return subprocess.run([exe, *args], capture_output=True, text=True, timeout=timeout, check=False)


@dataclass
class TeamStanding:
    rank: int
    team_id: str
    team_name: str
    last_submission_date: str
    score: float
    submission_count: int
    members: list[str]


def fetch_live_leaderboard(competition: str = COMP, save_copy: bool = True) -> list[TeamStanding]:
    """Download live leaderboard archive from Kaggle and parse team standings."""
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        # 1. Download live leaderboard zip via kaggle competitions leaderboard --download
        res = kaggle_cli("competitions", "leaderboard", competition, "--download", "-p", str(tmp_path), timeout=120)
        if res.returncode != 0:
            raise RuntimeError(f"Failed to download live leaderboard from Kaggle: {res.stderr or res.stdout}")

        # Find downloaded zip
        zips = list(tmp_path.glob("*.zip"))
        if not zips:
            raise RuntimeError(f"No zip found in download path: {res.stdout}")
        lb_zip = zips[0]

        standings: list[TeamStanding] = []
        with zipfile.ZipFile(lb_zip) as z:
            csv_names = [n for n in z.namelist() if n.endswith(".csv")]
            if not csv_names:
                raise RuntimeError(f"No CSV found in leaderboard zip {lb_zip.name}")
            csv_name = csv_names[0]

            if save_copy:
                # Optionally save a timestamped copy to data/raw or workspace root
                raw_dir = ROOT / "data" / "raw"
                if raw_dir.exists():
                    target = raw_dir / f"{competition}-publicleaderboard.csv"
                    z.extract(csv_name, raw_dir)
                    (raw_dir / csv_name).replace(target)

            with z.open(csv_name) as f:
                reader = csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig"))
                for row in reader:
                    members = [m.strip() for m in (row.get("TeamMemberUserNames") or "").split(",") if m.strip()]
                    try:
                        rank = int(row.get("Rank") or 0)
                    except ValueError:
                        rank = 0
                    try:
                        score = float(row.get("Score") or 0.0)
                    except ValueError:
                        score = 0.0
                    try:
                        subs = int(row.get("SubmissionCount") or 0)
                    except ValueError:
                        subs = 0

                    standings.append(
                        TeamStanding(
                            rank=rank,
                            team_id=str(row.get("TeamId") or ""),
                            team_name=str(row.get("TeamName") or ""),
                            last_submission_date=str(row.get("LastSubmissionDate") or ""),
                            score=score,
                            submission_count=subs,
                            members=members,
                        )
                    )

        # Sort standings by rank
        standings.sort(key=lambda s: s.rank if s.rank > 0 else 999999)
        return standings


def find_my_standing(
    standings: list[TeamStanding], username: str = DEFAULT_USER, team_name: str = DEFAULT_TEAM
) -> TeamStanding | None:
    u_lower = username.lower()
    t_lower = team_name.lower()
    for s in standings:
        if any(m.lower() == u_lower for m in s.members):
            return s
        if s.team_name.lower() == t_lower:
            return s
    return None


def get_live_rank_report(
    competition: str = COMP, username: str = DEFAULT_USER, team_name: str = DEFAULT_TEAM
) -> dict[str, Any]:
    """Inspect live leaderboard and return detailed metrics."""
    standings = fetch_live_leaderboard(competition=competition, save_copy=True)
    my_standing = find_my_standing(standings, username=username, team_name=team_name)

    total_teams = len(standings)
    top_10 = standings[:10]
    top_score = top_10[0].score if top_10 else 0.0
    cutoff_top_10 = top_10[-1].score if len(top_10) >= 10 else top_score

    # Score frequency
    score_dist: dict[str, int] = {}
    for s in standings:
        key = f"{s.score:.2f}"
        score_dist[key] = score_dist.get(key, 0) + 1

    report: dict[str, Any] = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "competition": competition,
        "total_teams": total_teams,
        "top_score": top_score,
        "top_10_cutoff_score": cutoff_top_10,
        "my_standing": asdict(my_standing) if my_standing else None,
        "top_10": [asdict(t) for t in top_10],
        "score_distribution": dict(sorted(score_dist.items(), key=lambda kv: float(kv[0]), reverse=True)),
    }
    if my_standing:
        report["gap_to_top_10_score"] = round(cutoff_top_10 - my_standing.score, 4)
        report["percentile"] = round((1.0 - (my_standing.rank / total_teams)) * 100, 2)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Live Kaggle Leaderboard Watch & Rank Inspector")
    parser.add_argument("--user", default=DEFAULT_USER, help="Kaggle username to lookup (default: vijaikm)")
    parser.add_argument("--team", default=DEFAULT_TEAM, help="Team name to lookup (default: VijaiKurianMathew)")
    parser.add_argument("--json", action="store_true", help="Print json output")
    args = parser.parse_args()

    print(f"[*] Fetching LIVE leaderboard from Kaggle for '{COMP}'...")
    try:
        report = get_live_rank_report(username=args.user, team_name=args.team)
    except Exception as e:
        print(f"[-] Error fetching live leaderboard: {e}")
        return 1

    if args.json:
        print(json.dumps(report, indent=2))
        return 0

    print("\n" + "=" * 65)
    print(f"  LIVE KAGGLE LEADERBOARD REPORT: {report['competition']}")
    print(f"  Updated: {report['timestamp_utc']} | Total Teams: {report['total_teams']}")
    print("=" * 65)

    my = report.get("my_standing")
    if my:
        print(f"\n[+] YOUR LIVE STANDING:")
        print(f"    Team Name:       {my['team_name']} (ID: {my['team_id']})")
        print(f"    Members:         {', '.join(my['members'])}")
        print(f"    Current Rank:    #{my['rank']:,} / {report['total_teams']:,} (Top {100 - report['percentile']:.1f}%)")
        print(f"    Public Score:    {my['score']:.2f} (~{round(my['score'] * 58)} / 58 tasks solved)")
        print(f"    Submissions:     {my['submission_count']}")
        print(f"    Last Sub Date:   {my['last_submission_date']}")
        print(f"    Gap to Top-10:   {report['gap_to_top_10_score']:+.2f} score points (~{round(report['gap_to_top_10_score'] * 58)} tasks)")
    else:
        print(f"\n[-] Team '{args.team}' / user '{args.user}' not found on active leaderboard.")

    print(f"\n[+] TOP-10 BENCHMARK (Cutoff: {report['top_10_cutoff_score']:.2f}):")
    print(f"    {'Rank':<6} {'Score':<8} {'Subs':<6} {'Team Name'}")
    print(f"    {'-'*4} {'-'*6} {'-'*4} {'-'*30}")
    for t in report["top_10"]:
        print(f"    #{t['rank']:<5} {t['score']:<8.2f} {t['submission_count']:<6} {t['team_name']}")

    print(f"\n[+] SCORE CONCENTRATION:")
    for score, count in list(report["score_distribution"].items())[:8]:
        bar = "█" * min(40, count // 30)
        marker = " <--- (YOU)" if my and f"{my['score']:.2f}" == score else ""
        print(f"    {score}: {count:>5} teams {bar}{marker}")

    print("=" * 65 + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
