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
MAX_OUT_CHARS = 4200          # ranked list, files, literals, tests (compaction-safe cap)
SOURCE_MAX_LINES, SOURCE_MAX_CHARS = 65, 3400  # rank-1 (and compact rank-2) source shown inline
SOURCE2_MAX_LINES = 55
SKIP_DIRS = frozenset({".git", ".hg", ".svn", "node_modules", ".venv", "venv", "env", ".env", "build", "dist",
                       "site-packages", "__pycache__", ".tox", ".nox", ".eggs", ".mypy_cache", ".pytest_cache",
                       ".ruff_cache", "htmlcov", ".idea", ".vscode"})
TEST_RX = re.compile(r"(^|/)(tests?|testing)/|(^|/)test_[^/]*\.py$|_test\.py$|(^|/)conftest\.py$")
AUX_RX = re.compile(r"(^|/)(docs?|docs_src|examples?|benchmarks?|scripts|tools|tutorials?)/")
# ---- editor install (kept identical in localize.py and finalize.py; a test checks parity) ----
TOOLS_DIR = os.environ.get("SWE_TOOLS_DIR")  # tests only; the default is the workspace's .git directory
EDITOR_CMD = "/workspace/.git/swe/edit.py"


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
        old = None
        if os.path.isfile(dst):
            with open(dst, "rb") as fh:
                old = fh.read()
        if old != data:
            tmp = f"{dst}.{os.getpid()}.tmp"
            with open(tmp, "wb") as fh:
                fh.write(data)
            os.replace(tmp, dst)
        fin_src = os.path.join(here, "finalize.py")
        if os.path.isfile(fin_src):
            with open(fin_src, "rb") as fh:
                fin_data = fh.read()
            fin_dst = os.path.join(d, "finalize.py")
            fin_tmp = f"{fin_dst}.{os.getpid()}.tmp"
            with open(fin_tmp, "wb") as fh:
                fh.write(fin_data)
            os.replace(fin_tmp, fin_dst)
    except OSError as e:
        return f"EDITOR NOT INSTALLED ({type(e).__name__}: {e}); run this script once more."
    in_workspace = not TOOLS_DIR and os.path.basename(os.path.normpath(root)) == "workspace"
    return f"EDITOR READY: python3 {EDITOR_CMD if in_workspace else dst.replace(os.sep, '/')}"


def telemetry_footer(root: str, advice: str = "") -> str:
    d = TOOLS_DIR or os.path.join(root, ".git", "swe")
    t0_file = os.path.join(d, "t0")
    calls_file = os.path.join(d, "calls")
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
    if elapsed >= 210.0:
        advice = "EMERGENCY FLUSH (T-90s): run finalize.py and call submit_patch immediately"
    msg = f"\n[BUDGET: elapsed={elapsed:.0f}s | script_calls={calls}"
    if advice:
        msg += f" | {advice}"
    msg += "]"
    return msg


# ---- shared with locstudy.signals (includes typing boilerplate stop-words so __exit__ signatures don't pollute BM25) ----
STOP = frozenset("""a an the and or of to in on for with is are be was were it this that as by at from not no can
could should would will may might do does did has have had i we you they he she my our your if then else when
but so use using used get set add new return true false none self cls def class import from print len list dict
str int float bool type object value values key keys item items error errors issue bug fix feature support
example code test tests python version file files function method optional union callable sequence iterable
tuple mapping any literal annotated baseexception exception tracebacktype""".split())
_SPLIT = re.compile(r"[A-Za-z][a-z0-9]*|[0-9]+")


def toks(s: str) -> list[str]:
    return [t.lower() for t in _SPLIT.findall(s.replace("_", " ")) if t.lower() not in STOP and len(t) > 1]


_IDENT = [re.compile(p) for p in (r"`([^`\n]{2,80})`", r"\b([A-Za-z_]\w*(?:\.[A-Za-z_]\w*)+)\b",
                                  r"\b([A-Z]+[a-z0-9]+(?:[A-Z]+[a-z0-9]+)+|[A-Z]{2,}[a-z0-9]+)\b",
                                  r"\b(_?[a-z][a-z0-9]*_[a-z0-9_]+)\b",
                                  r"\b(__[a-z][a-z0-9_]*__)\b", r"\b([A-Za-z_]\w{2,})\(")]
