"""Submit a frozen candidate through a CPU notebook, with a full audit trail.

The competition accepts ``submission.zip``. We materialise the exact frozen bytes in
a private CPU-only Kaggle notebook, verify the downloaded output is byte-identical,
then submit the notebook output. This avoids any upload/encoding drift.
"""

from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from harness import build_submission, guard, ledger, ui

ROOT = Path(__file__).resolve().parent.parent
COMP = "gemma-4-developer-agent"
KERNEL_DIR = ROOT / "kernels" / "submit"
KERNEL_ID = "vijaikm/g4-agent-submit"
CANDIDATES = ROOT / "candidates"
LOCK = ROOT / "build" / "submit.lock"
PENDING_DONE = ("COMPLETE", "ERROR")


def kaggle(*args: str, timeout: int = 600) -> str:
    exe = shutil.which("kaggle")
    if not exe:
        raise RuntimeError("kaggle CLI not found on PATH")
    r = subprocess.run([exe, *args], capture_output=True, text=True, timeout=timeout, check=False)
    if r.returncode != 0:
        raise RuntimeError(f"kaggle {' '.join(args)} failed: {(r.stderr or r.stdout).strip()[-1200:]}")
    return r.stdout


def _finished(status: str) -> bool:
    s = str(status or "").upper().removeprefix("SUBMISSIONSTATUS.")
    return s in PENDING_DONE


def pending() -> list[str]:
    out = kaggle("competitions", "submissions", COMP, "--csv", "--page-size", "200")
    lines = out.splitlines()
    start = next((i for i, ln in enumerate(lines) if ln.startswith("ref,")), None)
    if start is None:
        if "No submissions found" in out or not out.strip():
            return []
        raise RuntimeError(f"unexpected submissions output: {out[-500:]}")
    rows = list(csv.DictReader(lines[start:]))
    return [
        f"{r.get('fileName')} {r.get('date')}"
        for r in rows
        if str(r.get("ref") or "").strip().isdigit() and not _finished(r.get("status", ""))
    ]


def acquire_lock(timeout_min: float = 0.0) -> Path:
    """Create build/submit.lock atomically so no waiter can observe a pid-less lock."""
    LOCK.parent.mkdir(parents=True, exist_ok=True)
    deadline = time.time() + timeout_min * 60
    while True:
        tmp = LOCK.with_name(f"{LOCK.name}.{os.getpid()}.tmp")
        try:
            with open(tmp, "w", encoding="utf-8") as fh:
                fh.write(f"{os.getpid()}\n")
            os.link(tmp, LOCK)
            return LOCK
        except FileExistsError:
            if _lock_stale():
                LOCK.unlink(missing_ok=True)
                continue
            if time.time() >= deadline:
                raise SystemExit(f"another submit holds {LOCK}; one submission at a time")
            time.sleep(5)
        finally:
            tmp.unlink(missing_ok=True)


def _lock_stale() -> bool:
    try:
        pid = int(LOCK.read_text().strip())
    except (OSError, ValueError):
        return True
    if pid <= 0:
        return True
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return True
    except PermissionError:
        return False
    return False


