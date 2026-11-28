#!/usr/bin/env python3
"""Rank the repository symbols most likely to need editing for an issue. Offline, stdlib only, read-only.

Signals (validated on the 114 dev tasks, see paper/PAPER.md):
  ident    identifiers / dotted names / file paths / module stems from the query resolved against symbol names
           (exact -> dotted suffix -> case-insensitive -> substring, plus file-stem anchoring)
  calls    1-hop intra-repository forward callees, reverse callers, and base-class/subclass inheritance edges
  bm25     Okapi BM25 over symbol name tokens (x2) + source tokens (with typing-annotation noise filtered)
  literal  exact quoted strings / error messages / dunder attributes from the query found in source lines
Fusion is mode-dependent: with resolved identifiers (anchored) all lists are fused by reciprocal rank;
without them only the lexical lists are used, because fusing weak anchors dilutes BM25.

Usage: run_skill_script(skill_name="swe", file_path="scripts/localize.py",
                        args={"query": "<identifiers, paths, error text, key words from the issue>"})
Optional: --k N (default 25), --root DIR (default: auto-detect the git workspace).
"""
from __future__ import annotations

import argparse
import ast
import math
import os
import re
import subprocess
import sys
import time
from collections import Counter, defaultdict

T0 = time.monotonic()
TIME_BUDGET_S = 30.0         # stop indexing new files after this; ranking still runs on what was indexed
MAX_FILES = 6000
MAX_FILE_BYTES = 800_000
MAX_OUT_CHARS = 3600          # compaction-safe ranked list, files, literals, tests (prevents ADK 14,336-tok cliff)
SOURCE_MAX_LINES, SOURCE_MAX_CHARS = 65, 3000  # rank-1 (and compact rank-2) source shown inline
SOURCE2_MAX_LINES = 45
SKIP_DIRS = frozenset({".git", ".hg", ".svn", "node_modules", ".venv", "venv", "env", ".env", "build", "dist",
                       "site-packages", "__pycache__", ".tox", ".nox", ".eggs", ".mypy_cache", ".pytest_cache",
                       ".ruff_cache", "htmlcov", ".idea", ".vscode"})