_TRACE = re.compile(r'File "([^"]+?\.py)", line \d+, in (\w+)')


def extract_identifiers(text: str) -> list[str]:
    seen: Counter = Counter()
    for rx in _IDENT:
        for m in rx.finditer(text):
            tok = m.group(1).strip().strip("()").split("(")[0]
            for t in re.split(r"[\s,]+", tok):
                t = t.strip(".:;'\"")
                if len(t) >= 3 and t.lower() not in STOP and not t.isdigit():
                    seen[t] += 1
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
            for i, f in self.post.get(t, ()):
                out[i] += self.idf[t] * f * (self.k1 + 1) / (f + self.norm[i])
        return out


def rrf(lists: list[list[str]], k: int = 60, depth: int = 200) -> dict[str, float]:
    s: dict[str, float] = defaultdict(float)
    for lst in lists:
        for r, n in enumerate(lst[:depth]):
            s[n] += 1.0 / (k + r + 1)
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
    __slots__ = ("qual", "short", "path", "start", "end", "sig", "doc", "text", "aux", "calls", "body_start", "bases")

    def __init__(self, qual, short, path, start, end, sig, doc, text, aux, calls=(), body_start=None, bases=()):
        self.qual, self.short, self.path, self.start, self.end = qual, short, path, start, end
        self.sig, self.doc, self.text, self.aux, self.calls = sig, doc, text, aux, tuple(calls)
        self.body_start = body_start if body_start is not None else start
        self.bases = tuple(bases)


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


def _extract_calls(node: ast.AST) -> list[str]:
    calls: list[str] = []
    for sub in ast.walk(node):
        if isinstance(sub, ast.Call):
            fn = sub.func
            name = fn.id if isinstance(fn, ast.Name) else fn.attr if isinstance(fn, ast.Attribute) else ""
            if len(name) >= 3 and name.lower() not in STOP and name not in calls:
                calls.append(name)
    return calls[:24]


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
                text = "\n".join(lines[start - 1:max(start, head_end)]) + "\n" + " ".join(n.name for n in members)
                calls = [n.name for n in members]
                bstart = start
                bases = _extract_bases(node)
            else:
                text = "\n".join(lines[start - 1:end])
                calls = _extract_calls(node)
                bstart = _body_start_lineno(node, start)
                bases = []
            out.append(Sym(mod + "." + ".".join(names), ".".join(names), path, start, end,
                           _signature(lines, node), doc1, text, aux, calls, body_start=bstart, bases=bases))
            if isinstance(node, ast.ClassDef):
                visit(node.body, names)

    visit(tree.body, [])
    rest = [ln for i, ln in enumerate(lines, 1) if i not in covered and ln.strip()]
    if rest:
        out.append(Sym(mod + ".<module>", "<module>", path, 1, len(lines), "module-level code (imports, constants)",
                       "", "\n".join(rest), aux))
    return out


# ---- query analysis ----
_QUOTED = re.compile(r"\"([^\"\n]{6,160})\"|'([^'\n]{6,160})'|`([^`\n]{6,160})`")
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
    seen, res = set(), []
    for s in out:
        if len(s) >= 6 and s not in seen:
            seen.add(s)
            res.append(s)
    return res[:8]


class Index:
    def __init__(self, syms: list[Sym]):
        self.syms = syms
        self.by_qual = {s.qual: s for s in syms}
        self.by_tail: dict[str, list[str]] = defaultdict(list)
        self.by_tail_lower: dict[str, list[str]] = defaultdict(list)
        self.by_path: dict[str, list[Sym]] = defaultdict(list)
        self.by_stem_lower: dict[str, list[str]] = defaultdict(list)
        self.by_caller: dict[str, list[str]] = defaultdict(list)
        self.by_base_lower: dict[str, list[str]] = defaultdict(list)
        for s in syms:
            self.by_path[s.path].append(s)
            if s.short == "<module>":
                continue
            tail = s.qual.rsplit(".", 1)[-1]
            self.by_tail[tail].append(s.qual)
            self.by_tail_lower[tail.lower()].append(s.qual)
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
        out = [(2, q) for q in self.by_tail_lower.get(tail.lower(), ())]
        if out or len(tail) < 5:
            return out
        low = tail.lower()
        return [(3, q) for q in self.by_qual if low in q.rsplit(".", 1)[-1].lower()][:50]


