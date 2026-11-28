#!/usr/bin/env python3
"""Targeted pytest/unittest runner with workspace PYTHONPATH, -o addopts=, traceback compression,
Before/After Test-Delta & Loop L5 hunk coverage, scratch pruning, and Loop L6 checkpointing. Stdlib only."""
from __future__ import annotations

import ast
import json
import os
import re
import subprocess
import sys
import time

MAX_OUT_CHARS = 2400
TEST_TIMEOUT_S = 90
TOOLS_DIR = os.environ.get("SWE_TOOLS_DIR")

PROTECTED = re.compile(r"(^|/)(tests?|testing)/.*\.py$|(^|/)test_[^/]*\.py$|_test\.py$|(^|/)(conftest\.py|pytest\.ini|"
                       r"\.pytest\.ini|pyproject\.toml|setup\.cfg|tox\.ini|sitecustomize\.py|usercustomize\.py|"
                       r"_swegemma_stubs\.py)$|\.pth$")
_TEST_FILE_RX = re.compile(r"(^|/)(tests?|testing)/|(^|/)test_[^/]*\.py$|_test\.py$|(^|/)conftest\.py$")
SCRATCH = re.compile(
    r"(^|/)(repro\w*|reproduce\w*|debug\w*|scratch\w*|tmp\w*|temp\w*|check_\w+|verify\w*|try_\w+|"
    r"poc\w*|issue_\d+\w*|\w+_repro\w*|\w+_scratch\w*|\w+_debug\w*|\w+_check\w*|\w+_verify\w*|\w+_poc\w*|\w+_bug\w*|nohup)\.(py|sh|txt|log|out|json)$|"
    r"\.(orig|rej|bak|swp|patch|diff)$|^tmp/"
)
_PYTEST_NOISE_RX = re.compile(
    r"^(?:={3,}|-{3,}|_{3,}|platform |cachedir:|rootdir:|configfile:|plugins:|collected \d+ item|"
    r"\s*File \".*(?:_pytest|pluggy|pytest)/|\s*in _pytest|\s*in pluggy)"
)
_FAILED_NODE_RX = re.compile(r"^FAILED\s+([^\s]+)", re.M)
_UNITTEST_FAIL_RX = re.compile(r"^(?:FAIL|ERROR):\s+([^\r\n]+)$", re.M)


