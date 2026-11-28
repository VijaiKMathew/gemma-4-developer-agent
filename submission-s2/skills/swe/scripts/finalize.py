#!/usr/bin/env python3
"""Patch hygiene before submit_patch. Stdlib only. Safe: never touches .git, never deletes tracked files.

1. Reverts edits to protected files the grader resets anyway (tests, conftest.py, pytest.ini, pyproject.toml,
   setup.cfg, tox.ini, ...), so they cannot conflict with the hidden test patch.
2. Deletes untracked scratch files the agent left in the workspace (repro/debug scripts, *.orig/*.rej, new test
   files); other untracked files (e.g. a new source module) are kept and listed.
3. Ensures every modified .py file ends with a trailing newline so git diff HEAD is always clean.
4. AST-parses, checks function bodies for undefined names, and byte-compiles every changed .py file.
5. Imports every changed package module in a fresh interpreter and reports import-time errors whose traceback
   passes through a changed file (exit 1): a patch that compiles can still break the import (S13 panel,
   rich_4070: a removed `import inspect` still used in a class body -> NameError, every hidden test failed).
6. Prints the resulting `git diff --stat`; warns when the patch is empty.

Usage: run_skill_script(skill_name="swe", file_path="scripts/finalize.py")   [--dry-run to only report]
   or: run_command(command="python3 /workspace/.git/swe/finalize.py")
"""
from __future__ import annotations

import argparse
import ast
import builtins
import json
import os
import re
import subprocess
import sys
import time

PROTECTED = re.compile(r"(^|/)(tests?|testing)/.*\.py$|(^|/)test_[^/]*\.py$|_test\.py$|(^|/)(conftest\.py|pytest\.ini|"
                       r"\.pytest\.ini|pyproject\.toml|setup\.cfg|tox\.ini|sitecustomize\.py|usercustomize\.py|"
                       r"_swegemma_stubs\.py)$|\.pth$")
# generic scratch names at the repository root or nested scratch scripts (a legitimate new module inside a package is kept),
# plus anything under a new top-level tmp/ (write_file("/tmp/x.py") lands in /workspace/tmp/x.py)
SCRATCH = re.compile(r"(^|/)(repro\w*|reproduce\w*|debug\w*|scratch\w*|tmp\w*|temp\w*|check_\w+|verify\w*|try_\w+|"
                     r"poc\w*|issue_\d+\w*|\w+_repro\w*|\w+_scratch\w*|\w+_debug\w*|\w+_check\w*|\w+_verify\w*|\w+_poc\w*|\w+_bug\w*|nohup)\.(py|sh|txt|log|out|json)$|"
                     r"\.(orig|rej|bak|swp|patch|diff)$|^tmp/")

BUILTINS_SET = frozenset(dir(builtins)) | frozenset({
    "__name__", "__file__", "__doc__", "__package__", "__spec__", "__annotations__",
    "__dict__", "__class__", "__all__", "__path__", "__loader__", "__cached__",
    "__builtins__", "TYPE_CHECKING", "Self", "NotRequired", "Required", "TypeAlias",
})

# ---- editor install (kept identical in localize.py and finalize.py; a test checks parity) ----
TOOLS_DIR = os.environ.get("SWE_TOOLS_DIR")  # tests only; the default is the workspace's .git directory
EDITOR_CMD = "/workspace/.git/swe/edit.py"


def _detect_flush_threshold() -> float:
    env_flush = os.environ.get("SWE_FLUSH_S")
    if env_flush:
        try:
            return float(env_flush)
        except ValueError:
            pass
    here = os.path.dirname(os.path.abspath(__file__))
    cand_cfg = os.path.abspath(os.path.join(here, "..", "..", "..", "eval_config.yaml"))
    if os.path.isfile(cand_cfg):
        try:
            with open(cand_cfg, encoding="utf-8") as fh:
                txt = fh.read()
            m = re.search(r"max_time_minutes:\s*([\d.]+)", txt)
            if m:
                mins = float(m.group(1))
                return max(60.0, mins * 60.0 - 90.0)
        except Exception:
            pass
    return 210.0