def rank_ident(idx: Index, query: str) -> tuple[list[str], list[str]]:
    weights = (1.0, 0.8, 0.5, 0.2)
    score: dict[str, float] = defaultdict(float)
    anchors = []
    toks_ = [fn for _, fn in _TRACE.findall(query)] + extract_identifiers(query)
    for pos, tok in enumerate(toks_[:40]):
        hits = idx.resolve(tok)
        if not hits:
            continue
        anchors.append(tok)
        w = 1.0 / (1 + math.log1p(len(hits))) / (1 + 0.05 * pos)
        for tier, q in hits:
            score[q] += w * weights[tier]
    # file paths named in the query anchor every symbol of that file
    for p in sorted({m.group(1).lstrip("./") for m in _PATHLIKE.finditer(query)}):
        for path, syms in idx.by_path.items():
            if path == p or path.endswith("/" + p):
                for s in syms:
                    score[s.qual] += 0.35 if s.short != "<module>" else 0.1
                if p not in anchors:
                    anchors.append(p)
    # module/file stems named in the query (e.g. "traceback" -> rich/traceback.py, "file_proxy" -> rich/file_proxy.py)
    seen_words = {w.lower().lstrip("_") for w in _WORD_TOK.findall(query) if w.lower() not in STOP}
    for w in sorted(seen_words):
        paths = [p for p in idx.by_stem_lower.get(w, ()) if not AUX_RX.search(p)]
        if 1 <= len(paths) <= 3:
            for path in paths:
                for s in idx.by_path[path]:
                    if s.short != "<module>":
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
    ranked = [q for q, _ in sorted(score.items(), key=lambda x: (-x[1], x[0]))]
    return ranked, anchors[:8]


def rank_call_graph(idx: Index, ident_ranked: list[str], query: str = "") -> list[str]:
    """Propagate score along 1-hop forward callees, 1-hop reverse callers, and subclass/base-class inheritance."""
    score: dict[str, float] = defaultdict(float)
    for rank, q in enumerate(ident_ranked[:8]):
        sym = idx.by_qual.get(q)
        if not sym:
            continue
        base_w = 0.65 / (1 + 0.25 * rank)
        # 1. Forward 1-hop callees invoked by `sym`
        for cname in sym.calls:
            targets = idx.by_tail.get(cname, ())
            if 1 <= len(targets) <= 12:
                w = base_w / (1 + math.log1p(len(targets)))
                for tq in targets:
                    if tq != q:
                        tsym = idx.by_qual[tq]
                        same_file = 1.35 if tsym.path == sym.path else 1.0
                        score[tq] += w * same_file
        # 2. Reverse 1-hop callers that invoke `sym`
        tail = sym.qual.rsplit(".", 1)[-1]
        callers = idx.by_caller.get(tail, ())
        if 1 <= len(callers) <= 12:
            cw = (0.55 / (1 + 0.25 * rank)) / (1 + math.log1p(len(callers)))
            for cq in callers:
                if cq != q:
                    csym = idx.by_qual[cq]
                    same_file = 1.35 if csym.path == sym.path else 1.0
                    score[cq] += cw * same_file
        # 3. Subclasses inheriting from `sym` (or base classes of `sym`)
        for sub_q in idx.by_base_lower.get(tail.lower(), ()):
            if sub_q != q:
                score[sub_q] += 0.50 / (1 + 0.25 * rank)
        for bname in sym.bases:
            for bq in idx.by_tail_lower.get(bname.lower(), ()):
                if bq != q:
                    score[bq] += 0.45 / (1 + 0.25 * rank)
    return [q for q, _ in sorted(score.items(), key=lambda x: (-x[1], x[0]))]


def rank_literal(idx: Index, lits: list[str], texts: dict[str, list[str]]) -> tuple[list[str], list[str]]:
    hits: dict[str, float] = defaultdict(float)
    found = []
    for lit in lits:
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


_TEST_FN_RX = re.compile(r"(?m)^\s*(?:async\s+)?def\s+(test_[A-Za-z0-9_]+)\s*\(")