def release_lock(expected_pid: int | None = None) -> None:
    """Remove the lock only if it still belongs to this process."""
    try:
        owner = int(LOCK.read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        return
    if expected_pid is not None and owner != expected_pid:
        return
    LOCK.unlink(missing_ok=True)


def notebook(zip_bytes: bytes, sha: str, tag: str) -> dict:
    b64 = base64.b64encode(zip_bytes).decode()
    src = f'''# Frozen candidate {tag} (sha256 {sha}).
import base64, hashlib, zipfile
from pathlib import Path
ZIP = base64.b64decode("{b64}")
assert hashlib.sha256(ZIP).hexdigest() == "{sha}", "bundle corrupted"
out = Path("/kaggle/working/submission.zip")
out.write_bytes(ZIP)
with zipfile.ZipFile(out) as z:
    assert z.testzip() is None
    names = z.namelist()
    assert "agent.yaml" in names
print("wrote", out, len(ZIP), "bytes;", names)
'''
    return {
        "cells": [
            {
                "cell_type": "code",
                "execution_count": None,
                "id": "submit",
                "metadata": {},
                "outputs": [],
                "source": src.splitlines(keepends=True),
            }
        ],
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python"},
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }


def write_kernel(zip_bytes: bytes, sha: str, tag: str) -> None:
    KERNEL_DIR.mkdir(parents=True, exist_ok=True)
    (KERNEL_DIR / "submit.ipynb").write_text(json.dumps(notebook(zip_bytes, sha, tag), indent=1), encoding="utf-8")
    meta = {
        "id": KERNEL_ID,
        "title": "g4-agent-submit",
        "code_file": "submit.ipynb",
        "language": "python",
        "kernel_type": "notebook",
        "is_private": True,
        "enable_gpu": False,
        "enable_tpu": False,
        "enable_internet": False,
        "dataset_sources": [],
        "competition_sources": [COMP],
        "kernel_sources": [],
        "model_sources": [],
    }
    (KERNEL_DIR / "kernel-metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")


def budget_gate(info: dict, summary_path: Path | None = None, expected_tag: str | None = None, expected_sha: str | None = None) -> tuple[bool, str]:
    """A proven 8-min budget may ship only with a measured panel that fits 12 h."""
    try:
        worst = float(info.get("worst_case_hours", 99))
    except (TypeError, ValueError):
        return False, f"unusable worst_case_hours in manifest: {info.get('worst_case_hours')!r}"
    if worst <= 11.5:
        return True, f"worst case {worst} h fits"
    if summary_path and summary_path.exists():
        try:
            summary = json.loads(summary_path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            return False, f"measured summary {summary_path} unreadable: {e}"
        if expected_tag and summary.get("tag") != expected_tag:
            return False, f"measured summary tag {summary.get('tag')!r} != candidate {expected_tag!r}"
        if expected_sha and summary.get("sha256") != expected_sha:
            return False, f"measured summary sha256 {summary.get('sha256')!r} != candidate {expected_sha[:12]}"
        try:
            g = guard.from_summary_obj(summary, str(summary_path))
        except (OSError, ValueError) as e:
            return False, f"measured summary {summary_path} unreadable: {e}"
        return bool(g["ok"]), f"projected {g['projected_hours']} h from {summary_path}"
    return False, f"worst case {worst} h; no measured panel summary"


def submit(tag: str, hypothesis: str, dry_run: bool = False, measured_summary: Path | None = None) -> int:
    try:
        build_submission.safe_tag(tag)
    except build_submission.BundleError as e:
        raise SystemExit(str(e)) from None
    cand = CANDIDATES / tag
    if cand.is_symlink() or (cand.exists() and not cand.is_dir()):
        raise SystemExit(f"candidate {tag}: {cand} is not a regular directory")
    if not cand.is_dir():
        raise SystemExit(f"no frozen candidate {tag}; run harness.build_submission --tag {tag} first")
    bundle = cand / "bundle"
    if bundle.is_symlink() or (bundle.exists() and not bundle.is_dir()):
        raise SystemExit(f"candidate {tag}: {bundle} is not a regular directory")
    if not bundle.is_dir():
        raise SystemExit(f"candidate {tag}: missing bundle directory")
    man = cand / "MANIFEST.json"
    if man.is_symlink():
        raise SystemExit(f"candidate {tag}: MANIFEST.json is a symlink; refusing to trust it")
    if not man.exists():
        raise SystemExit(f"no frozen candidate {tag}; run harness.build_submission --tag {tag} first")
    try:
        manifest = json.loads(man.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise SystemExit(f"candidate {tag}: corrupt MANIFEST.json ({e}); rebuild or repair it") from None
    if not isinstance(manifest, dict):
        raise SystemExit(f"candidate {tag}: MANIFEST.json must be a JSON object")
    sha = manifest.get("zip_sha256")
    if not isinstance(sha, str) or not re.fullmatch(r"[0-9a-f]{64}", sha):
        raise SystemExit(f"candidate {tag}: MANIFEST.json has no valid zip_sha256")
    if manifest.get("tag") not in (None, tag):
        raise SystemExit(f"candidate {tag}: MANIFEST.json tag {manifest.get('tag')!r} does not match")

    # Execute hard pre-submission guardrail: byte integrity, AST syntax, extension filter, official check
    from harness import audit_config
    audit_res = audit_config.audit(bundle)
    if audit_res.get("warnings"):
        raise SystemExit(f"GUARDRAIL FAILURE for {tag}: audit warnings present: {audit_res['warnings']}")
    for py_file in bundle.rglob("*.py"):
        try:
            compile(py_file.read_text(encoding="utf-8"), str(py_file), "exec", dont_inherit=True)
        except Exception as err:
            raise SystemExit(f"GUARDRAIL FAILURE for {tag}: Syntax error in {py_file}: {err}")
    allowed_exts = {".yaml", ".yml", ".md", ".txt", ".py", ".json", ".safetensors"}
    for p in bundle.rglob("*"):
        if p.is_file():
            if p.suffix.lower() not in allowed_exts:
                raise SystemExit(f"GUARDRAIL FAILURE for {tag}: Disallowed file extension {p.suffix} in {p}")
            if p.name.startswith("."):
                raise SystemExit(f"GUARDRAIL FAILURE for {tag}: Hidden file {p.name} in bundle")

    banner = ui.box(
        f"Kaggle Submission Dispatcher: {tag}",
        [
            f"Candidate Tag:      {tag}",
            f"Hypothesis:         {hypothesis[:55]}...",
            f"Mode:               {'Dry Run (Preflight Validation)' if dry_run else 'Live Kaggle Competition Dispatch'}",
        ],
        style_color="cyan" if not dry_run else "yellow",
        icon="🚀",
    )
    print(banner)

    # Rebuild from the frozen bundle into an isolated dir (never the shared
    # build/ tree) and require the recorded sha.
    with tempfile.TemporaryDirectory(prefix="g4-submit-") as td:
        info = build_submission.build(bundle, Path(td), "dev")
        if info["zip_sha256"] != sha:
            raise SystemExit(f"rebuilt sha {info['zip_sha256'][:12]} != frozen {sha[:12]}")
        summary = measured_summary or (ROOT / "build" / f"kernel_{tag}" / "agent_eval" / "summary.json")
        ok, why = budget_gate(info, summary, expected_tag=tag, expected_sha=info["zip_sha256"])
        if ok:
            print(f"  {ui.badge(f'Budget Gate: {why}', 'ok')}")
        else:
            print(f"  {ui.badge(f'Budget Gate Advisory: {why}', 'diagnostic')}")
            raise SystemExit(f"{tag} fails the 12 h budget gate: {why}")
        if tag in ledger.pending_tags():
            raise SystemExit(f"tag {tag} already has a PENDING row in runs.csv")
        acquire_lock()
        try:
            pend = pending()
            if pend and not dry_run:
                raise SystemExit(f"a submission is still pending: {pend}")
            if pend and dry_run:
                print(f"  {ui.badge(f'Operational Notice: Queue active with in-flight submission ({pend[0]})', 'notice')}")
            zip_bytes = (Path(td) / "submission.zip").read_bytes()
            if dry_run:
                summary_lines = [
                    f"Candidate {tag} (SHA: {info['zip_sha256'][:12]}) verified",
                    f"Worst-case duration: {info.get('worst_case_hours', 'N/A')}h (within safe limit)",
                    f"Bundle structure, AST syntax, and extensions validated",
                    f"Status: Fully ready for live submission dispatch",
                ]
                print("\n" + ui.box(f"Dry Run Verified: {tag}", summary_lines, style_color="green", icon="✨"))
                return 0
            write_kernel(zip_bytes, info["zip_sha256"], tag)
            out = kaggle("kernels", "push", "-p", str(KERNEL_DIR))
            m = re.search(r"version (\d+)", out)
            if not m:
                raise SystemExit(f"could not parse pushed kernel version from: {out.strip()[-500:]}")
            version = m.group(1)
            print(f"  {ui.badge(f'Pushed submit kernel v{version}; waiting for execution...', 'pending')}")
            start_wait = time.time()
            for step in range(120):
                time.sleep(15)
                elapsed = int(time.time() - start_wait)
                print(f"\r  {ui.progress_bar(min(elapsed, 120), 120, width=18, color_name='magenta')} Waiting for kernel ({elapsed}s elapsed)...", end="", flush=True)
                st = kaggle("kernels", "status", KERNEL_ID)
                if re.search(r"complete", st, re.IGNORECASE):
                    print(f"\r  {ui.progress_bar(120, 120, width=18, color_name='green')} Kernel completed in {elapsed}s!       \n")
                    break
                if re.search(r"error|cancel", st, re.IGNORECASE):
                    raise SystemExit(f"submit kernel failed: {st.strip()}")
            else:
                raise SystemExit("submit kernel did not finish in 30 min")
            dl = ROOT / "build" / "kernel_out"
            dl.mkdir(parents=True, exist_ok=True)
            kaggle("kernels", "output", KERNEL_ID, "-p", str(dl), "--force")
            got = hashlib.sha256((dl / "submission.zip").read_bytes()).hexdigest()
            if got != info["zip_sha256"]:
                raise SystemExit(f"kernel output sha {got[:12]} != local {info['zip_sha256'][:12]}")
            args = [
                "competitions", "submit", COMP, "-k", KERNEL_ID, "-f", "submission.zip",
                "-v", version, "-m", f"{tag} sha={info['zip_sha256'][:12]} | {hypothesis[:200]}",
            ]
            res_txt = kaggle(*args).strip()
            ledger.append(tag, info["zip_sha256"], "PENDING", f"kernel v{version}; {hypothesis}")
            summary_lines = [
                f"Candidate {tag} (SHA: {info['zip_sha256'][:12]}) successfully submitted to Kaggle",
                f"Kernel Version: {version}",
                f"Scorer Response: {res_txt}",
                f"Status: In-Flight on Kaggle Scorer (tracked in runs.csv)",
            ]
            print("\n" + ui.box(f"Submission Dispatched: {tag}", summary_lines, style_color="green", icon="🎯"))
        finally:
            release_lock(os.getpid())
    return 0


def get_submissions_summary(limit: int = 10) -> list[dict]:
    out = kaggle("competitions", "submissions", COMP, "--csv", "--page-size", "200")
    lines = out.splitlines()
    start = next((i for i, ln in enumerate(lines) if ln.startswith("ref,")), None)
    if start is None:
        return []
    rows = list(csv.DictReader(lines[start:]))
    return rows[:limit]


def print_status_table(limit: int = 10) -> None:
    subs = get_submissions_summary(limit=limit)
    if not subs:
        print("No submissions found.")
        return
    try:
        from rich.console import Console
        from rich.table import Table

        console = Console()
        table = Table(title=f"🏆 Kaggle Competition Submissions: {COMP}", border_style="bright_blue")
        table.add_column("Ref", style="bold cyan")
        table.add_column("Date", style="dim")
        table.add_column("Status", style="bold")
        table.add_column("Public Score", justify="center", style="bold yellow")
        table.add_column("Description")

        for s in subs:
            st = s.get("status", "")
            status_style = "green" if "COMPLETE" in st else ("yellow" if "PENDING" in st else "red")
            score = s.get("publicScore") or "-"
            table.add_row(
                str(s.get("ref", "")),
                str(s.get("date", ""))[:19],
                f"[{status_style}]{st}[/{status_style}]",
                str(score),
                str(s.get("description", ""))[:65],
            )
        console.print(table)
    except ImportError:
        print(f"=== Kaggle Submissions: {COMP} ===")
        for s in subs:
            print(f"- Ref {s.get('ref')}: {s.get('status')} | Score: {s.get('publicScore') or '-'} | {s.get('date')} | {s.get('description', '')[:50]}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--status", action="store_true", help="Print recent Kaggle competition submissions and status")
    ap.add_argument("--tag", help="Candidate tag (e.g. S41)")
    ap.add_argument("--candidate", help="Candidate directory or tag (e.g. candidates/S42 or S42)")
    ap.add_argument("--hypothesis", help="Hypothesis or notes description")
    ap.add_argument("--message", help="Alias for --hypothesis")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--measured-summary", type=Path)
    ap.add_argument("--summary-json", type=Path, help="Alias for --measured-summary")
    a = ap.parse_args(argv)

    if a.status:
        print_status_table()
        return 0

    # Resolve tag
    tag_val = a.tag or a.candidate
    if not tag_val:
        raise SystemExit("Error: pass --tag <tag>, --candidate <candidate>, or --status")
    if "/" in tag_val:
        tag_val = Path(tag_val).name
    
    # Resolve hypothesis
    hypo_val = a.hypothesis or a.message or f"Submitting {tag_val}"
    summary_val = a.measured_summary or a.summary_json

    return submit(tag_val, hypo_val, a.dry_run, summary_val)


if __name__ == "__main__":
    sys.exit(main())
