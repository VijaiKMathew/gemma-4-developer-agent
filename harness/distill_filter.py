"""Hygiene filter for SWE trajectories destined for LoRA distillation.

Implements the rules in docs/playbooks/SMALL_MODEL_BONUS_PLAYBOOK.md:
  1. Cut every trajectory at the first action that reads outside /workspace
     (the public ``wheels/`` lane leaks upstream fixes, e.g. rich-15.0.0).
  2. Exclude tasks that resolve under an empty patch (empty-resolves list).
  3. Keep only trajectories whose final patch is non-empty and touches source
     files only (tests/, conftest.py, pytest.ini, pyproject.toml, setup.cfg,
     tox.ini changes are discarded together with a protected-only patch).
  4. Drop trajectories stuck in identical-call loops (> ``--max-loop`` repeats).

    uv run python -m harness.distill_filter --in data/distill/raw.jsonl \
        --empty data/distill/empty_resolves.json --out data/distill/clean.jsonl
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

PROTECTED = re.compile(r"(?:^|[/\s])(?:tests?/|test_[^/]*\.py$|[^/]*_test\.py$|conftest\.py$|pytest\.ini$|pyproject\.toml$|setup\.cfg$|tox\.ini$)")
# Leak lanes: reads that can expose upstream fixes for the package under test.
# /opt (testbed conda interpreters), /tmp (scratch) and bare "/" are deliberately
# not flagged - they appear in legitimate testbed observations (pytest banners).
OUTSIDE = re.compile(r"(?:^|[\s;&|=('\"])(/(?:wheels|kaggle|usr|etc|root|home)\b[^\"'\s]*|/(?:site|dist)-packages/[^\s\"']+)|(?:(?:find|ls|cat|less|head|tail|grep|rg)\s+(?:-[A-Za-z]+\s+)*-?(?:\s*)?/ )")


def _args_of(message: dict) -> list[str]:
    """Flatten every tool-call argument value of one message into strings."""
    out = []
    for c in message.get("tool_calls") or []:
        fn = c.get("function") or {}
        raw = fn.get("arguments")
        if isinstance(raw, str):
            try:
                raw = json.loads(raw)
            except json.JSONDecodeError:
                out.append(raw)
                continue
        if isinstance(raw, dict):
            out.extend(str(v) for v in raw.values())
        elif isinstance(raw, str):
            out.append(raw)
    return out


def leak_index(messages: list[dict]) -> int:
    """Message index of the first tool argument that references a path outside /workspace."""
    for i, m in enumerate(messages):
        for v in _args_of(m):
            for span in OUTSIDE.finditer(v):
                p = span.group(1)
                if p is None:  # second branch: the find/ls/cat-on-root pattern itself is the hit
                    return i
                if p.startswith("//"):
                    continue
                return i  # any absolute workspace-external reference is a leak lane
    return -1


def loop_index(messages: list[dict], max_loop: int) -> int:
    """Index of the first message in an identical-tool-call run longer than max_loop."""
    first: dict[tuple[str, str], int] = {}
    seen: Counter[tuple[str, str]] = Counter()
    for i, m in enumerate(messages):
        for c in m.get("tool_calls") or []:
            fn = c.get("function") or {}
            key = (str(fn.get("name")), str(fn.get("arguments")))
            first.setdefault(key, i)
            seen[key] += 1
            if seen[key] > max_loop:
                return first[key]
    return -1


def patch_files(patch: str) -> list[str]:
    return re.findall(r"^\+\+\+ (?:b/)?(\S+)", patch, re.MULTILINE)


def kit_messages(t: dict) -> list[list[dict]]:
    """Message blocks of a serving-and-lora-verification-kit row.

    Kit rows are not OpenAI-shaped: external tiers store `messages` (plus
    `rendered_history`), native tiers store pre-rendered SFT examples where each
    `sft_examples[i].request.messages` is one chat step. Every block is scanned;
    a hit in any block drops the whole attempt.
    """
    blocks = []
    if t.get("messages"):
        blocks.append(t["messages"])
    if t.get("rendered_history"):
        blocks.append([{"tool_calls": [{"function": {"name": "rendered_history", "arguments": str(t["rendered_history"])}}]}])
    for ex in t.get("sft_examples") or []:
        req = (ex or {})
        blocks.append((req.get("request") or {}).get("messages") or [])
    return [b for b in blocks if b]


def filter_trajectory(t: dict, empty_ids: set[str], max_loop: int) -> tuple[bool, str]:
    tid = str(t.get("instance_id") or t.get("id") or t.get("task_id") or "")
    if tid and tid in empty_ids:
        return False, f"{tid}: empty-patch-resolves task"
    msgs = t.get("messages") or []
    blocks = kit_messages(t)
    for bi, b in enumerate(blocks):
        li = leak_index(b)
        if li != -1:
            return False, f"{tid}: reads outside /workspace in block {bi} at step {li}"
    gi = loop_index(msgs, max_loop)
    if gi != -1:
        return False, f"{tid}: identical-call loop at message {gi}"
    patch = t.get("patch")
    if patch is None and "files_changed" not in t:
        # kit-native rows carry no standalone patch; their grader label is the record
        return True, f"{tid}: ok (kit row, no standalone patch field)"
    if patch is None:
        patch = ""
    files = t.get("files_changed") or patch_files(patch)
    if not files:
        return False, f"{tid}: empty or unknown patch"
    srcs = [p for p in files if not PROTECTED.search(p)]
    if not srcs:
        return False, f"{tid}: patch touches protected files only ({sorted(files)})"
    return True, f"{tid}: ok ({len(srcs)} source file(s))"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--in", dest="inp", type=Path, required=True)
    ap.add_argument("--empty", type=Path, default=None, help="json list of empty-patch-resolves instance ids")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--report", type=Path, default=None)
    ap.add_argument("--max-loop", type=int, default=2, help="drop a trajectory whose identical call count exceeds this (matches the >=3-identical stagnation rule)")
    a = ap.parse_args(argv)
    empty_ids = set(json.loads(a.empty.read_text(encoding="utf-8"))) if a.empty else set()
    kept: list[str] = []
    rejections: list[str] = []
    n = 0
    for line in a.inp.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        n += 1
        try:
            t = json.loads(line)
        except json.JSONDecodeError:
            rejections.append(f"line {n}: unparseable")
            continue
        ok, reason = filter_trajectory(t, empty_ids, a.max_loop)
        if ok:
            kept.append(json.dumps(t, ensure_ascii=False))
        else:
            rejections.append(reason)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text("\n".join(kept) + ("\n" if kept else ""), encoding="utf-8")
    report = {"input_lines": n, "kept": len(kept), "dropped": n - len(kept), "rejections": rejections[:100]}
    if a.report:
        a.report.write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(json.dumps({"kept": report["kept"], "dropped": report["dropped"], "input": n}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