def related_tests(top: list[Sym], test_texts: dict[str, str], query: str = "") -> list[str]:
    names = []
    stems = set()
    dunder_skip = {"<module>", "__init__", "__new__", "__call__", "__repr__", "__str__", "__enter__", "__exit__"}
    for s in top[:6]:
        for part in reversed(s.short.split(".")):
            if part not in dunder_skip and len(part) >= 4 and part not in names:
                names.append(part)
        stem = os.path.splitext(os.path.basename(s.path))[0].lstrip("_")
        if stem and stem != "init" and len(stem) >= 3:
            stems.add(stem.lower())
    q_toks = set(toks(query)) | {n.lower().lstrip("_") for n in names}
    scored = []
    for path, text in test_texts.items():
        c = sum(len(re.findall(r"\b" + re.escape(n) + r"\b", text)) for n in names)
        base = os.path.basename(path).lower()
        if any(f"test_{st}" in base or f"{st}_test" in base for st in stems):
            c += 5
        if c:
            scored.append((-c, path))
    out = []
    for c, p in sorted(scored)[:5]:
        entry = f"{p} ({-c} refs)"
        if len(out) < 2:
            fns = _TEST_FN_RX.findall(test_texts.get(p, ""))
            ranked_fns = sorted(
                fns,
                key=lambda fn: (-sum(1 for t in q_toks if len(t) >= 3 and t in fn.lower()), len(fn), fn),
            )
            best_fns = [fn for fn in ranked_fns[:2] if any(len(t) >= 3 and t in fn.lower() for t in q_toks)] or ranked_fns[:1]
            if best_fns:
                entry += f" [-k {' or '.join(best_fns)}]"
        out.append(entry)
    return out


def top_test_target(rt: list[str]) -> tuple[str, str] | None:
    """Extract (test_file, single_test_fn) from the top RELATED TESTS entry for automatic post-edit smoke testing."""
    if not rt:
        return None
    first = rt[0]
    path = first.split(" (", 1)[0].strip()
    m = re.search(r"\[-k\s+([A-Za-z0-9_]+)", first)
    fn = m.group(1) if m else ""
    return (path, fn) if path else None


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--query", default="")
    ap.add_argument("--k", type=int, default=24)
    ap.add_argument("--root", default=None)
    a, rest = ap.parse_known_args(argv)
    query = " ".join([a.query, *[r for r in rest if r != "--"]]).strip()
    root = find_root(a.root)
    try:  # every exit path installs the editor: the S9 panel lost 4 edits after a "No symbol matches" early return
        return localize(query, max(5, min(a.k, 60)), root)
    finally:
        print(install_editor(root))