TEST_RX = re.compile(r"(^|/)(tests?|testing)/|(^|/)test_[^/]*\.py$|_test\.py$|(^|/)conftest\.py$")
AUX_RX = re.compile(r"(^|/)(docs?|docs_src|examples?|benchmarks?|scripts|tools|tutorials?)/")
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
    elif elapsed >= 120.0 and not advice:
        try:
            st = subprocess.run(["git", "-C", root, "status", "--porcelain=v1"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, timeout=5)
            if not st.stdout.strip():
                advice = "NO EDIT YET: patch=0B — apply your minimal source edit immediately"
        except Exception:
            pass
    if not advice and elapsed < flush_s:
        return ""
    msg = f"\n[BUDGET: elapsed={elapsed:.0f}s | script_calls={calls}"
    if advice:
        msg += f" | {advice}"
    msg += "]"
    return msg


SCRATCH = re.compile(
    r"(^|/)(repro\w*|reproduce\w*|debug\w*|scratch\w*|tmp\w*|temp\w*|check_\w+|verify\w*|try_\w+|"
    r"poc\w*|issue_\d+\w*|\w+_repro\w*|\w+_scratch\w*|\w+_debug\w*|\w+_check\w*|\w+_verify\w*|\w+_poc\w*|\w+_bug\w*|nohup)\.(py|sh|txt|log|out|json)$|"
    r"\.(orig|rej|bak|swp|patch|diff)$|^tmp/"
)


def _prune_untracked_scratch(root: str) -> None:
    """Prune untracked scratch/debug files (including nested tmp/) without touching .git or tracked files."""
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


# ---- shared with locstudy.signals (includes typing boilerplate stop-words so __exit__ signatures don't pollute BM25) ----
STOP = frozenset("""a an the and or of to in on for with is are be was were it this that as by at from not no can
could should would will may might do does did has have had i we you they he she my our your if then else when
but so use using used get set add new return true false none self cls def class import from print len list dict
str int float bool type object value values key keys item items error errors issue bug fix fixes fixed closes
closed resolves resolved pr description summary feature support example code test tests python version file files
function method optional union callable sequence iterable tuple mapping any literal annotated baseexception
exception tracebacktype""".split())
_SPLIT = re.compile(r"[A-Z]+(?=[A-Z][a-z]|[0-9]|\b)|[A-Za-z][a-z0-9]*|[0-9]+")
_PR_BOILERPLATE_RX = re.compile(
    r"(?ms)^##+\s*(?:Type of changes|Checklist)\b.*?(?=^##+\s+(?!Type of changes|Checklist)|\Z)"
    r"|^-\s*\[[xX ]\]\s*[^\n]+$"
    r"|Please describe your changes here\.[^\n]*"
    r"|(?i:\b(?:this\s+pr\s+)?(?:fixes|closes|resolves)\s+#\d+\b)"
    r"|^##+\s*(?:Description|Summary|Context|Related)\s*$"
)
_URL_RX = re.compile(r"https?://github\.com/[^\s)\"'>]+")
_NAMED_GROUP_RX = re.compile(r"\(\?P<([A-Za-z_]\w*)>")


def clean_query(text: str) -> str:
    """Strip GitHub PR template checklists and repository URLs so issue keywords are never diluted,
    preserving any .py file path embedded in permalinks."""
    norm = (text or "").replace("\r\n", "\n")

    def _preserve_py(m: re.Match) -> str:
        url = m.group(0)
        py_match = re.search(r"/(?:blob|tree|raw)/[^/]+/([^\s#\"'>]+?\.py)", url)
        if py_match:
            return f" {py_match.group(1)} "
        return " "

    norm = _URL_RX.sub(_preserve_py, norm)
    cleaned = _PR_BOILERPLATE_RX.sub(" ", norm)
    cleaned = re.sub(r"[\[\]]", " ", cleaned)
    fallback = re.sub(r"[\[\]]", " ", norm)
    return cleaned.strip() or fallback.strip()


def toks(s: str) -> list[str]:
    return [t.lower() for t in _SPLIT.findall(s.replace("_", " ")) if t.lower() not in STOP and len(t) > 1]


_IDENT = [re.compile(p) for p in (r"`([^`\n]{2,80})`", r"\b([A-Za-z_]\w*(?:\.[A-Za-z_]\w*)+)\b",
                                  r"\b([A-Z]+[a-z0-9]+(?:[A-Z]+[a-z0-9]+)+|[A-Z]{2,}[a-z0-9]*)\b",
                                  r"\b([A-Z][a-z0-9]{3,})\b",
                                  r"\b(_?[a-z][a-z0-9]*_[a-z0-9_]+)\b",
                                  r"\b(__[a-z][a-z0-9_]*__)\b", r"\b([A-Za-z_]\w{2,})\(")]
_TRACE = re.compile(r'File "([^"]+?\.py)", line \d+, in (\w+)')
_NON_PY_EXT = re.compile(r"\.(?:md|rst|txt|json|ya?ml|toml|ini|cfg|html|css|js|ts|sh|com|org|io|net)$", re.I)


def extract_identifiers(text: str) -> list[str]:
    seen: Counter = Counter()
    cleaned = clean_query(text)
    for rx in _IDENT:
        for m in rx.finditer(cleaned):
            tok = m.group(1).strip().strip("()").split("(")[0]
            for t in re.split(r"[\s,]+", tok):
                t = t.strip(".:;'\"")
                if len(t) >= 3 and (t == "File" or t.lower() not in STOP) and not t.isdigit() and not _NON_PY_EXT.search(t):
                    seen[t] += 1
    if re.search(r"\breturn\s+annotations?\b", cleaned, re.I):
        seen["return_annotation"] += 2
    return [t for t, _ in seen.most_common()]


class BM25:
    """Okapi BM25 (k1=1.2, b=0.75) over token lists; pure Python, sparse postings."""

    def __init__(self, docs: list[list[str]], k1: float = 1.2, b: float = 0.75):
        self.n = len(docs)
        avg = (sum(len(d) for d in docs) / self.n) if self.n else 1.0
        self.norm = [k1 * (1 - b + b * len(d) / (avg or 1.0)) for d in docs]
        self.k1 = k1
        self.post: dict[str, list[tuple[int, int]]] = defaultdict(list)
        for i, d in enumerate(docs):
            for t, f in Counter(d).items():
                self.post[t].append((i, f))
        self.idf = {t: math.log(1 + (self.n - len(p) + 0.5) / (len(p) + 0.5)) for t, p in self.post.items()}

    def scores(self, query: list[str]) -> dict[int, float]:
        out: dict[int, float] = defaultdict(float)
        for t in set(query):
            posts = self.post.get(t, ())
            for i, f in posts:
                out[i] += self.idf[t] * f * (self.k1 + 1) / (f + self.norm[i])
            if len(posts) < 3 and len(t) >= 4 and t.endswith("s") and not t.endswith(("ss", "us", "is")):
                stem = t[:-1]
                for i, f in self.post.get(stem, ()):
                    out[i] += 0.75 * self.idf[stem] * f * (self.k1 + 1) / (f + self.norm[i])
        return out


def rrf(lists: list[list[str]], k: int = 60, depth: int = 200, weights: list[float] | None = None) -> dict[str, float]:
    s: dict[str, float] = defaultdict(float)
    ws = weights or [1.0] * len(lists)
    for lst, w in zip(lists, ws):
        for r, n in enumerate(lst[:depth]):
            s[n] += w / (k + r + 1)
    return s


# ---- workspace discovery ----
def find_root(cli_root: str | None) -> str:
    if cli_root:  # explicit choice always wins
        return os.path.realpath(cli_root)
    cands = [os.environ.get("SWE_WORKSPACE"), os.environ.get("PWD"),
             *os.environ.get("PYTHONPATH", "").split(os.pathsep), "/workspace"]
    for c in cands:
        if c and os.path.isdir(os.path.join(c, ".git")):
            return os.path.realpath(c)
    for c in cands:
        if c and os.path.isdir(c) and os.path.realpath(c) != os.path.realpath(os.getcwd()):
            return os.path.realpath(c)
    return "/workspace"


def list_py_files(root: str) -> list[str]:
    try:
        out = subprocess.run(["git", "-C", root, "ls-files", "-z", "--cached", "--others", "--exclude-standard",
                              "--", "*.py"], capture_output=True, timeout=20, check=True).stdout
        files = sorted({f for f in out.decode("utf-8", "replace").split("\0") if f.endswith(".py")})
        files = [f for f in files if not (set(f.split("/")[:-1]) & SKIP_DIRS)]
        if files:
            return files[:MAX_FILES]
    except Exception:
        pass
    files = []
    for dp, dns, fns in os.walk(root):
        dns[:] = sorted(d for d in dns if d not in SKIP_DIRS and not d.startswith("."))
        for fn in sorted(fns):
            if fn.endswith(".py"):
                files.append(os.path.relpath(os.path.join(dp, fn), root).replace(os.sep, "/"))
                if len(files) >= MAX_FILES:
                    return files
    return files


def module_name(path: str) -> str:
    parts = path[:-3].split("/")
    if parts and parts[0] in ("src", "lib") and len(parts) > 1:
        parts = parts[1:]
    if parts[-1] == "__init__" and len(parts) > 1:
        parts = parts[:-1]
    return ".".join(parts)


# ---- symbol table ----
class Sym:
    __slots__ = ("qual", "short", "path", "start", "end", "sig", "doc", "text", "aux", "calls", "body_start", "bases", "passthrough")

    def __init__(self, qual, short, path, start, end, sig, doc, text, aux, calls=(), body_start=None, bases=(), passthrough=False):
        self.qual, self.short, self.path, self.start, self.end = qual, short, path, start, end
        self.sig, self.doc, self.text, self.aux, self.calls = sig, doc, text, aux, tuple(calls)
        self.body_start = body_start if body_start is not None else start
        self.bases = tuple(bases)
        self.passthrough = bool(passthrough)


def _signature(lines: list[str], node) -> str:
    """The def/class header, joined across continuation lines (at most 4)."""
    i, out, depth = node.lineno - 1, [], 0
    while i < len(lines) and len(out) < 4:
        s = lines[i].strip()
        out.append(s)
        depth += s.count("(") + s.count("[") - s.count(")") - s.count("]")
        if s.endswith(":") and depth <= 0:
            break
        i += 1
    sig = " ".join(out)
    return sig if len(sig) <= 140 else sig[:137] + "..."


def _is_passthrough_fn(node: ast.AST) -> bool:
    """True when a function/method has a single non-branching return/super-call statement after its docstring,
    or delegates directly to a submodule function of the exact same name (e.g. v2.get_definitions)."""
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return False
    body = list(getattr(node, "body", ()) or ())
    if (body and isinstance(body[0], ast.Expr)
            and isinstance(getattr(body[0], "value", None), ast.Constant)
            and isinstance(body[0].value.value, str)):
        body = body[1:]
    for sub in ast.walk(node):
        if isinstance(sub, ast.Call) and isinstance(sub.func, ast.Attribute):
            if sub.func.attr == node.name and isinstance(sub.func.value, ast.Name) and sub.func.value.id not in ("self", "cls", "super"):
                return True
    if len(body) != 1:
        return False
    stmt = body[0]
    if not (isinstance(stmt, ast.Return) or (isinstance(stmt, ast.Expr) and isinstance(getattr(stmt, "value", None), ast.Call))):
        return False
    for sub in ast.walk(stmt):
        if isinstance(sub, (ast.If, ast.IfExp, ast.For, ast.AsyncFor, ast.While, ast.Try, ast.With, ast.AsyncWith,
                            ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
            return False
    return True


def _extract_calls(node: ast.AST) -> list[str]:
    calls: list[str] = []
    type_refs: list[str] = []
    attrs: list[str] = []
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        for a in (*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs):
            if len(a.arg) >= 6 and "_" in a.arg and a.arg.lower() not in STOP and a.arg not in attrs:
                attrs.append(a.arg)
    for sub in ast.walk(node):
        if isinstance(sub, ast.Call):
            fn = sub.func
            name = fn.id if isinstance(fn, ast.Name) else fn.attr if isinstance(fn, ast.Attribute) else ""
            if len(name) >= 3 and (name == "File" or name.lower() not in STOP) and name not in calls:
                calls.append(name)
            if isinstance(fn, ast.Attribute) and isinstance(fn.value, ast.Name) and fn.value.id not in ("self", "cls") and len(fn.attr) >= 3:
                dname = f"{fn.value.id}.{fn.attr}"
                if dname not in calls:
                    calls.append(dname)
        elif isinstance(sub, ast.Attribute):
            aname = sub.attr
            if isinstance(sub.value, ast.Name) and sub.value.id not in ("self", "cls") and len(aname) >= 3:
                dname = f"{sub.value.id}.{aname}"
                if dname not in attrs and dname not in calls:
                    attrs.append(dname)
            if len(aname) >= 4 and (aname == "File" or aname.lower() not in STOP) and aname not in calls:
                if aname[0].isupper() and aname not in type_refs:
                    type_refs.append(aname)
                elif not aname[0].isupper() and aname not in attrs:
                    attrs.append(aname)
        elif isinstance(sub, ast.Name) and isinstance(sub.ctx, ast.Load):
            nname = sub.id
            if len(nname) >= 4 and nname[0].isupper() and (nname == "File" or nname.lower() not in STOP) and nname not in calls and nname not in type_refs:
                type_refs.append(nname)
    return (calls[:24] + type_refs[:16] + attrs[:32])[:64]


def _extract_bases(node: ast.ClassDef) -> list[str]:
    bases: list[str] = []
    for b in getattr(node, "bases", ()):
        target = b.value if isinstance(b, ast.Subscript) else b
        name = target.id if isinstance(target, ast.Name) else target.attr if isinstance(target, ast.Attribute) else ""
        if len(name) >= 2 and name not in ("object", "ABC", "Generic", "Protocol") and name not in bases:
            bases.append(name)
    return bases[:8]


def _body_start_lineno(node: ast.AST, default_start: int) -> int:
    body = getattr(node, "body", None) or []
    if (len(body) > 1 and isinstance(body[0], ast.Expr)
            and isinstance(getattr(body[0], "value", None), ast.Constant)
            and isinstance(body[0].value.value, str)):
        return getattr(body[1], "lineno", default_start)
    if body:
        return getattr(body[0], "lineno", default_start)
    return default_start


def _is_overload_stub(node: ast.AST) -> bool:
    """True when `node` is a @typing.overload / @overload stub whose body is only ellipsis/pass/docstring."""
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return False
    decs = getattr(node, "decorator_list", ()) or ()
    has_overload = False
    for d in decs:
        dname = d.id if isinstance(d, ast.Name) else d.attr if isinstance(d, ast.Attribute) else ""
        if dname == "overload":
            has_overload = True
            break
    if not has_overload:
        return False
    stmts = list(getattr(node, "body", ()) or ())
    for st in stmts:
        if isinstance(st, ast.Pass):
            continue
        if isinstance(st, ast.Expr) and isinstance(getattr(st, "value", None), ast.Constant):
            val = st.value.value
            if val is Ellipsis or isinstance(val, str):
                continue
        return False
    return True


def _extract_module_constants(tree: ast.Module, mod: str, path: str, lines: list[str], aux: bool, covered: set[int]) -> list[Sym]:
    """Index top-level UPPER_CASE constants, TypeAliases, and multi-line dispatch dicts/tables (>= 3 lines)."""
    out: list[Sym] = []
    type_alias_cls = getattr(ast, "TypeAlias", ())
    for node in tree.body:
        names: list[str] = []
        val_node = getattr(node, "value", None)
        if isinstance(node, ast.Assign):
            names = [t.id for t in node.targets if isinstance(t, ast.Name)]
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            names = [node.target.id]
        elif type_alias_cls and isinstance(node, type_alias_cls) and isinstance(node.name, ast.Name):
            names = [node.name.id]
        if not names:
            continue
        start = getattr(node, "lineno", 1)
        end = getattr(node, "end_lineno", start) or start
        span_len = end - start + 1
        is_collection = isinstance(val_node, (ast.Dict, ast.List, ast.Set, ast.Tuple, ast.Call))
        for name in names:
            if len(name) >= 3 and (
                (name.isupper() and any(c.isalpha() for c in name))
                or (is_collection and span_len >= 3)
                or (type_alias_cls and isinstance(node, type_alias_cls))
            ):
                covered.update(range(start, end + 1))
                text = "\n".join(lines[start - 1 : min(end, start + 40)])
                sig = lines[start - 1].strip()[:140] if start <= len(lines) else name
                out.append(
                    Sym(
                        f"{mod}.{name}",
                        name,
                        path,
                        start,
                        end,
                        sig,
                        "",
                        text,
                        aux,
                        (),
                        body_start=start,
                        bases=(),
                    )
                )
    return out


def symbols_of(path: str, src: str) -> list[Sym]:
    aux = bool(AUX_RX.search(path))
    mod = module_name(path)
    lines = src.splitlines()
    try:
        tree = ast.parse(src)
    except (SyntaxError, ValueError, RecursionError):
        return [Sym(mod, os.path.basename(path), path, 1, max(1, len(lines)), "(unparsable module)", "", src, aux)]
    out: list[Sym] = []
    covered: set[int] = set()

    def visit(body, prefix: list[str]):
        non_stub_names = {
            n.name
            for n in body
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and not _is_overload_stub(n)
        }
        for node in body:
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                continue
            start = min([node.lineno] + [d.lineno for d in getattr(node, "decorator_list", [])])
            end = getattr(node, "end_lineno", None) or node.lineno
            covered.update(range(start, end + 1))
            if _is_overload_stub(node) and node.name in non_stub_names:
                continue
            names = prefix + [node.name]
            try:
                doc = (ast.get_docstring(node) or "").strip().splitlines()
            except Exception:
                doc = []
            doc1 = doc[0][:80] if doc else ""
            if isinstance(node, ast.ClassDef):
                members = [n for n in node.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]
                head_end = (min(n.lineno for n in members) - 1) if members else end
                head_text = "\n".join(lines[start - 1:max(start, head_end)])
                text = head_text + "\n" + " ".join(n.name for n in members)
                rx_groups = [f"rx:{g.lower()}" for g in _NAMED_GROUP_RX.findall(head_text) if len(g) >= 3 and g.lower() not in STOP]
                calls = [] if aux else list(dict.fromkeys([*(n.name for n in members), *rx_groups[:32]]))
                bstart = start
                bases = _extract_bases(node)
                fn_members = [n for n in members if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
                pt = bool(fn_members) and all(_is_passthrough_fn(m) for m in fn_members) and not rx_groups
            else:
                text = "\n".join(lines[start - 1:end])
                calls = [] if aux else _extract_calls(node)
                bstart = _body_start_lineno(node, start)
                bases = []
                pt = _is_passthrough_fn(node)
            out.append(Sym(mod + "." + ".".join(names), ".".join(names), path, start, end,
                           _signature(lines, node), doc1, text, aux, calls, body_start=bstart, bases=bases, passthrough=pt))
            if isinstance(node, ast.ClassDef):
                visit(node.body, names)

    visit(tree.body, [])
    out.extend(_extract_module_constants(tree, mod, path, lines, aux, covered))
    rest = [ln for i, ln in enumerate(lines, 1) if i not in covered and ln.strip()]
    if rest:
        out.append(Sym(mod + ".<module>", "<module>", path, 1, len(lines), "module-level code (imports, constants)",
                       "", "\n".join(rest), aux))
    return out


# ---- query analysis ----
_QUOTED = re.compile(r"\"([^\"\n]{6,160})\"|'([^'\n]{6,160})'|`([^`\n]{6,160})`")
_SHORT_BACKTICK = re.compile(r"`([A-Z0-9][A-Za-z0-9_.-]{1,15})`")
_ERRLINE = re.compile(r"\b[A-Z]\w*(?:Error|Exception|Warning):[ \t]*([^\n]{6,160})")
_PATHLIKE = re.compile(r"\b([\w./-]+\.py)\b")
_WORD_TOK = re.compile(r"\b([A-Za-z_][A-Za-z0-9_]{3,})\b")


def literals(query: str) -> list[str]:
    out = []
    for m in _QUOTED.finditer(query):
        s = next(g for g in m.groups() if g)
        if len(toks(s)) >= 1 and not re.fullmatch(r"[\w.]+", s):  # identifiers are handled by `ident`
            out.append(s.strip())
    for m in _ERRLINE.finditer(query):
        out.append(m.group(1).strip().strip("'\"."))
    short_bt = [m.group(1).strip() for m in _SHORT_BACKTICK.finditer(query)]
    if len(short_bt) >= 2:
        for sb in short_bt:
            if len(sb) >= 3 and sb not in out:
                out.append(sb)
    seen, res = set(), []
    for s in out:
        if len(s) >= 3 and s not in seen:
            seen.add(s)
            res.append(s)
    return res[:8]


class Index:
    def __init__(self, syms: list[Sym]):
        self.syms = syms
        self.by_qual: dict[str, Sym] = {}
        self.by_tail: dict[str, list[str]] = defaultdict(list)
        self.by_tail_lower: dict[str, list[str]] = defaultdict(list)
        self.by_path: dict[str, list[Sym]] = defaultdict(list)
        self.by_stem_lower: dict[str, list[str]] = defaultdict(list)
        self.by_caller: dict[str, list[str]] = defaultdict(list)
        self.by_base_lower: dict[str, list[str]] = defaultdict(list)
        for s in syms:
            prev = self.by_qual.get(s.qual)
            if prev is None:
                self.by_qual[s.qual] = s
            elif 0 <= (s.start - prev.end) <= 45:
                prev.end = max(prev.end, s.end)
                prev.text = prev.text + "\n" + s.text
                prev.calls = tuple(dict.fromkeys([*prev.calls, *s.calls]))
            elif (s.end - s.body_start) > (prev.end - prev.body_start) * 1.5:
                self.by_qual[s.qual] = s
            self.by_path[s.path].append(s)
            if s.short == "<module>":
                continue
            tail = s.qual.rsplit(".", 1)[-1]
            if s.qual not in self.by_tail[tail]:
                self.by_tail[tail].append(s.qual)
            if s.qual not in self.by_tail_lower[tail.lower()]:
                self.by_tail_lower[tail.lower()].append(s.qual)
            if not s.aux:
                for cname in s.calls:
                    if s.qual not in self.by_caller[cname]:
                        self.by_caller[cname].append(s.qual)
            for bname in s.bases:
                if s.qual not in self.by_base_lower[bname.lower()]:
                    self.by_base_lower[bname.lower()].append(s.qual)
        for path in self.by_path:
            stem = os.path.splitext(os.path.basename(path))[0].lower().lstrip("_")
            if len(stem) >= 4 and stem != "init":
                self.by_stem_lower[stem].append(path)

    def resolve(self, tok: str) -> list[tuple[int, str]]:
        if tok in self.by_qual:
            return [(0, tok)]
        tail = tok.rsplit(".", 1)[-1]
        out = [(1, q) for q in self.by_tail.get(tail, ()) if q.endswith("." + tok) or q.rsplit(".", 1)[-1] == tok]
        if out:
            return out
        if "." in tok:
            dcallers = [q for q in self.by_caller.get(tok, ()) if not self.by_qual[q].aux]
            if 1 <= len(dcallers) <= 6:
                return [(1, q) for q in dcallers]
            prefix = tok.split(".", 1)[0]
            if prefix == "inspect":
                icallers: list[str] = []
                for cname, cqs in self.by_caller.items():
                    if cname.startswith("inspect."):
                        for cq in cqs:
                            if not self.by_qual[cq].aux and cq not in icallers:
                                icallers.append(cq)
                                parent_q = cq.rsplit(".", 1)[0]
                                if parent_q in self.by_qual and parent_q not in icallers:
                                    icallers.append(parent_q)
                if 1 <= len(icallers) <= 10:
                    return [(1, q) for q in icallers]
        # A single TitleCase word (e.g. "Clear", "Allow") that is not an exact CapWords symbol in `by_tail`
        # is a sentence-initial English word, never a lowercase method name.
        if tok.isalpha() and tok.istitle():
            return []
        # All-uppercase prose acronyms without underscores (e.g. "HTML", "URL", "HTTP") only resolve via
        # exact `by_tail` above or a named regex capture group `(?P<name>...)` (`rx:<name>`), never lowercase methods.
        if tok.isupper() and "_" not in tok:
            rx_callers = [q for q in self.by_caller.get(f"rx:{tail.lower()}", ()) if not self.by_qual[q].aux]
            if 1 <= len(rx_callers) <= 4:
                return [(1, q) for q in rx_callers]
            return []
        out = [(2, q) for q in self.by_tail_lower.get(tail.lower(), ())]
        if out:
            return out
        if (("." in tok or "_" in tail) and len(tail) >= 5) or (not tok.isupper() and len(tail) >= 6):
            callers = [q for q in self.by_caller.get(tail, ()) if not self.by_qual[q].aux]
            if 1 <= len(callers) <= 14:
                return [(2, q) for q in callers]
        if len(tail) < 6:
            return []
        low = tail.lower()
        return [(3, q) for q in self.by_qual if low in q.rsplit(".", 1)[-1].lower()][:50]


_GENERIC_TAILS = frozenset({
    "get", "post", "put", "delete", "patch", "head", "options", "trace",
    "responses", "routes", "router", "app", "client", "main", "run", "call",
    "init", "new", "copy", "update", "pop", "clear", "items", "keys", "values",
})
_GENERIC_STEMS = frozenset({
    "responses", "config", "compat", "constants", "base", "main", "core",
})


def rank_ident(
    idx: Index,
    query: str,
    bm_qual_scores: dict[str, float] | None = None,
) -> tuple[list[str], list[str]]:
    weights = (1.0, 0.8, 0.5, 0.2)
    score: dict[str, float] = defaultdict(float)
    anchors = []
    q_clean = clean_query(query)
    file_bm: dict[str, float] = defaultdict(float)
    if bm_qual_scores:
        for qk, bval in bm_qual_scores.items():
            sym_b = idx.by_qual.get(qk)
            if sym_b and bval > file_bm[sym_b.path]:
                file_bm[sym_b.path] = bval
    toks_ = [fn for _, fn in _TRACE.findall(q_clean)] + extract_identifiers(q_clean)
    for pos, tok in enumerate(toks_[:40]):
        if "." in tok:
            prefix, tail = tok.rsplit(".", 1)
            if tail.lower() in _GENERIC_TAILS and prefix[:1].islower() and tok not in idx.by_qual:
                continue
        elif tok.lower() in _GENERIC_TAILS and tok not in idx.by_tail:
            continue
        hits = idx.resolve(tok)
        if not hits:
            continue
        anchors.append(tok)
        w = 1.0 / (1 + math.log1p(len(hits))) / (1 + 0.05 * pos)
        for tier, q in hits:
            bm_mult = 1.0
            if bm_qual_scores and len(hits) >= 2:
                sym_h = idx.by_qual.get(q)
                fb = file_bm.get(sym_h.path, 0.0) if sym_h else 0.0
                bm_mult = 1.0 + 0.18 * min(3.0, bm_qual_scores.get(q, 0.0) + 0.30 * fb)
            score[q] += w * weights[tier] * bm_mult
    # file paths named in the query anchor every symbol of that file
    for p in sorted({m.group(1).lstrip("./") for m in _PATHLIKE.finditer(q_clean)}):
        for path, syms in idx.by_path.items():
            if path == p or path.endswith("/" + p):
                for s in syms:
                    score[s.qual] += 0.35 if s.short != "<module>" else 0.1
                if p not in anchors:
                    anchors.append(p)
    # module/file stems named in the query (e.g. "traceback" -> rich/traceback.py, "file_proxy" -> rich/file_proxy.py)
    seen_words = {
        w.lower().lstrip("_")
        for w in _WORD_TOK.findall(q_clean)
        if w.lower() not in STOP and w.lower().lstrip("_") not in _GENERIC_STEMS
    }
    if re.search(r"\b(?:Base)?Exception\.__\w+__", q_clean):
        seen_words.add("traceback")
    for w in sorted(seen_words):
        paths = [p for p in idx.by_stem_lower.get(w, ()) if not AUX_RX.search(p)]
        if 1 <= len(paths) <= 3:
            for path in paths:
                for s in idx.by_path[path]:
                    if s.short != "<module>":
                        if bm_qual_scores is None or bm_qual_scores.get(s.qual, 0.0) > 0:
                            score[s.qual] += 0.35 / len(paths)
                if path not in anchors:
                    anchors.append(path)
    # base classes named in the query (e.g. "TextIOBase" -> FileProxy(io.TextIOBase))
    for tok in toks_[:24]:
        bkey = tok.rsplit(".", 1)[-1].lower()
        subclasses = [q for q in idx.by_base_lower.get(bkey, ()) if not idx.by_qual[q].aux]
        if 1 <= len(subclasses) <= 6:
            for sub_q in subclasses:
                score[sub_q] += 0.45 / len(subclasses)
                for m_sym in idx.by_path.get(idx.by_qual[sub_q].path, ()):
                    if m_sym.qual.startswith(sub_q + "."):
                        score[m_sym.qual] += 0.35 / len(subclasses)
            if tok not in anchors:
                anchors.append(tok)
    for q in list(score):
        sym_q = idx.by_qual[q]
        if sym_q.aux:
            score[q] *= _aux_multiplier(sym_q.path, query) * 0.5
    ranked = [q for q, _ in sorted(score.items(), key=lambda x: (-x[1], x[0]))]
    return ranked, anchors[:8]


def _sibling_variants(name: str) -> list[str]:
    """Return parallel sync/async sibling symbol names (e.g. AsyncClient <-> Client, aclose <-> close)."""
    out: list[str] = []
    if name.startswith("Async") and len(name) > 5 and name[5:6].isupper():
        out.append(name[5:])
        out.append("Sync" + name[5:])
    elif name.startswith("Sync") and len(name) > 4 and name[4:5].isupper():
        out.append("Async" + name[4:])
        out.append(name[4:])
    elif name[:1].isupper() and not name.isupper():
        out.append("Async" + name)
        out.append("Sync" + name)
    elif name.startswith("async_") and len(name) > 6:
        out.append(name[6:])
        out.append("sync_" + name[6:])
    elif name.startswith("sync_") and len(name) > 5:
        out.append("async_" + name[5:])
        out.append(name[5:])
    elif name in ("__aenter__", "__aexit__", "aclose", "aread", "awrite", "asend", "arequest"):
        out.append(name.replace("a", "", 1))
    elif name in ("__enter__", "__exit__", "close", "read", "write", "send", "request"):
        out.append(("__a" + name[2:]) if name.startswith("__") else ("a" + name))
    return out


def rank_call_graph(
    idx: Index,
    ident_ranked: list[str],
    query: str = "",
    bm_qual_scores: dict[str, float] | None = None,
) -> list[str]:
    """Propagate score along 1-hop forward callees, 1-hop reverse callers, subclass/base-class inheritance,
    and sync/async parallel sibling symbols, weighted by query lexical overlap and multi-anchor convergence."""
    score: dict[str, float] = defaultdict(float)
    anchor_reach: dict[str, set[str]] = defaultdict(set)
    q_set = set(toks(query)) if query else set()

    def _q_boost(qual: str) -> float:
        if bm_qual_scores and qual in bm_qual_scores:
            return 1.0 + min(2.5, 0.18 * bm_qual_scores[qual])
        if not q_set:
            return 1.0
        sym_t = idx.by_qual.get(qual)
        if not sym_t:
            return 1.0
        overlap = len(q_set & set(toks(sym_t.short + " " + sym_t.sig)))
        return 1.0 + 0.35 * overlap

    for rank, q in enumerate(ident_ranked[:10]):
        sym = idx.by_qual.get(q)
        if not sym:
            continue
        tail = sym.qual.rsplit(".", 1)[-1]
        base_w = 0.65 / (1 + 0.25 * rank)
        is_big_class = sym.sig.startswith("class ") and len(sym.calls) > 6
        # 1. Forward 1-hop callees invoked/referenced by `sym`
        for cname in sym.calls:
            targets = idx.by_tail.get(cname, ())
            if 1 <= len(targets) <= 18:
                w = base_w / (1 + math.log1p(len(targets)))
                for tq in targets:
                    if tq != q:
                        tsym = idx.by_qual[tq]
                        if is_big_class and _q_boost(tq) <= 1.0:
                            continue
                        same_file = 1.35 if tsym.path == sym.path else 1.0
                        score[tq] += w * same_file * _q_boost(tq)
                        anchor_reach[tq].add(tail)
        # 2. Reverse 1-hop callers that invoke or reference `sym`
        callers = idx.by_caller.get(tail, ())
        if 1 <= len(callers) <= 32:
            pt_boost = 1.35 if sym.passthrough else 1.0
            cw = (0.55 * pt_boost / (1 + 0.25 * rank)) / (1 + math.log1p(len(callers)))
            for cq in callers:
                if cq != q:
                    csym = idx.by_qual[cq]
                    same_file = 1.35 if csym.path == sym.path else 1.0
                    score[cq] += cw * same_file * _q_boost(cq)
                    anchor_reach[cq].add(tail)
        # 3. Subclasses inheriting from `sym` (or base classes of `sym`)
        for sub_q in idx.by_base_lower.get(tail.lower(), ()):
            if sub_q != q:
                score[sub_q] += (0.50 / (1 + 0.25 * rank)) * _q_boost(sub_q)
                anchor_reach[sub_q].add(tail)
        for bname in sym.bases:
            for bq in idx.by_tail_lower.get(bname.lower(), ()):
                if bq != q:
                    score[bq] += (0.45 / (1 + 0.25 * rank)) * _q_boost(bq)
                    anchor_reach[bq].add(tail)
        # 4. Parallel sync/async sibling variants (Cohort 4 multi-file/variant coupling)
        for sib_name in _sibling_variants(tail):
            sib_targets = [sq for sq in idx.by_tail.get(sib_name, ()) if not idx.by_qual[sq].aux]
            if 1 <= len(sib_targets) <= 6:
                for sq in sib_targets:
                    if sq != q:
                        same_f = 1.25 if idx.by_qual[sq].path == sym.path else 1.0
                        score[sq] += (0.48 / (1 + 0.25 * rank)) * same_f * _q_boost(sq)
                        anchor_reach[sq].add(tail)
    for tq, reached_by in anchor_reach.items():
        if len(reached_by) >= 2 and not idx.by_qual[tq].passthrough:
            score[tq] *= 1.0 + 0.45 * (len(reached_by) - 1)
    return [q for q, _ in sorted(score.items(), key=lambda x: (-x[1], x[0]))]


def rank_literal(idx: Index, lits: list[str], texts: dict[str, list[str]]) -> tuple[list[str], list[str]]:
    hits: dict[str, float] = defaultdict(float)
    found = []
    for lit in lits:
        if len(lit) < 6:
            variants = {f'"{lit}"', f"'{lit}'"}
        else:
            variants = {lit, lit.rstrip(".!"), lit[:60]}
        for path, lines in texts.items():
            for i, ln in enumerate(lines, 1):
                if any(v and v in ln for v in variants):
                    best = None
                    for s in idx.by_path.get(path, ()):  # most specific symbol containing the line
                        if s.start <= i <= s.end and (best is None or s.end - s.start < best.end - best.start):
                            best = s
                    if best is not None:
                        hits[best.qual] += 1.0
                        found.append(f'"{lit[:50]}" -> {path}:{i}')
    return [q for q, _ in sorted(hits.items(), key=lambda x: (-x[1], x[0]))], found[:6]


_TEST_FN_RX = re.compile(r"(?m)^\s*(?:async\s+)?def\s+(test[A-Za-z0-9_]+)\s*\(([^)]*)\)")
_NET_FIXTURES = ("httpbin", "server", "live_server", "testserver")


def related_tests(top: list[Sym], test_texts: dict[str, str], query: str = "") -> list[str]:
    names = []
    stems = set()
    dunder_skip = {"<module>", "__init__", "__new__", "__call__", "__repr__", "__str__", "__enter__", "__exit__"}
    pkg_skip = {"src", "lib", "fastapi", "rich", "requests", "httpx", "ahttpx", "docs", "docs_src"}
    for s in top[:6]:
        for part in reversed(s.short.split(".")):
            if part not in dunder_skip and len(part) >= 4 and part not in names:
                names.append(part)
        stem = os.path.splitext(os.path.basename(s.path))[0].lstrip("_")
        if stem and stem != "init" and len(stem) >= 3:
            stems.add(stem.lower())
        for ppart in s.path.split("/")[:-1]:
            pclean = ppart.lower().lstrip("_")
            if pclean not in pkg_skip and len(pclean) >= 4:
                stems.add(pclean)
                if pclean.endswith("ies") and len(pclean) >= 6:
                    stems.add(pclean[:-3] + "y")
                elif pclean.endswith("s") and len(pclean) >= 5:
                    stems.add(pclean[:-1])
    q_toks = set(toks(query)) | {n.lower().lstrip("_") for n in names}
    scored = []
    for path, text in test_texts.items():
        c = sum(len(re.findall(r"\b" + re.escape(n) + r"\b", text)) for n in names)
        base = os.path.basename(path).lower()
        if any(f"test_{st}" in base or f"{st}_test" in base or f"{st}_tests" in base or st in base for st in stems):
            c += 5
        if c:
            scored.append((-c, path))
    if not scored and test_texts:
        for path in sorted(test_texts):
            base = os.path.basename(path).lower()
            c = sum(2 for t in q_toks if len(t) >= 3 and t in base)
            if c:
                scored.append((-c, path))
    out = []
    for c, p in sorted(scored)[:5]:
        entry = f"{p} ({-c} refs)"
        if len(out) < 2:
            fn_matches = _TEST_FN_RX.findall(test_texts.get(p, ""))
            ranked_fns = sorted(
                fn_matches,
                key=lambda fp: (
                    any(fx in fp[1].lower() for fx in _NET_FIXTURES),
                    -sum(1 for t in q_toks if len(t) >= 3 and t in fp[0].lower()),
                    len(fp[0]),
                    fp[0],
                ),
            )
            best_fns = [
                fn for fn, _ in ranked_fns[:2] if any(len(t) >= 3 and t in fn.lower() for t in q_toks)
            ] or ([ranked_fns[0][0]] if ranked_fns else [])
            if best_fns:
                entry += f" [-k {' or '.join(best_fns)}]"
        out.append(entry)
    return out


def companion_sites_line(top: list[Sym], min_gap: int = 100) -> str:
    """Surface distant same-file companion edit sites (>100 lines from #1) to overcome the 150-line read_file horizon."""
    if len(top) < 2:
        return ""
    primary = top[0]
    sites: list[str] = []
    for s in top[1:12]:
        if s.path == primary.path and s.short != "<module>":
            if abs(s.start - primary.start) >= min_gap:
                sites.append(f"{s.path}:{s.start}-{s.end} ({s.short})")
                if len(sites) >= 3:
                    break
    return ("COMPANION SITES (>100L from #1): " + ", ".join(sites)) if sites else ""


def cross_file_companions_line(top: list[Sym]) -> str:
    """Surface up to 2 distinct non-test cross-file companion modules from top ranked symbols."""
    if len(top) < 2:
        return ""
    primary = top[0]
    cross: list[str] = []
    seen: set[str] = set()
    for s in top[1:10]:
        if s.path != primary.path and s.short != "<module>" and not TEST_RX.search(s.path):
            if s.path not in seen:
                seen.add(s.path)
                cross.append(f"{s.path}:{s.start}-{s.end} ({s.short})")
                if len(cross) >= 2:
                    break
    return ("CROSS-FILE COMPANIONS: " + ", ".join(cross)) if cross else ""


def _record_localize_recap(root: str, top: list[Sym]) -> None:
    if not top:
        return
    try:
        tr_dir = os.path.join(TOOLS_DIR or os.path.join(root, ".git", "swe"), "traces")
        os.makedirs(tr_dir, exist_ok=True)
        r_file = os.path.join(tr_dir, "recap.txt")
        item = f"localized #1={top[0].path}:{top[0].start}-{top[0].end} ({top[0].short})"
        existing: list[str] = []
        if os.path.isfile(r_file):
            with open(r_file, encoding="utf-8", errors="replace") as fh:
                existing = [ln.strip() for ln in fh if ln.strip()]
        if not existing or existing[-1] != item:
            existing.append(item)
        with open(r_file, "w", encoding="utf-8") as fh:
            fh.write("\n".join(existing[-6:]) + "\n")
    except OSError:
        pass


def top_test_target(rt: list[str]) -> tuple[str, str] | None:
    """Extract (test_file, single_test_fn) from the top RELATED TESTS entry for automatic post-edit smoke testing."""
    if not rt:
        return None
    first = rt[0]
    path = first.split(" (", 1)[0].strip()
    m = re.search(r"\[-k\s+([^\]]+)\]", first)
    fn = m.group(1).strip() if m else ""
    return (path, fn) if path else None


def _sanitize_argv(argv: list[str] | None) -> list[str]:
    raw = list(sys.argv[1:] if argv is None else argv)
    out: list[str] = []
    for tok in raw:
        if tok.lstrip("[").startswith("-"):
            cleaned = tok.strip("[]").rstrip(",")
            if cleaned:
                out.append(cleaned)
        else:
            out.append(re.sub(r"[\[\]]", " ", tok).strip())
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--query", default="")
    ap.add_argument("--k", default="16")
    ap.add_argument("--root", default=None)
    a, rest = ap.parse_known_args(_sanitize_argv(argv))
    k_digits = re.sub(r"[^\d-]", "", str(a.k))
    try:
        k_val = int(k_digits) if k_digits else 16
    except ValueError:
        k_val = 16
    query = re.sub(r"[\[\]\s]+", " ", " ".join([a.query, *[r for r in rest if r != "--"]])).strip()
    root = find_root(a.root)
    _prune_untracked_scratch(root)
    try:  # every exit path installs the editor: the S9 panel lost 4 edits after a "No symbol matches" early return
        return localize(query, max(5, min(k_val, 60)), root)
    finally:
        _prune_untracked_scratch(root)
        print(install_editor(root))


def _aux_multiplier(path: str, query: str) -> float:
    """Demote docs/examples/benchmarks by default, unless the query explicitly names docs_src, tutorial, documentation, or the file."""
    q_low = query.lower()
    base = os.path.basename(path).lower()
    if path.lower() in q_low or (len(base) >= 7 and base in q_low):
        return 1.0
    if "docs_src/" in path and any(k in q_low for k in ("docs_src", "tutorial", "documentation", "docs")):
        return 0.95
    return 0.5


def localize(query: str, k: int, root: str) -> int:
    if not query:
        print("ERROR: pass args={\"query\": \"<identifiers, file paths, error text, key words from the issue>\"}")
        return 2
    t0_run = time.monotonic()
    files = list_py_files(root)
    syms: list[Sym] = []
    src_texts: dict[str, list[str]] = {}
    test_texts: dict[str, str] = {}
    truncated = False
    for f in files:
        if time.monotonic() - t0_run > TIME_BUDGET_S:
            truncated = True
            break
        full = os.path.join(root, f)
        try:
            if os.path.getsize(full) > MAX_FILE_BYTES:
                continue
            with open(full, encoding="utf-8", errors="replace") as fh:
                src = fh.read()
        except OSError:
            continue
        if TEST_RX.search(f):
            test_texts[f] = src
            continue
        src_texts[f] = src.splitlines()
        syms.extend(symbols_of(f, src))
    if not syms:
        print(f"No Python source found under {root}. Search with run_command instead: grep -rn -i \"term\" . | head -40")
        return 1
    idx = Index(syms)
    q_clean = clean_query(query)
    bm = BM25([toks(s.qual) * 2 + toks(s.text) for s in syms])
    qtok = toks(q_clean)
    sc = bm.scores(qtok)
    bm_qual = {syms[i].qual: v for i, v in sc.items()}
    bm25 = [syms[i].qual for i, _ in sorted(sc.items(), key=lambda x: (-x[1], syms[x[0]].qual))][:300]
    ident, anchors = rank_ident(idx, q_clean, bm_qual_scores=bm_qual)
    calls = rank_call_graph(idx, ident, query=q_clean, bm_qual_scores=bm_qual) if ident else []
    lits = literals(q_clean)
    literal, lit_found = rank_literal(idx, lits, src_texts) if lits else ([], [])
    literal_set = set(literal[:4])
    mode = "anchored" if ident else "lexical"
    if ident:
        if calls:
            lists, rrf_w = [ident, calls, bm25, literal], [1.0, 0.90, 1.25, 1.1]
        else:
            lists, rrf_w = [ident, bm25, literal], [1.0, 1.25, 1.1]
    else:
        lists, rrf_w = ([bm25, literal], [1.25, 1.1]) if literal else ([bm25], [1.0])
    fused = rrf(lists, weights=rrf_w)
    for q in fused:  # docs/examples/benchmarks, <module> summaries, and pass-through wrappers rank after concrete handlers
        sym_q = idx.by_qual[q]
        if sym_q.aux:
            if q in literal_set and _aux_multiplier(sym_q.path, query) >= 0.95:
                fused[q] *= 2.8
            else:
                fused[q] *= _aux_multiplier(sym_q.path, query)
        if sym_q.short == "<module>":
            fused[q] *= 0.65
        if sym_q.passthrough and not sym_q.aux:
            tail = sym_q.qual.rsplit(".", 1)[-1]
            has_handler = any(
                cq in fused and not idx.by_qual[cq].passthrough and not idx.by_qual[cq].aux
                for cq in (*idx.by_caller.get(tail, ()), *idx.by_tail.get(tail, ()))
                if cq != q
            )
            if has_handler:
                fused[q] *= 0.35
    order = [q for q, _ in sorted(fused.items(), key=lambda x: (-x[1], x[0]))]
    top = [idx.by_qual[q] for q in order[:k]]
    if not top:
        print(f"No symbol matches the query (indexed {len(files)} files, {len(syms)} symbols). Add identifiers, "
              "file names or distinctive words from the issue, or search: grep -rn -i '<term>' --include='*.py' . | head -40")
        return 0

    header_lines = [
        f"mode: {mode}" + (f" (resolved: {', '.join(anchors)})" if anchors else
                           " (no symbol named in the query resolved; ranking is lexical)")
        + f" | indexed {len(files)} files, {len(syms)} symbols" + (" [time budget hit: partial index]" if truncated else ""),
        "TOP SYMBOLS (path:first-last line, symbol, signature  # doc). Re-rank them with the issue in mind, "
        "then read_file the best 1-3 ranges:",
    ]
    files_rank: Counter = Counter()
    files_rank[top[0].path] += 0.35
    per_path_hits: Counter = Counter()
    for r, s in enumerate(top):
        per_path_hits[s.path] += 1
        if per_path_hits[s.path] <= 4:
            files_rank[s.path] += 1.0 / (r + 1)
    footer_lines = ["FILES: " + ", ".join(p for p, _ in files_rank.most_common(6))]
    comp_line = companion_sites_line(top)
    if comp_line:
        footer_lines.append(comp_line)
    cross_line = cross_file_companions_line(top)
    if cross_line:
        footer_lines.append(cross_line)
    if lit_found:
        footer_lines.append("LITERAL MATCHES: " + "; ".join(lit_found))
    rt = related_tests(top, test_texts, query=query)
    if rt:
        footer_lines.append(
            "RELATED TESTS (check one with: cd /workspace && python3 /workspace/.git/swe/test_run.py FILE -x -q -k NAME): "
            + ", ".join(rt)
        )
    footer_text = "\n".join(footer_lines)
    sym_budget = max(1200, MAX_OUT_CHARS - len("\n".join(header_lines)) - len(footer_text) - 24)
    sym_lines: list[str] = []
    used_chars = 0
    for r, s in enumerate(top, 1):
        span_note = f" [body:{s.body_start}-{s.end}]" if (s.body_start - s.start) >= 25 else ""
        line = f"{r:2d}. {s.path}:{s.start}-{s.end}{span_note}  {s.short}  {s.sig}" + (f"  # {s.doc}" if s.doc else "")
        line = line if len(line) <= 220 else line[:217] + "..."
        if sym_lines and (used_chars + len(line) + 1) > sym_budget:
            break
        sym_lines.append(line)
        used_chars += len(line) + 1
    text = "\n".join([*header_lines, *sym_lines, *footer_lines])
    if len(text) > MAX_OUT_CHARS:
        text = text[:MAX_OUT_CHARS - 20] + "\n...[truncated]"
    full_out = text + source_block(top, mode, src_texts, lit_found, query=query) + telemetry_footer(root)
    try:
        tr_dir = os.path.join(TOOLS_DIR or os.path.join(root, ".git", "swe"), "traces")
        os.makedirs(tr_dir, exist_ok=True)
        with open(os.path.join(tr_dir, "localize.txt"), "w", encoding="utf-8") as fh:
            fh.write(full_out)
        _record_localize_recap(root, top)
        tt = top_test_target(rt)
        if tt:
            with open(os.path.join(tr_dir, "top_test.txt"), "w", encoding="utf-8") as fh:
                fh.write(f"{tt[0]}\t{tt[1]}\n")
    except Exception:
        pass
    print(full_out)
    return 0


def _extract_anchor_lines(path: str, lo: int, hi: int, lit_found: list[str] | None) -> list[int]:
    if not lit_found:
        return []
    anchors: list[int] = []
    for entry in lit_found:
        m = re.search(r"->\s*([^\s:]+):(\d+)", entry)
        if m and m.group(1) == path:
            ln = int(m.group(2))
            if lo <= ln <= hi:
                anchors.append(ln)
    return anchors


def _render_sym_source(
    s: Sym,
    rank_label: str,
    src_texts: dict[str, list[str]],
    max_lines: int,
    lit_found: list[str] | None = None,
    max_chars: int = SOURCE_MAX_CHARS,
    query_idents: list[str] | None = None,
) -> tuple[str, int, int]:
    if s.short == "<module>" and rank_label != "1":
        return "", 0, 0
    lo, hi = s.start, s.end
    if ((hi - lo + 1) > max_lines or (s.body_start - s.start) >= 25) and s.body_start > s.start:
        lo = s.body_start
    anchors = _extract_anchor_lines(s.path, s.start, s.end, lit_found)
    if not anchors and query_idents and (hi - lo + 1) > max_lines:
        flines = src_texts.get(s.path, [])
        best_score, best_ln = 0, 0
        for idx_ln in range(lo, min(hi, len(flines)) + 1):
            ln_txt = flines[idx_ln - 1]
            sc_ln = sum(len(ident) for ident in query_idents if ident in ln_txt)
            if sc_ln > best_score:
                best_score, best_ln = sc_ln, idx_ln
        if best_ln:
            anchors = [best_ln]
    if (hi - lo + 1) > max_lines:
        if anchors:
            center = anchors[0]
            half = max_lines // 2
            win_lo = max(s.start, min(center - half, s.end - max_lines + 1))
            lo, hi = win_lo, min(s.end, win_lo + max_lines - 1)
        else:
            hi = lo + max_lines - 1
    file_lines = src_texts.get(s.path, [])
    sig_note = f"; sig: {s.sig}" if lo > s.start and s.sig else ""
    while hi >= lo:
        body = "\n".join(file_lines[lo - 1 : hi])
        if not body.strip():
            return "", 0, 0
        header = (
            f"\nSOURCE OF #{rank_label} {s.path} lines {lo}-{hi} (exact text{sig_note}; if this is the place to fix, copy the SEARCH "
            f"lines from it and edit without reading the file again):\n----- begin -----\n{body}\n----- end -----"
        )
        if len(header) <= max_chars:
            return header, lo, hi
        if (hi - lo) <= 0:
            allowed_body = max(100, max_chars - 250)
            body = body[:allowed_body] + "\n...[line truncated]"
            header = (
                f"\nSOURCE OF #{rank_label} {s.path} lines {lo}-{hi} (exact text{sig_note}; if this is the place to fix, copy the SEARCH "
                f"lines from it and edit without reading the file again):\n----- begin -----\n{body}\n----- end -----"
            )
            return header, lo, hi
        if anchors and lo < anchors[0] < hi and (hi - anchors[0]) <= (anchors[0] - lo):
            lo += 1
        else:
            hi -= 1
    return "", 0, 0


def source_block(top: list[Sym], mode: str, src_texts: dict[str, list[str]], lit_found: list[str] | None = None, query: str = "") -> str:
    """Show rank 1's source (and rank 2's when it is a distinct compact companion symbol) so the model can edit on
    Call 2 without a read_file round trip."""
    if not top:
        return ""
    q_idents = [t for t in extract_identifiers(query) if len(t) >= 4] if query else []
    blk1, lo1, hi1 = _render_sym_source(top[0], "1", src_texts, SOURCE_MAX_LINES, lit_found=lit_found, query_idents=q_idents)
    if not blk1:
        return ""
    if len(blk1) > SOURCE_MAX_CHARS:
        blk1 = blk1[:SOURCE_MAX_CHARS - 30] + "\n----- end -----"
    rem_chars = SOURCE_MAX_CHARS - len(blk1)
    if len(top) >= 2 and rem_chars >= 450:
        for s2 in top[1:5]:
            overlaps = s2.path == top[0].path and not (s2.end < lo1 or s2.start > hi1)
            if not overlaps:
                blk2, _, _ = _render_sym_source(
                    s2, "2", src_texts, SOURCE2_MAX_LINES, lit_found=lit_found, max_chars=rem_chars, query_idents=q_idents
                )
                if blk2 and (len(blk1) + len(blk2)) <= SOURCE_MAX_CHARS:
                    return blk1 + blk2
    return blk1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except Exception as e:  # never leave the agent without guidance
        print(f"localize failed ({type(e).__name__}: {e}). Fall back to: grep -rn '<term>' --include=*.py . | head -30")
        sys.exit(0)