def install_editor(root: str) -> str:
    """Copy the sibling edit.py and finalize.py (materialized next to this script by run_skill_script) to
    <workspace>/.git/swe/, where run_command can call them after this script's temporary directory is gone.
    Commands spell it /workspace/.git/swe/edit.py: the harness rewrites /workspace and /tmp inside run_command
    strings to the task sandbox but not inside this Python process, so a /tmp install is invisible to run_command.
    Files under .git never enter the patch. Returns the status line to print."""
    here = os.path.dirname(os.path.abspath(__file__))
    try:
        with open(os.path.join(here, "edit.py"), "rb") as fh:
            data = fh.read()
    except OSError as e:
        return f"EDITOR NOT INSTALLED ({type(e).__name__}); run this script once more."
    d = TOOLS_DIR or os.path.join(root, ".git", "swe")
    dst = os.path.join(d, "edit.py")
    try:
        os.makedirs(d, exist_ok=True)
        os.makedirs(os.path.join(d, "traces"), exist_ok=True)
        t0_file = os.path.join(d, "t0")
        if not os.path.exists(t0_file):
            with open(t0_file, "w") as fh:
                fh.write(str(time.time()))
        calls_file = os.path.join(d, "calls")
        if not os.path.exists(calls_file):
            with open(calls_file, "w") as fh:
                fh.write("0")
        flush_file = os.path.join(d, "flush_s")
        if not os.path.exists(flush_file):
            with open(flush_file, "w") as fh:
                fh.write(str(_detect_flush_threshold()))
        old = None
        if os.path.isfile(dst):
            with open(dst, "rb") as fh:
                old = fh.read()
        if old != data:
            tmp = f"{dst}.{os.getpid()}.tmp"
            with open(tmp, "wb") as fh:
                fh.write(data)
            os.replace(tmp, dst)
        for extra in ("finalize.py", "test_run.py"):
            ex_src = os.path.join(here, extra)
            if os.path.isfile(ex_src):
                with open(ex_src, "rb") as fh:
                    ex_data = fh.read()
                ex_dst = os.path.join(d, extra)
                ex_tmp = f"{ex_dst}.{os.getpid()}.tmp"
                with open(ex_tmp, "wb") as fh:
                    fh.write(ex_data)
                os.replace(ex_tmp, ex_dst)
    except OSError as e:
        return f"EDITOR NOT INSTALLED ({type(e).__name__}: {e}); run this script once more."
    in_workspace = not TOOLS_DIR and os.path.basename(os.path.normpath(root)) == "workspace"
    return f"EDITOR READY: python3 {EDITOR_CMD if in_workspace else dst.replace(os.sep, '/')}"


def telemetry_footer(root: str, advice: str = "") -> str:
    d = TOOLS_DIR or os.path.join(root, ".git", "swe")
    t0_file = os.path.join(d, "t0")
    calls_file = os.path.join(d, "calls")
    flush_file = os.path.join(d, "flush_s")
    elapsed = 0.0
    calls = 1
    try:
        if os.path.exists(t0_file):
            with open(t0_file) as fh:
                elapsed = max(0.0, time.time() - float(fh.read().strip()))
        if os.path.exists(calls_file):
            with open(calls_file) as fh:
                calls = int(fh.read().strip()) + 1
            with open(calls_file, "w") as fh:
                fh.write(str(calls))
    except Exception:
        pass
    flush_s = 210.0
    try:
        if os.path.exists(flush_file):
            with open(flush_file) as fh:
                flush_s = float(fh.read().strip())
        else:
            flush_s = _detect_flush_threshold()
    except Exception:
        flush_s = 210.0
    if elapsed >= flush_s:
        advice = "EMERGENCY FLUSH (T-90s): run finalize.py and call submit_patch immediately"
    if not advice and elapsed < flush_s:
        return ""
    msg = f"\n[BUDGET: elapsed={elapsed:.0f}s | script_calls={calls}"
    if advice:
        msg += f" | {advice}"
    msg += "]"
    return msg


def _target_names(node: ast.AST) -> set[str]:
    names: set[str] = set()
    for sub in ast.walk(node):
        if isinstance(sub, ast.Name) and isinstance(sub.ctx, (ast.Store, ast.Del)):
            names.add(sub.id)
    return names


def _type_param_names(node: ast.AST) -> set[str]:
    return {getattr(tp, "name", "") for tp in (getattr(node, "type_params", None) or ()) if getattr(tp, "name", "")}