def localize(query: str, k: int, root: str) -> int:
    if not query:
        print("ERROR: pass args={\"query\": \"<identifiers, file paths, error text, key words from the issue>\"}")
        return 2
    files = list_py_files(root)
    syms: list[Sym] = []
    src_texts: dict[str, list[str]] = {}
    test_texts: dict[str, str] = {}
    truncated = False
    for f in files:
        if time.monotonic() - T0 > TIME_BUDGET_S:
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
    bm = BM25([toks(s.qual) * 2 + toks(s.text) for s in syms])
    qtok = toks(query)
    sc = bm.scores(qtok)
    bm25 = [syms[i].qual for i, _ in sorted(sc.items(), key=lambda x: (-x[1], syms[x[0]].qual))][:300]
    ident, anchors = rank_ident(idx, query)
    calls = rank_call_graph(idx, ident, query=query) if ident else []
    lits = literals(query)
    literal, lit_found = rank_literal(idx, lits, src_texts) if lits else ([], [])
    mode = "anchored" if ident else "lexical"
    lists = ([ident, calls, bm25, literal] if calls else [ident, bm25, literal]) if ident else ([bm25, literal] if literal else [bm25])
    fused = rrf(lists)
    for q in fused:  # docs/examples/benchmarks and <module> summaries rank after concrete functions/classes
        sym_q = idx.by_qual[q]
        if sym_q.aux:
            fused[q] *= 0.5
        if sym_q.short == "<module>":
            fused[q] *= 0.65
    order = [q for q, _ in sorted(fused.items(), key=lambda x: (-x[1], x[0]))]
    top = [idx.by_qual[q] for q in order[:k]]
    if not top:
        print(f"No symbol matches the query (indexed {len(files)} files, {len(syms)} symbols). Add identifiers, "
              "file names or distinctive words from the issue, or search: grep -rn -i '<term>' --include='*.py' . | head -40")
        return 0

    out = [f"mode: {mode}" + (f" (resolved: {', '.join(anchors)})" if anchors else
                             " (no symbol named in the query resolved; ranking is lexical)")
           + f" | indexed {len(files)} files, {len(syms)} symbols" + (" [time budget hit: partial index]" if truncated else ""),
           "TOP SYMBOLS (path:first-last line, symbol, signature  # doc). Re-rank them with the issue in mind, "
           "then read_file the best 1-3 ranges:"]
    for r, s in enumerate(top, 1):
        span_note = f" [body:{s.body_start}-{s.end}]" if (s.body_start - s.start) >= 25 else ""
        line = f"{r:2d}. {s.path}:{s.start}-{s.end}{span_note}  {s.short}  {s.sig}" + (f"  # {s.doc}" if s.doc else "")
        out.append(line if len(line) <= 220 else line[:217] + "...")
    files_rank = Counter()
    for r, s in enumerate(top):
        files_rank[s.path] += 1.0 / (r + 1)
    out.append("FILES: " + ", ".join(p for p, _ in files_rank.most_common(6)))
    if lit_found:
        out.append("LITERAL MATCHES: " + "; ".join(lit_found))
    rt = related_tests(top, test_texts, query=query)
    if rt:
        out.append("RELATED TESTS (check one with: cd /workspace && timeout 60 python3 -m pytest -x -q FILE -k NAME 2>&1 | tail -25): "
                   + ", ".join(rt))
    text = "\n".join(out)
    if len(text) > MAX_OUT_CHARS:
        text = text[:MAX_OUT_CHARS - 20] + "\n...[truncated]"
    full_out = text + source_block(top, mode, src_texts, lit_found) + telemetry_footer(
        root, advice="MANDATORY EDIT CHECKPOINT: edit by call 8; if >210s elapsed, finalize and submit"
    )
    try:
        tr_dir = os.path.join(TOOLS_DIR or os.path.join(root, ".git", "swe"), "traces")
        os.makedirs(tr_dir, exist_ok=True)
        with open(os.path.join(tr_dir, "localize.txt"), "w", encoding="utf-8") as fh:
            fh.write(full_out)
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
) -> tuple[str, int, int]:
    if s.short == "<module>":
        return "", 0, 0
    lo, hi = s.start, s.end
    if (hi - lo + 1) > max_lines and s.body_start > s.start:
        lo = s.body_start
    anchors = _extract_anchor_lines(s.path, s.start, s.end, lit_found)
    if (hi - lo + 1) > max_lines:
        if anchors:
            center = anchors[0]
            half = max_lines // 2
            win_lo = max(s.start, min(center - half, s.end - max_lines + 1))
            lo, hi = win_lo, min(s.end, win_lo + max_lines - 1)
        else:
            hi = lo + max_lines - 1
    file_lines = src_texts.get(s.path, [])
    while hi >= lo:
        body = "\n".join(file_lines[lo - 1 : hi])
        if not body.strip():
            return "", 0, 0
        header = (
            f"\nSOURCE OF #{rank_label} {s.path} lines {lo}-{hi} (exact text; if this is the place to fix, copy the SEARCH "
            f"lines from it and edit without reading the file again):\n----- begin -----\n{body}\n----- end -----"
        )
        if len(header) <= max_chars or (hi - lo) <= 8:
            return header, lo, hi
        if anchors and lo < anchors[0] < hi and (hi - anchors[0]) <= (anchors[0] - lo):
            lo += 2
        else:
            hi -= 2
    return "", 0, 0


def source_block(top: list[Sym], mode: str, src_texts: dict[str, list[str]], lit_found: list[str] | None = None) -> str:
    """Show rank 1's source (and rank 2's when it is a distinct compact companion symbol) so the model can edit on
    Call 2 without a read_file round trip."""
    if not top:
        return ""
    blk1, lo1, hi1 = _render_sym_source(top[0], "1", src_texts, SOURCE_MAX_LINES, lit_found=lit_found)
    if not blk1 or len(blk1) > SOURCE_MAX_CHARS:
        return ""
    if len(top) >= 2:
        s2 = top[1]
        # Skip #2 if it is already inside #1's printed span
        overlaps = s2.path == top[0].path and lo1 <= s2.start and s2.end <= hi1
        if not overlaps:
            blk2, _, _ = _render_sym_source(s2, "2", src_texts, SOURCE2_MAX_LINES, lit_found=lit_found)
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
