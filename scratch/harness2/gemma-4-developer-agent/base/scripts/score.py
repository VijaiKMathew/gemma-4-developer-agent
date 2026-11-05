#!/usr/bin/env python3
"""Deterministic repo gate scorer driven by harness2/profiles/<slug>.json."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

env_repo = os.environ.get("BRIDGE_REPO", "")
REPO_ROOT = Path(env_repo) if env_repo else None
if REPO_ROOT is None or not (REPO_ROOT / "harness2" / "profiles").is_dir():
    p = Path(__file__).resolve().parent
    REPO_ROOT = None
    while p != p.parent:
        if (p / "harness2" / "profiles").is_dir():
            REPO_ROOT = p
            break
        p = p.parent
    if REPO_ROOT is None:
        raise RuntimeError("cannot locate repo root: no harness2/profiles ancestor")
profile = json.loads((REPO_ROOT / "harness2" / "profiles" / (os.environ.get("BRIDGE_SLUG", REPO_ROOT.name) + ".json")).read_text(encoding="utf-8"))
OUT = Path(sys.argv[1]).resolve()
task_id = os.environ.get("BRIDGE_TASK_ID") or profile["tasks"][0]["id"]
task = next((t for t in profile["tasks"] if t["id"] == task_id), None)
cmd = list(task.get("cmd") or profile["score_cmd"])

proc = subprocess.run(cmd, cwd=REPO_ROOT, capture_output=True, text=True, timeout=int(os.environ.get("BRIDGE_TIMEOUT", "900")))
tail = "\n".join((proc.stdout or "").splitlines()[-30:])

score = 1.0 if proc.returncode == 0 else 0.0
value = None
if profile.get("score_regex"):
    m = re.search(profile["score_regex"], proc.stdout or "")
    if m:
        try:
            value = float(m.group(1))
        except (IndexError, ValueError):
            value = None

OUT.mkdir(parents=True, exist_ok=True)
(OUT / "result.json").write_text(
    json.dumps({"task_id": task_id, "score": score, "value": value, "exit_code": proc.returncode, "detail": tail}, indent=2),
    encoding="utf-8",
)
print(tail)
raise SystemExit(0)