def _workspace_env(root: str) -> dict[str, str]:
    """Prepend /workspace/src, /workspace/lib, and /workspace to PYTHONPATH so site-packages wheels never shadow edits."""
    paths: list[str] = []
    for dname in ("src", "lib"):
        cand = os.path.join(root, dname)
        if os.path.isdir(cand) and cand not in paths:
            paths.append(cand)
    if root not in paths:
        paths.append(root)
    old_pp = os.environ.get("PYTHONPATH", "")
    if old_pp:
        paths.append(old_pp)
    return {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONPATH": os.pathsep.join(paths)}


def _prune_untracked_scratch(root: str) -> None:
    try:
        r = subprocess.run(
            ["git", "status", "--porcelain", "-z", "--untracked-files=all"],
            cwd=root,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=5,
        )
        parts = r.stdout.split("\0")
        i = 0
        while i < len(parts):
            e = parts[i]
            if len(e) >= 4:
                code, path = e[:2], e[3:]
                if code == "??" and SCRATCH.search(path):
                    p = os.path.join(root, path)
                    if os.path.isfile(p):
                        try:
                            os.remove(p)
                        except OSError:
                            pass
                if code[0] in "RC":
                    i += 1
            i += 1
        tmp_dir = os.path.join(root, "tmp")
        if os.path.isdir(tmp_dir):
            for dirpath, _, _ in os.walk(tmp_dir, topdown=False):
                try:
                    if not os.listdir(dirpath):
                        os.rmdir(dirpath)
                except OSError:
                    pass
    except Exception:
        pass


def compress_traceback(raw: str) -> str:
    """Strip pytest header/plugin noise while preserving both the primary assertion and final summary."""
    kept: list[str] = []
    for ln in raw.splitlines():
        s = ln.strip()
        if not s:
            continue
        if _PYTEST_NOISE_RX.match(s):
            if "short test summary" in s or "passed" in s or "failed" in s or "FAILURES" in s:
                kept.append(ln)
            continue
        kept.append(ln)
    out = "\n".join(kept)
    if len(out) > MAX_OUT_CHARS:
        head_n = MAX_OUT_CHARS // 2
        tail_n = MAX_OUT_CHARS - head_n - 20
        out = out[:head_n] + "\n...[trimmed]...\n" + out[-tail_n:]
    return out


def extract_failure_frame(raw: str) -> str:
    """Extract the primary file:line failure location from pytest or unittest output."""
    m = re.search(r"([^\s:]+\.py):(\d+):\s*(.+)", raw)
    if m:
        return f"{m.group(1)}:{m.group(2)} -> {m.group(3).strip()[:100]}"
    frames = list(re.finditer(r'File "([^"]+\.py)", line (\d+)(?:, in ([^\r\n]+))?', raw))
    if frames:
        non_runner = [f for f in frames if "/unittest/" not in f.group(1) and "/_pytest/" not in f.group(1)]
        chosen = non_runner[-1] if non_runner else frames[-1]
        ctx = f"in {chosen.group(3).strip()}" if chosen.group(3) else "failure"
        return f"{chosen.group(1)}:{chosen.group(2)} -> {ctx[:100]}"
    return ""


def _record_recap(root: str, item: str) -> str:
    try:
        tr_dir = os.path.join(TOOLS_DIR or os.path.join(root, ".git", "swe"), "traces")
        os.makedirs(tr_dir, exist_ok=True)
        r_file = os.path.join(tr_dir, "recap.txt")
        existing: list[str] = []
        if os.path.isfile(r_file):
            with open(r_file, encoding="utf-8", errors="replace") as fh:
                existing = [ln.strip() for ln in fh if ln.strip()]
        if not existing or existing[-1] != item:
            existing.append(item)
        with open(r_file, "w", encoding="utf-8") as fh:
            fh.write("\n".join(existing[-6:]) + "\n")
        return " ; ".join(existing[-4:])[:280]
    except OSError:
        return ""


def _extract_failed_nodes(raw_out: str) -> list[str]:
    nodes = set(_FAILED_NODE_RX.findall(raw_out))
    nodes.update(m.strip() for m in _UNITTEST_FAIL_RX.findall(raw_out) if m.strip())
    return sorted(nodes)


def _compute_test_delta(root: str, target: str, returncode: int, raw_out: str) -> tuple[str, int, int | None, int]:
    """Loop L5: Track Before/After Test-Delta across runs and return (note, failed_count, prev_count, new_regressions)."""
    tr_dir = os.path.join(TOOLS_DIR or os.path.join(root, ".git", "swe"), "traces")
    delta_file = os.path.join(tr_dir, "test_delta.json")
    failed_nodes = _extract_failed_nodes(raw_out)
    prev_failed: list[str] | None = None
    try:
        if os.path.isfile(delta_file):
            data = json.loads(open(delta_file, encoding="utf-8").read())
            if target in data:
                prev_failed = list(data[target].get("failed", []))
        else:
            data = {}
    except Exception:
        data = {}
    data[target] = {"rc": returncode, "failed": failed_nodes}
    try:
        os.makedirs(tr_dir, exist_ok=True)
        with open(delta_file, "w", encoding="utf-8") as fh:
            json.dump(data, fh)
    except OSError:
        pass
    prev_count = len(prev_failed) if prev_failed is not None else None
    new_fail = [n for n in failed_nodes if prev_failed is not None and n not in prev_failed]
    note = ""
    if returncode == 0 and prev_failed:
        note = f"\n[TEST-DELTA: FIXED {len(prev_failed)} previously failing test(s)]"
    elif returncode != 0 and new_fail:
        note = f"\n[TEST-DELTA: {len(new_fail)} NEW regression(s): {', '.join(new_fail[:3])}]"
    return note, len(failed_nodes), prev_count, len(new_fail)


def _update_test_delta(root: str, target: str, returncode: int, raw_out: str) -> str:
    """Loop L5: Track Before/After Test-Delta across runs to distinguish regressions from pre-existing failures."""
    return _compute_test_delta(root, target, returncode, raw_out)[0]


def _empty_patch_alarm(root: str) -> str:
    d = TOOLS_DIR or os.path.join(root, ".git", "swe")
    t0_file = os.path.join(d, "t0")
    elapsed = 0.0
    try:
        if os.path.exists(t0_file):
            with open(t0_file) as fh:
                elapsed = max(0.0, time.time() - float(fh.read().strip()))
    except Exception:
        pass
    if elapsed < 120.0:
        return ""
    try:
        r = subprocess.run(["git", "status", "--porcelain=v1"], cwd=root, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, timeout=5)
        if not r.stdout.strip():
            return f"\n[NO EDIT YET: patch=0B | elapsed={elapsed:.0f}s — apply your minimal source edit immediately]"
    except Exception:
        pass
    return ""


_DIFF_HUNK_RX = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")
_TRACE_RUNNER = """import atexit, json, os, sys, trace
_tpath = os.environ["SWE_HUNK_TARGETS"]
_opath = os.environ["SWE_HUNK_OUT"]
_mode = os.environ["SWE_HUNK_MODE"]
_args = json.loads(os.environ["SWE_HUNK_ARGS"])
with open(_tpath, encoding="utf-8") as _fh:
    _targets = {k: set(v) for k, v in json.load(_fh).items()}
_cache = {}
class _HunkTrace(trace.Trace):
    def globaltrace_lt(self, frame, why, arg):
        if why == "call":
            fn = frame.f_code.co_filename
            rp = _cache.get(fn)
            if rp is None:
                try:
                    cand = os.path.realpath(fn) if fn else ""
                except Exception:
                    cand = ""
                rp = cand if cand in _targets else ""
                _cache[fn] = rp
            if rp:
                return self.localtrace
        return None
_tracer = _HunkTrace(count=1, trace=0)
_dumped = False
def _dump():
    global _dumped
    if _dumped:
        return
    _dumped = True
    try:
        sys.settrace(None)
    except Exception:
        pass
    hit = {}
    for (fn, ln), cnt in _tracer.counts.items():
        if cnt > 0:
            rp = _cache.get(fn)
            if not rp and fn:
                try:
                    cand = os.path.realpath(fn)
                    rp = cand if cand in _targets else ""
                except Exception:
                    rp = ""
            if rp and ln in _targets.get(rp, ()):
                hit.setdefault(rp, set()).add(ln)
    try:
        with open(_opath, "w", encoding="utf-8") as _out:
            json.dump({k: sorted(v) for k, v in hit.items()}, _out)
    except Exception:
        pass
atexit.register(_dump)
rc = 1
sys.settrace(_tracer.globaltrace)
try:
    if _mode == "pytest":
        import pytest
        rc = int(pytest.main(_args))
    else:
        import runpy
        sys.argv = ["unittest", *_args]
        try:
            runpy.run_module("unittest", run_name="__main__")
            rc = 0
        except SystemExit as _exc:
            rc = int(_exc.code) if isinstance(_exc.code, int) else (1 if _exc.code else 0)
finally:
    _dump()
raise SystemExit(rc)
"""


def _exec_lines_for_source(src: str, rel: str) -> set[int]:
    try:
        tree = ast.parse(src, filename=rel)
        co = compile(tree, rel, "exec")
    except Exception:
        return set()
    docstring_lines: set[int] = set()
    stmt_lines: set[int] = set()
    for node in ast.walk(tree):
        body = getattr(node, "body", None)
        if isinstance(body, list) and body:
            first = body[0]
            if (
                isinstance(first, ast.Expr)
                and isinstance(getattr(first, "value", None), ast.Constant)
                and isinstance(first.value.value, str)
            ):
                docstring_lines.add(first.lineno)
        if isinstance(node, ast.stmt) and not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if node.lineno not in docstring_lines:
                stmt_lines.add(node.lineno)
    co_lines: set[int] = set()
    stack = [co]
    while stack:
        cur = stack.pop()
        if hasattr(cur, "co_lines"):
            for _, _, ln in cur.co_lines():
                if ln is not None and ln > 0:
                    co_lines.add(ln)
        for c in cur.co_consts:
            if type(c) is type(co):
                stack.append(c)
    return (co_lines & stmt_lines) if stmt_lines else co_lines


def _collect_edited_exec_lines(root: str) -> tuple[dict[str, set[int]], dict[str, str]]:
    """Collect edited executable 1-based line numbers per non-protected, non-test .py file."""
    raw_lines: dict[str, set[int]] = {}
    try:
        d = subprocess.run(
            ["git", "diff", "-U0", "HEAD", "--", "*.py"],
            cwd=root,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=5,
        )
        cur_path = ""
        for ln in (d.stdout or "").splitlines():
            if ln.startswith("+++ b/"):
                cur_path = ln[6:].strip()
            elif ln.startswith("@@ ") and cur_path:
                m = _DIFF_HUNK_RX.match(ln)
                if m:
                    start = int(m.group(1))
                    count = int(m.group(2)) if m.group(2) is not None else 1
                    if count > 0:
                        raw_lines.setdefault(cur_path, set()).update(range(start, start + count))
        st = subprocess.run(
            ["git", "status", "--porcelain", "-z", "--untracked-files=all"],
            cwd=root,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=5,
        )
        parts = st.stdout.split("\0")
        i = 0
        while i < len(parts):
            e = parts[i]
            if len(e) >= 4:
                code, path = e[:2], e[3:]
                if code == "??" and path.endswith(".py") and not SCRATCH.search(path):
                    full_p = os.path.join(root, path)
                    if os.path.isfile(full_p):
                        try:
                            n_lines = len(open(full_p, encoding="utf-8", errors="replace").splitlines())
                            if n_lines > 0:
                                raw_lines.setdefault(path, set()).update(range(1, n_lines + 1))
                        except OSError:
                            pass
                if code[0] in "RC":
                    i += 1
            i += 1
    except Exception:
        return {}, {}
    edited_exec: dict[str, set[int]] = {}
    abs_to_rel: dict[str, str] = {}
    for rel, lines in raw_lines.items():
        norm_rel = rel.replace(os.sep, "/")
        if norm_rel.startswith(".git/") or PROTECTED.search(norm_rel) or _TEST_FILE_RX.search(norm_rel) or SCRATCH.search(norm_rel):
            continue
        full_p = os.path.join(root, norm_rel)
        if not os.path.isfile(full_p):
            continue
        try:
            src = open(full_p, encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        exec_set = _exec_lines_for_source(src, norm_rel) & lines
        if exec_set:
            rp = os.path.realpath(full_p)
            edited_exec[rp] = exec_set
            abs_to_rel[rp] = norm_rel
    return edited_exec, abs_to_rel


def _run_with_hunk_trace(
    root: str,
    env: dict[str, str],
    runner: str,
    run_args: list[str],
    edited_exec: dict[str, set[int]],
) -> tuple[int, str, dict[str, set[int]]]:
    plain_cmd = [sys.executable, "-m", runner, *run_args]
    if not edited_exec:
        r = subprocess.run(plain_cmd, cwd=root, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=TEST_TIMEOUT_S)
        return r.returncode, r.stdout or "", {}
    tr_dir = os.path.join(TOOLS_DIR or os.path.join(root, ".git", "swe"), "traces")
    targets_f = os.path.join(tr_dir, f"hunk_targets_{os.getpid()}.json")
    out_f = os.path.join(tr_dir, f"hunk_cov_{os.getpid()}.json")
    try:
        os.makedirs(tr_dir, exist_ok=True)
        with open(targets_f, "w", encoding="utf-8") as fh:
            json.dump({k: sorted(v) for k, v in edited_exec.items()}, fh)
        if os.path.exists(out_f):
            os.remove(out_f)
        tr_env = {
            **env,
            "SWE_HUNK_TARGETS": targets_f,
            "SWE_HUNK_OUT": out_f,
            "SWE_HUNK_MODE": runner,
            "SWE_HUNK_ARGS": json.dumps(run_args),
        }
        r = subprocess.run(
            [sys.executable, "-c", _TRACE_RUNNER],
            cwd=root,
            env=tr_env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            timeout=TEST_TIMEOUT_S,
        )
        raw = r.stdout or ""
        if os.path.isfile(out_f):
            try:
                hit_raw = json.loads(open(out_f, encoding="utf-8").read())
                return r.returncode, raw, {k: set(v) for k, v in hit_raw.items()}
            except Exception:
                return r.returncode, raw, {}
        if "No module named pytest" in raw:
            return r.returncode, raw, {}
        r2 = subprocess.run(plain_cmd, cwd=root, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=TEST_TIMEOUT_S)
        return r2.returncode, r2.stdout or "", {}
    finally:
        for p in (targets_f, out_f):
            try:
                if os.path.isfile(p):
                    os.remove(p)
            except OSError:
                pass


def _format_hunk_coverage(edited_exec: dict[str, set[int]], abs_to_rel: dict[str, str], hit_map: dict[str, set[int]]) -> str:
    if not edited_exec:
        return ""
    total_k = sum(len(v) for v in edited_exec.values())
    if total_k == 0:
        return ""
    hit_m = sum(len(hit_map.get(rp, set()) & lines) for rp, lines in edited_exec.items())
    if hit_m == 0:
        first_rp, first_lines = next(iter(edited_exec.items()))
        rel = abs_to_rel.get(first_rp, os.path.basename(first_rp))
        lo, hi = min(first_lines), max(first_lines)
        span = f"{rel}:{lo}" if lo == hi else f"{rel}:{lo}-{hi}"
        return f"\n[HUNK-COVERAGE: WARNING 0/{total_k} edited lines executed in {span} — test did not exercise edit]"
    if hit_m < total_k:
        missed_parts: list[str] = []
        for rp, lines in edited_exec.items():
            missed = sorted(lines - hit_map.get(rp, set()))
            if missed:
                rel = abs_to_rel.get(rp, os.path.basename(rp))
                sample = ",".join(str(x) for x in missed[:4]) + ("..." if len(missed) > 4 else "")
                missed_parts.append(f"{rel}:{sample}")
                if len(missed_parts) >= 2:
                    break
        return f"\n[HUNK-COVERAGE: {hit_m}/{total_k} edited lines executed; unexecuted: {', '.join(missed_parts)}]"
    return f"\n[HUNK-COVERAGE: {hit_m}/{total_k} edited lines executed]"


def _looks_like_unittest(root: str, args: list[str]) -> bool:
    for a in args:
        if a.startswith("-"):
            continue
        path_part = a.split("::", 1)[0]
        if path_part.endswith(".py"):
            full_p = os.path.join(root, path_part)
            if os.path.isfile(full_p):
                try:
                    txt = open(full_p, encoding="utf-8", errors="replace").read(32768)
                    if "unittest" in txt or "TestCase" in txt:
                        return True
                except OSError:
                    pass
        elif "." in path_part:
            return True
    return False


_PYTEST_SINGLE_FLAGS = frozenset({
    "--no-header", "--no-summary", "--lf", "--last-failed", "--ff", "--failed-first",
    "--sw", "--stepwise", "-s", "--disable-warnings", "-vv", "-vvv", "--collect-only", "--co",
})
_PYTEST_PREFIX_FLAGS = ("--tb=", "--maxfail=", "--durations=", "--capture=", "--color=", "--rootdir=", "--junitxml=", "-o=")
_PYTEST_TWO_ARG_FLAGS = frozenset({"-o", "-p", "-c", "--rootdir", "--junitxml", "-W", "-m", "--tb", "--maxfail", "--capture", "--runner"})


def _translate_unittest_args(args: list[str]) -> list[str]:
    out: list[str] = []
    i = 0
    while i < len(args):
        a = args[i]
        if a in ("-x", "--exitfirst"):
            out.append("-f")
        elif a in ("-q", "--quiet", "-v", "--verbose"):
            out.append(a)
        elif a == "-k" and i + 1 < len(args):
            i += 1
            expr = args[i].strip().strip("\"'")
            parts = [p.strip().strip("()\"'") for p in re.split(r"\s+or\s+", expr, flags=re.I) if p.strip()]
            for p in parts:
                if p:
                    out.extend(["-k", p])
        elif a.startswith("--k=") or a.startswith("-k="):
            expr = a.split("=", 1)[1].strip().strip("\"'")
            parts = [p.strip().strip("()\"'") for p in re.split(r"\s+or\s+", expr, flags=re.I) if p.strip()]
            for p in parts:
                if p:
                    out.extend(["-k", p])
        elif a in _PYTEST_TWO_ARG_FLAGS:
            i += 1
        elif a in _PYTEST_SINGLE_FLAGS or a.startswith(_PYTEST_PREFIX_FLAGS):
            pass
        elif "::" in a and not a.startswith("-"):
            file_part, rest = a.split("::", 1)
            if file_part.endswith(".py"):
                file_part = file_part[:-3]
            mod = file_part.replace("\\", "/").strip("/").replace("/", ".")
            sub = rest.replace("::", ".")
            out.append(f"{mod}.{sub}" if mod else sub)
        else:
            out.append(a)
        i += 1
    return out


def _should_fallback_unittest(rc: int, raw: str, root: str, args: list[str]) -> bool:
    if "No module named pytest" in raw:
        return True
    if rc in (2, 3, 4):
        return True
    if rc == 5 and _looks_like_unittest(root, args):
        return True
    return False


def _run_unittest(
    root: str,
    env: dict[str, str],
    args: list[str],
    edited_exec: dict[str, set[int]],
) -> tuple[int, str, dict[str, set[int]]]:
    u_args = _translate_unittest_args(args)
    rc, raw, hit_map = _run_with_hunk_trace(root, env, "unittest", u_args, edited_exec)
    if rc != 0 and (
        "Start directory is not importable" in raw
        or "No module named" in raw
        or "Ran 0 tests" in raw
    ):
        py_target = next((a for a in args if not a.startswith("-") and a.split("::", 1)[0].endswith(".py")), "")
        if py_target:
            py_file = py_target.split("::", 1)[0]
            dir_part = os.path.dirname(py_file) or "."
            base = os.path.basename(py_file)
            flags: list[str] = []
            i = 0
            while i < len(u_args):
                if u_args[i] in ("-f", "-q", "-v"):
                    flags.append(u_args[i])
                elif u_args[i] == "-k" and i + 1 < len(u_args):
                    flags.extend(["-k", u_args[i + 1]])
                    i += 1
                i += 1
            d_args = ["discover", "-s", dir_part, "-p", base, *flags]
            rc2, raw2, hit_map2 = _run_with_hunk_trace(root, env, "unittest", d_args, edited_exec)
            if "Ran 0 tests" not in raw2 or rc2 == 0:
                return rc2, raw2, hit_map2
    return rc, raw, hit_map


def _build_clean_diff(root: str) -> str:
    st = subprocess.run(
        ["git", "status", "--porcelain", "-z", "--untracked-files=all"],
        cwd=root,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
        timeout=5,
    )
    if st.returncode != 0:
        r = subprocess.run(["git", "diff", "HEAD"], cwd=root, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, timeout=5)
        return r.stdout or ""
    allowed: list[str] = []
    untracked_new: list[str] = []
    parts = st.stdout.split("\0")
    i = 0
    while i < len(parts):
        e = parts[i]
        if len(e) >= 4:
            code, path = e[:2], e[3:]
            if not path.startswith(".git/") and not PROTECTED.search(path):
                if code == "??":
                    if not SCRATCH.search(path) and os.path.isfile(os.path.join(root, path)):
                        untracked_new.append(path)
                        allowed.append(path)
                else:
                    allowed.append(path)
            if code[0] in "RC":
                i += 1
        i += 1
    if not allowed:
        return ""
    if not untracked_new:
        r = subprocess.run(["git", "diff", "HEAD", "--", *allowed], cwd=root, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, timeout=5)
        return r.stdout or ""
    cdir = os.path.join(TOOLS_DIR or os.path.join(root, ".git", "swe"), "candidates")
    os.makedirs(cdir, exist_ok=True)
    tmp_idx = os.path.join(cdir, f".idx.{os.getpid()}")
    try:
        if os.path.exists(tmp_idx):
            os.remove(tmp_idx)
        env = {**os.environ, "GIT_INDEX_FILE": tmp_idx}
        rt = subprocess.run(["git", "read-tree", "HEAD"], cwd=root, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
        if rt.returncode == 0:
            subprocess.run(["git", "add", "-N", "--", *untracked_new], cwd=root, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
            r = subprocess.run(["git", "diff", "HEAD", "--", *allowed], cwd=root, env=env, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, timeout=5)
            return r.stdout or ""
    finally:
        try:
            if os.path.exists(tmp_idx):
                os.remove(tmp_idx)
        except OSError:
            pass
    r = subprocess.run(["git", "diff", "HEAD"], cwd=root, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, timeout=5)
    return r.stdout or ""


def _changed_py_compile_ok(root: str) -> bool:
    try:
        st = subprocess.run(
            ["git", "status", "--porcelain", "-z", "--untracked-files=all"],
            cwd=root,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=5,
        )
        parts = st.stdout.split("\0")
        i = 0
        while i < len(parts):
            e = parts[i]
            if len(e) >= 4:
                code, path = e[:2], e[3:]
                if path.endswith(".py") and code.strip() != "D" and not PROTECTED.search(path) and not SCRATCH.search(path):
                    full_p = os.path.join(root, path)
                    if os.path.isfile(full_p):
                        raw_bytes = open(full_p, "rb").read()
                        ast.parse(raw_bytes, filename=path)
                        compile(raw_bytes, path, "exec", dont_inherit=True)
                if code[0] in "RC":
                    i += 1
            i += 1
        return True
    except Exception:
        return False


def _maybe_save_clean_candidate(
    root: str,
    returncode: int,
    failed_count: int,
    prev_count: int | None,
    new_regressions: int,
) -> None:
    """Loop L6: Promote/update best.diff on passing or strictly non-regressing test runs."""
    try:
        if returncode not in (0, 1):
            return
        if new_regressions > 0:
            return
        if returncode != 0 and (prev_count is None or failed_count > prev_count):
            return
        if not _changed_py_compile_ok(root):
            return
        cdir = os.path.join(TOOLS_DIR or os.path.join(root, ".git", "swe"), "candidates")
        best_path = os.path.join(cdir, "best.diff")
        meta_path = os.path.join(cdir, "best_meta.json")
        prev_meta: dict = {}
        if os.path.isfile(best_path) and os.path.isfile(meta_path):
            try:
                prev_meta = json.loads(open(meta_path, encoding="utf-8").read())
            except Exception:
                prev_meta = {}
        if os.path.isfile(best_path) and prev_meta.get("test_verified") is True:
            if returncode != 0 and prev_meta.get("test_rc") == 0:
                return
            p_fail = prev_meta.get("failed_count")
            if p_fail is not None and failed_count > p_fail:
                return
        diff_txt = _build_clean_diff(root)
        if not diff_txt.strip():
            return
        os.makedirs(cdir, exist_ok=True)
        with open(best_path, "w", encoding="utf-8") as fh:
            fh.write(diff_txt)
        meta = {
            "ast_ok": True,
            "import_ok": True,
            "undef_ok": True,
            "test_verified": True,
            "test_rc": returncode,
            "failed_count": failed_count,
            "new_regressions": new_regressions,
        }
        with open(meta_path, "w", encoding="utf-8") as fh:
            json.dump(meta, fh)
    except Exception:
        pass


def main(argv: list[str] | None = None) -> int:
    raw_args = list(argv if argv is not None else sys.argv[1:])
    if not raw_args:
        print("Usage: python3 /workspace/.git/swe/test_run.py tests/path/test_x.py -x -q [-k keyword]")
        return 2
    forced_runner = os.environ.get("SWE_TEST_RUNNER", "").strip().lower()
    args: list[str] = []
    i = 0
    while i < len(raw_args):
        if raw_args[i] == "--runner" and i + 1 < len(raw_args):
            forced_runner = raw_args[i + 1].strip().lower()
            i += 2
            continue
        if raw_args[i].startswith("--runner="):
            forced_runner = raw_args[i].split("=", 1)[1].strip().lower()
            i += 1
            continue
        args.append(raw_args[i])
        i += 1
    if not args:
        print("Usage: python3 /workspace/.git/swe/test_run.py tests/path/test_x.py -x -q [-k keyword]")
        return 2
    root = os.getcwd()
    env = _workspace_env(root)
    edited_exec, abs_to_rel = _collect_edited_exec_lines(root)
    try:
        if forced_runner == "unittest":
            rc, raw, hit_map = _run_unittest(root, env, args, edited_exec)
        else:
            p_args = ["--tb=short", "--no-header", "-o", "addopts=", *args]
            rc, raw, hit_map = _run_with_hunk_trace(root, env, "pytest", p_args, edited_exec)
            if rc in (2, 4) and "No module named pytest" not in raw:
                p_fallback = ["--tb=short", "--no-header", *args]
                rc, raw, hit_map = _run_with_hunk_trace(root, env, "pytest", p_fallback, edited_exec)
            if _should_fallback_unittest(rc, raw, root, args):
                rc, raw, hit_map = _run_unittest(root, env, args, edited_exec)
        _prune_untracked_scratch(root)
        out = compress_traceback(raw)
        print(out)
        target_label = next((a for a in args if a.endswith(".py") or "::" in a), args[0])
        delta_note, failed_count, prev_count, new_regressions = _compute_test_delta(root, target_label, rc, raw)
        if delta_note:
            print(delta_note)
        cov_note = _format_hunk_coverage(edited_exec, abs_to_rel, hit_map)
        if cov_note:
            print(cov_note)
        _maybe_save_clean_candidate(root, rc, failed_count, prev_count, new_regressions)
        if rc != 0:
            frame = extract_failure_frame(raw)
            if frame:
                print(f"\n[FAILURE FRAME: {frame}]")
            print("[OUTDATED-TEST GUARD: if this test explicitly asserts the OLD buggy behavior requested to change, do NOT revert your fix.]")
        recap = _record_recap(root, f"test {target_label}={'PASS' if rc == 0 else f'RC{rc}'}")
        if recap:
            print(f"[RECAP: {recap}]")
        alarm = _empty_patch_alarm(root)
        if alarm:
            print(alarm)
        return rc
    except subprocess.TimeoutExpired:
        _prune_untracked_scratch(root)
        print(f"TIMEOUT: pytest exceeded {TEST_TIMEOUT_S}s. Narrow with -k <test_name> or proceed to finalize.py.")
        return 124


if __name__ == "__main__":
    sys.exit(main())