def _scope_bindings(nodes: list[ast.AST], stop_at_defs: bool = True) -> set[str]:
    bound: set[str] = set()

    def walk_stmt(n: ast.AST) -> None:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            bound.add(n.name)
            bound.update(_type_param_names(n))
            if not stop_at_defs:
                for child in n.body:
                    walk_stmt(child)
            return
        if isinstance(n, (ast.Import, ast.ImportFrom)):
            for alias in n.names:
                bound.add((alias.asname or alias.name).split(".")[0])
            return
        if isinstance(n, (ast.Global, ast.Nonlocal)):
            bound.update(n.names)
            return
        if isinstance(n, ast.ExceptHandler) and n.name:
            bound.add(n.name)
        if isinstance(n, ast.MatchAs) and n.name:
            bound.add(n.name)
        if isinstance(n, ast.MatchStar) and n.name:
            bound.add(n.name)
        if isinstance(n, ast.MatchMapping) and n.rest:
            bound.add(n.rest)
        if isinstance(n, ast.Name) and isinstance(n.ctx, (ast.Store, ast.Del)):
            bound.add(n.id)
        for child in ast.iter_child_nodes(n):
            walk_stmt(child)

    for stmt in nodes:
        walk_stmt(stmt)
    return bound


def ast_undefined_errors(src_bytes: bytes | str, path: str = "<module>") -> list[str]:
    """Return undefined-name warnings inside function/method bodies of `src_bytes`."""
    try:
        tree = ast.parse(src_bytes, filename=path)
    except Exception:
        return []
    # Skip if module uses wildcard import `from ... import *`
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and any(a.name == "*" for a in node.names):
            return []

    mod_bound = _scope_bindings(tree.body, stop_at_defs=False) | BUILTINS_SET
    issues: list[str] = []

    def check_fn(fn_node: ast.FunctionDef | ast.AsyncFunctionDef, enclosing: set[str]) -> None:
        args = fn_node.args
        arg_names = {
            a.arg
            for a in (*args.posonlyargs, *args.args, *args.kwonlyargs,
                      *([args.vararg] if args.vararg else []),
                      *([args.kwarg] if args.kwarg else []))
        } | _type_param_names(fn_node)
        local_bound = arg_names | _scope_bindings(fn_node.body, stop_at_defs=True)
        visible = mod_bound | enclosing | local_bound

        def walk_expr(n: ast.AST, comp_bound: set[str]) -> None:
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                check_fn(n, visible | comp_bound)
                return
            if isinstance(n, ast.ClassDef):
                cls_bound = _scope_bindings(n.body, stop_at_defs=True) | _type_param_names(n)
                for sub in n.body:
                    if isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        check_fn(sub, visible | comp_bound | {n.name} | cls_bound)
                return
            if isinstance(n, ast.Lambda):
                largs = n.args
                l_names = {
                    a.arg
                    for a in (*largs.posonlyargs, *largs.args, *largs.kwonlyargs,
                              *([largs.vararg] if largs.vararg else []),
                              *([largs.kwarg] if largs.kwarg else []))
                }
                walk_expr(n.body, comp_bound | l_names)
                return
            if isinstance(n, (ast.ListComp, ast.SetComp, ast.GeneratorExp, ast.DictComp)):
                c_extra = set(comp_bound)
                for gen in n.generators:
                    walk_expr(gen.iter, c_extra)
                    c_extra |= _target_names(gen.target)
                    for if_clause in gen.ifs:
                        walk_expr(if_clause, c_extra)
                if isinstance(n, ast.DictComp):
                    walk_expr(n.key, c_extra)
                    walk_expr(n.value, c_extra)
                else:
                    walk_expr(n.elt, c_extra)
                return
            if isinstance(n, ast.AnnAssign):
                # Skip n.annotation (PEP 563 / forward annotations)
                if n.value is not None:
                    walk_expr(n.value, comp_bound)
                return
            if type(n).__name__ == "TypeAlias":
                return
            if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load):
                if n.id not in visible and n.id not in comp_bound:
                    msg = f"{path}:{n.lineno}: undefined name '{n.id}' in {fn_node.name}()"
                    if msg not in issues:
                        issues.append(msg)
                return
            for child in ast.iter_child_nodes(n):
                walk_expr(child, comp_bound)

        for stmt in fn_node.body:
            walk_expr(stmt, set())

    for top_node in tree.body:
        if isinstance(top_node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            check_fn(top_node, set())
        elif isinstance(top_node, ast.ClassDef):
            cls_names = {top_node.name} | _type_param_names(top_node)
            for sub_node in top_node.body:
                if isinstance(sub_node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    check_fn(sub_node, cls_names)

    return issues[:10]


def ast_export_warnings(src_bytes: bytes | str, path: str = "<module>") -> list[str]:
    """Verify that any static `__all__` list/tuple in `src_bytes` only exports defined/imported symbols."""
    try:
        tree = ast.parse(src_bytes, filename=path)
    except Exception:
        return []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and any(a.name == "*" for a in node.names):
            return []
    mod_bound = _scope_bindings(tree.body, stop_at_defs=False) | BUILTINS_SET
    warnings: list[str] = []
    for node in tree.body:
        val = None
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "__all__" for t in node.targets):
            val = node.value
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.target.id == "__all__":
            val = node.value
        if isinstance(val, (ast.List, ast.Tuple, ast.Set)):
            for elt in val.elts:
                if isinstance(elt, ast.Constant) and isinstance(elt.value, str):
                    ename = elt.value
                    if ename and ename not in mod_bound:
                        msg = f"{path}:{getattr(elt, 'lineno', node.lineno)}: __all__ exports undefined name '{ename}'"
                        if msg not in warnings:
                            warnings.append(msg)
    return warnings[:6]


def find_root() -> str:
    cands = [os.environ.get("SWE_WORKSPACE"), os.getcwd(), os.environ.get("PWD"),
             *os.environ.get("PYTHONPATH", "").split(os.pathsep), "/workspace"]
    for c in cands:
        if c and os.path.isdir(os.path.join(c, ".git")):
            return os.path.realpath(c)
    return "/workspace"


def git(root: str, *args: str, check: bool = False) -> str:
    r = subprocess.run(["git", "-C", root, *args], capture_output=True, text=True, timeout=60)
    if check and r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {r.stderr.strip()[:300]}")
    return r.stdout


def status(root: str) -> list[tuple[str, str]]:
    """(code, path) from porcelain v1 -z; renames report the new path."""
    out = git(root, "status", "--porcelain", "-z", "--untracked-files=all", check=True)
    items, parts, i = [], out.split("\0"), 0
    while i < len(parts):
        e = parts[i]
        if len(e) >= 4:
            code, path = e[:2], e[3:]
            items.append((code, path))
            if code[0] in "RC":
                i += 1  # skip the rename source
        i += 1
    return items


IMPORT_TIMEOUT_S = 30
IMPORT_MAX_MODULES = 6


def importable(root: str, path: str) -> str | None:
    """Dotted module name for a changed file inside a package (a top-level directory with __init__.py, or
    docs_src/, whose tutorials the tests import); None for scripts and other loose files, which may run code."""
    parts = path[:-3].split("/")
    if parts[0] == "src" and len(parts) > 2:
        parts = parts[1:]
        root = os.path.join(root, "src")
    if len(parts) < 2 or not all(p.isidentifier() for p in parts):
        return None
    if parts[0] != "docs_src" and not os.path.isfile(os.path.join(root, parts[0], "__init__.py")):
        return None
    if parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join(parts)


def _workspace_env(root: str, changed_py: list[str] | None = None) -> dict[str, str]:
    """Environment with PYTHONDONTWRITEBYTECODE=1 and workspace (/src + package roots + root) prepended to PYTHONPATH so
    pre-installed site-packages wheels never shadow the edited workspace source."""
    paths: list[str] = []
    for rel in changed_py or ():
        parts = rel.replace(os.sep, "/").split("/")
        if len(parts) >= 3 and parts[0] in ("packages", "libs", "projects"):
            for cand in (os.path.join(root, parts[0], parts[1], "src"), os.path.join(root, parts[0], parts[1])):
                if os.path.isdir(cand) and cand not in paths:
                    paths.append(cand)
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


TB_FRAME_RX = re.compile(r'File "([^"]+)", line (\d+)')


def import_errors(root: str, changed_py: list[str]) -> tuple[list[str], list[str]]:
    """(errors caused by the change, other import failures) for up to IMPORT_MAX_MODULES changed modules."""
    caused, other = [], []
    env = _workspace_env(root, changed_py)
    mods = [(p, m) for p in changed_py if (m := importable(root, p))][:IMPORT_MAX_MODULES]
    changed_set = set(changed_py)
    for path, mod in mods:
        cwd = os.path.join(root, "src") if path.startswith("src/") else root
        try:
            r = subprocess.run([sys.executable, "-c", f"import {mod}"], cwd=cwd, env=env, capture_output=True,
                               text=True, timeout=IMPORT_TIMEOUT_S)
        except subprocess.TimeoutExpired:
            other.append(f"{mod}: import took over {IMPORT_TIMEOUT_S}s (not checked)")
            continue
        if r.returncode == 0:
            continue
        lines = r.stderr.strip().splitlines()
        exc_line = lines[-1].strip()[:160] if lines else "ImportError"
        loc = f"{path}:1"
        for fpath, lineno in reversed(TB_FRAME_RX.findall(r.stderr)):
            norm_f = fpath.replace(os.sep, "/")
            matched = next((p for p in changed_set if norm_f == p or norm_f.endswith("/" + p)), None)
            if matched:
                loc = f"{matched}:{lineno}"
                break
        tail = "\n    ".join(lines[-6:])
        missing = re.match(r"ModuleNotFoundError: No module named '([\w.]+)'", lines[-1] if lines else "")
        external = bool(missing) and not os.path.isdir(os.path.join(cwd, missing.group(1).split(".")[0]))
        # blame the change only when the traceback runs through a changed file and is not a missing third-party
        # package (an environment gap the hidden-test run does not have); otherwise it may be pre-existing
        through = any(p in r.stderr.replace(os.sep, "/") for p, _ in mods)
        (caused if through and not external else other).append(f"import {mod} -> {loc}: {exc_line}\n    {tail}")
    return caused, other


def empty_patch_recovery_hint(root: str) -> str:
    """When finalize.py sees an empty patch, surface cached SOURCE OF #1 from localize.txt for 1-call recovery."""
    tr_dir = os.path.join(TOOLS_DIR or os.path.join(root, ".git", "swe"), "traces")
    loc_file = os.path.join(tr_dir, "localize.txt")
    try:
        if os.path.isfile(loc_file):
            with open(loc_file, encoding="utf-8", errors="replace") as fh:
                txt = fh.read()
            idx = txt.find("SOURCE OF #1")
            if idx >= 0:
                end_idx = txt.find("----- end -----", idx)
                snippet = txt[idx : (end_idx + len("----- end -----") if end_idx >= 0 else idx + 1500)]
                return "\nCACHED LOCALIZATION FOR IMMEDIATE 1-CALL EDIT:\n" + snippet.strip()
    except OSError:
        pass
    rec_file = os.path.join(tr_dir, "recap.txt")
    try:
        if os.path.isfile(rec_file):
            with open(rec_file, encoding="utf-8", errors="replace") as fh:
                items = [ln.strip() for ln in fh if ln.strip()]
            if items:
                return "\n[RECAP: " + " ; ".join(items[-4:])[:280] + "]"
    except OSError:
        pass
    return ""


def run_finalize_smoke_check(root: str, changed_py: list[str], dry_run: bool = False) -> str:
    """Return cached passing smoke status or run a fast 12s pre-submit smoke check."""
    tr_dir = os.path.join(TOOLS_DIR or os.path.join(root, ".git", "swe"), "traces")
    sm_file = os.path.join(tr_dir, "last_smoke.txt")
    try:
        if os.path.isfile(sm_file):
            with open(sm_file, encoding="utf-8") as fh:
                sm_txt = fh.read().strip()
            if sm_txt.startswith("PASSED"):
                return f" [LAST SMOKE TEST: {sm_txt}]"
    except OSError:
        pass
    if dry_run or os.environ.get("SWE_DISABLE_AUTO_SMOKE") == "1" or not changed_py:
        return ""
    top_file = os.path.join(tr_dir, "top_test.txt")
    tpath, tfn = "", ""
    if os.path.isfile(top_file):
        try:
            with open(top_file, encoding="utf-8") as fh:
                parts = fh.read().strip().split("\t")
            tpath = parts[0].strip() if parts else ""
            tfn = parts[1].strip() if len(parts) > 1 else ""
        except OSError:
            pass
    if not tpath or not os.path.isfile(os.path.join(root, tpath)):
        return ""
    cmd = [sys.executable, "-m", "pytest", "-x", "-q", "--tb=short", "--no-header", "-o", "addopts=", tpath]
    if tfn:
        cmd.extend(["-k", tfn])
    label = f"{tpath}" + (f" -k {tfn}" if tfn else "")
    env = _workspace_env(root, changed_py)
    try:
        r = subprocess.run(cmd, cwd=root, env=env, capture_output=True, text=True, errors="replace", timeout=12)
        if r.returncode in (2, 4):
            fallback_cmd = [sys.executable, "-m", "pytest", "-x", "-q", "--tb=short", "--no-header", tpath]
            if tfn:
                fallback_cmd.extend(["-k", tfn])
            r = subprocess.run(fallback_cmd, cwd=root, env=env, capture_output=True, text=True, errors="replace", timeout=12)
        if r.returncode == 5 and tfn and os.path.getsize(os.path.join(root, tpath)) <= 30_000:
            retry_cmd = [sys.executable, "-m", "pytest", "-x", "-q", "--tb=short", "--no-header", "-o", "addopts=", tpath]
            r = subprocess.run(retry_cmd, cwd=root, env=env, capture_output=True, text=True, errors="replace", timeout=12)
            label = tpath
        if r.returncode == 5:
            return ""
        raw_out = (r.stdout + "\n" + r.stderr).lower()
        if r.returncode != 0 and " failed" not in raw_out and (" error in " in raw_out or " errors in " in raw_out):
            return ""
        status_str = f"PASSED ({label})" if r.returncode == 0 else f"FAILED ({label})"
        os.makedirs(tr_dir, exist_ok=True)
        with open(sm_file, "w", encoding="utf-8") as fh:
            fh.write(status_str + "\n")
        return f" [LAST SMOKE TEST: {status_str}]"
    except Exception:
        return ""


def _build_clean_diff(root: str) -> str:
    """Build unified diff including untracked non-scratch, non-protected files via temporary GIT_INDEX_FILE."""
    allowed: list[str] = []
    untracked_new: list[str] = []
    for code, path in status(root):
        if path.startswith(".git/") or PROTECTED.search(path):
            continue
        if code == "??":
            if not SCRATCH.search(path) and os.path.isfile(os.path.join(root, path)):
                untracked_new.append(path)
                allowed.append(path)
        else:
            allowed.append(path)
    if not allowed:
        return ""
    if not untracked_new:
        return git(root, "diff", "HEAD", "--", *allowed)
    cdir = os.path.join(TOOLS_DIR or os.path.join(root, ".git", "swe"), "candidates")
    os.makedirs(cdir, exist_ok=True)
    tmp_idx = os.path.join(cdir, f".idx.{os.getpid()}")
    try:
        if os.path.exists(tmp_idx):
            os.remove(tmp_idx)
        env = {**os.environ, "GIT_INDEX_FILE": tmp_idx}
        rt = subprocess.run(["git", "read-tree", "HEAD"], cwd=root, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
        if rt.returncode == 0:
            subprocess.run(["git", "add", "-N", "--", *untracked_new], cwd=root, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
            r = subprocess.run(["git", "diff", "HEAD", "--", *allowed], cwd=root, env=env, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, timeout=10)
            return r.stdout or ""
    finally:
        try:
            if os.path.exists(tmp_idx):
                os.remove(tmp_idx)
        except OSError:
            pass
    return git(root, "diff", "HEAD")


def _save_clean_candidate(root: str, smoke_note: str = "", undef_ok: bool = True) -> None:
    """Loop L6: Update best.diff from finalize only when non-regressing and never clobbering test_verified=True."""
    try:
        smoke_passed = "PASSED" in smoke_note
        smoke_failed = "FAILED" in smoke_note
        if smoke_failed or not undef_ok:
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
        if os.path.isfile(best_path) and prev_meta.get("test_verified") is True and not smoke_passed:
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
            "undef_ok": bool(undef_ok),
            "test_verified": bool(smoke_passed),
            "test_rc": 0 if smoke_passed else None,
            "failed_count": 0 if smoke_passed else None,
            "new_regressions": 0,
        }
        with open(meta_path, "w", encoding="utf-8") as fh:
            json.dump(meta, fh)
    except Exception:
        pass


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--root", default=None)
    a, _ = ap.parse_known_args(argv)
    root = os.path.realpath(a.root) if a.root else find_root()
    if not os.path.isdir(os.path.join(root, ".git")):
        print(f"ERROR: no git workspace at {root}")
        return 2
    msgs, reverted, deleted, kept_new, changed_py = [], [], [], [], []
    for code, path in status(root):
        untracked = code == "??"
        if path.startswith(".git/"):
            continue
        if PROTECTED.search(path):
            if untracked:
                deleted.append(path)
                if not a.dry_run:
                    os.remove(os.path.join(root, path))
            else:
                reverted.append(path)
                if not a.dry_run:
                    git(root, "checkout", "HEAD", "--", path)
            continue
        if untracked and SCRATCH.search(path):
            deleted.append(path)
            if not a.dry_run:
                os.remove(os.path.join(root, path))
            continue
        if untracked:
            kept_new.append(path)
        if path.endswith(".py") and code.strip() != "D" and os.path.isfile(os.path.join(root, path)):
            changed_py.append(path)
    if reverted:
        msgs.append("reverted protected files (the grader resets them anyway): " + ", ".join(reverted))
    if deleted:
        msgs.append(("would delete" if a.dry_run else "deleted") + " scratch/test files: " + ", ".join(deleted))
    if kept_new:
        msgs.append("NEW untracked files kept in the patch (delete them if they are not part of the fix): " + ", ".join(kept_new))
    errors = []
    undef_warnings = []
    for path in changed_py:
        full_p = os.path.join(root, path)
        try:  # ast.parse() + compile() in memory: no .pyc is written into the workspace
            with open(full_p, "rb") as fh:
                raw_bytes = fh.read()
            if raw_bytes and not raw_bytes.endswith(b"\n") and not a.dry_run:
                raw_bytes += b"\n"
                with open(full_p, "wb") as fh:
                    fh.write(raw_bytes)
            ast.parse(raw_bytes, filename=path)
            compile(raw_bytes, path, "exec", dont_inherit=True)
            undef_warnings.extend(ast_undefined_errors(raw_bytes, path))
            undef_warnings.extend(ast_export_warnings(raw_bytes, path))
        except SyntaxError as e:
            errors.append(f"{path}:{e.lineno}: {e.msg} -> {(e.text or '').strip()[:120]}")
        except Exception as e:  # unreadable file, null bytes, ...
            errors.append(f"{path}: {type(e).__name__}: {e}")
    broken, other = import_errors(root, changed_py) if not errors else ([], [])
    stat = git(root, "diff", "HEAD", "--stat").strip()
    print("\n".join(msgs) if msgs else "workspace clean: no protected or scratch files touched")
    if errors:
        print("SYNTAX ERRORS - fix these before submit_patch:\n  " + "\n  ".join(errors))
    if undef_warnings:
        print("UNDEFINED NAME WARNINGS - check for typos or missing imports before submit_patch:\n  " + "\n  ".join(undef_warnings))
    if broken:
        print("IMPORT ERRORS caused by your change - every hidden test fails until you fix them:\n  " + "\n  ".join(broken))
        errors += broken
    if other:
        print("note: import failures that do not run through your changed files (probably pre-existing):\n  "
              + "\n  ".join(other))
    empty_patch = not stat and not kept_new
    if empty_patch:
        rec_hint = empty_patch_recovery_hint(root)
        print("WARNING: the patch is EMPTY. Make the source change before calling submit_patch.\n" + install_editor(root) + rec_hint)
    else:
        print("PATCH:\n" + (stat or "(only new files)"))
    if errors:
        best_diff = os.path.join(TOOLS_DIR or os.path.join(root, ".git", "swe"), "candidates", "best.diff")
        if os.path.isfile(best_diff):
            print("ROLLBACK AVAILABLE (Loop L6 clean candidate): git checkout -- . && git apply /workspace/.git/swe/candidates/best.diff")
    if not errors and (stat or kept_new):
        smoke_note = run_finalize_smoke_check(root, changed_py, dry_run=a.dry_run) if os.environ.get("SWE_ENABLE_AUTO_SMOKE") == "1" else ""
        if not a.dry_run:
            _save_clean_candidate(root, smoke_note=smoke_note, undef_ok=(not undef_warnings))
        print("OK: call submit_patch now." + smoke_note + telemetry_footer(root))
    return 1 if (errors or empty_patch) else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except Exception as e:
        print(f"finalize failed ({type(e).__name__}: {e}); check git status and git diff --stat with run_command, then submit_patch.")
        sys.exit(0)
