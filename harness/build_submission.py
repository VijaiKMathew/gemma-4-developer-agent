"""Validate an agent bundle and emit a byte-reproducible submission.zip.

Checks are hard failures: exactly one root config, allowed extensions, no symlinks
or caches, includes resolve inside the bundle, one allowed model, sampling keys
within the schema, skill frontmatter, Python syntax, and a budget that fits 120
sequential tasks inside the 12-hour scorer limit. When the official compiler
environment exists, the bundle is also compiled exactly as the grader does.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODEL = "gemma-4-31b-it-qat-w4a16-ct"
ALLOWED_MODELS = {
    "gemma-4-31b-it-qat-w4a16-ct",
    "gemma-4-12b-it-qat-w4a16-ct",
    "gemma-4-e4b-it-qat-w4a16-ct",
    "gemma-4-e2b-it-qat-w4a16-ct",
}
ALLOWED_EXT = {".yaml", ".yml", ".md", ".txt", ".py", ".json", ".safetensors"}
ROOT_CONFIGS = ("agent.yaml", "agent.yml", "root_agent.yaml", "root_agent.yml")
MAX_BYTES = 3 * 1024**3
SAMPLING_KEYS = {
    "temperature",
    "top_p",
    "top_k",
    "max_output_tokens",
    "presence_penalty",
    "frequency_penalty",
    "stop_sequences",
    "response_mime_type",
    "seed",
    "thinking_config",
}
EVAL_KEYS = {"timeout_seconds", "max_tool_calls", "max_time_minutes", "max_turns"}
TEXT_EXT = {".yaml", ".yml", ".md", ".txt", ".py", ".json"}
ZIP_TIME = (2026, 1, 1, 0, 0, 0)
PROVEN = {"max_time_minutes": 8.0, "max_tool_calls": 28, "max_turns": 80, "timeout_seconds": 240}
HIDDEN_TASKS, SETUP_MIN, FIXED_SETUP_MIN, LIMIT_H = 120, 0.5, 15, 12.0
CANDIDATES = ROOT / "candidates"
TAG_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,31}$")
EVAL_RANGES = {"max_time_minutes": (0.0, 600.0), "timeout_seconds": (0, 3600), "max_tool_calls": (1, 10000), "max_turns": (1, 10000)}
OFFICIAL_CACHE = ROOT / "build" / "cache" / "official"
OFFICIAL_CACHE_VERSION = "v1"


class BundleError(ValueError):
    pass


def safe_tag(tag: str) -> str:
    """Reject tags that could escape candidates/ when joined as a path."""
    if tag != "dev" and not TAG_RE.match(tag):
        raise BundleError(f"invalid tag {tag!r}: must match {TAG_RE.pattern}")
    return tag


def _cfg_num(value, field: str, name, problems: list[str]):
    if isinstance(value, bool):
        problems.append(f"{name}: {field} must be a number, got boolean {value!r}")
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        problems.append(f"{name}: {field} must be a number, got {value!r}")
        return None


def _read_text(path: Path, rel: str) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError) as e:
        raise BundleError(f"{rel}: unreadable as UTF-8 text ({e})") from None


def _yaml():
    import yaml

    class Loader(yaml.SafeLoader):
        pass

    Loader.add_constructor("!include", lambda loader, node: {"__include__": loader.construct_scalar(node)})
    return yaml, Loader


def _resolve_includes(obj, base: Path, bundle: Path, depth: int = 0):
    yaml, Loader = _yaml()
    if depth > 10:
        raise BundleError("!include depth > 10")
    if isinstance(obj, dict) and set(obj) == {"__include__"}:
        include = obj["__include__"]
        if not isinstance(include, str) or not include.strip():
            raise BundleError(f"!include target must be a non-empty string, got {include!r}")
        target = (base / include).resolve()
        if target != bundle and bundle not in target.parents:
            raise BundleError(f"!include {include} escapes the bundle")
        if not target.is_file():
            raise BundleError(f"!include {include} does not exist")
        if target.suffix in (".yaml", ".yml"):
            loaded = yaml.load(_read_text(target, obj["__include__"]), Loader=Loader)
            return _resolve_includes(loaded, target.parent, bundle, depth + 1)
        return _read_text(target, obj["__include__"])
    if isinstance(obj, dict):
        return {k: _resolve_includes(v, base, bundle, depth) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_resolve_includes(v, base, bundle, depth) for v in obj]
    return obj


def _config_ref(kind: str, value, name) -> str:
    if not isinstance(value, str) or not value.strip():
        raise BundleError(f"agent {name}: {kind} must be a non-empty string, got {value!r}")
    return value


def _agents(cfg: dict, base: Path, bundle: Path):
    yaml, Loader = _yaml()
    if not isinstance(cfg, dict):
        raise BundleError(f"agent config must be a mapping, got {type(cfg).__name__}")
    yield cfg
    sub_agents = cfg.get("sub_agents") or []
    if not isinstance(sub_agents, list):
        raise BundleError(f"agent {cfg.get('name')}: sub_agents must be a list")
    refs: list[str] = []
    for sub in sub_agents:
        if not isinstance(sub, dict):
            raise BundleError(f"agent {cfg.get('name')}: each sub_agent must be a mapping")
        if sub.get("config_path") is not None:
            refs.append(_config_ref("sub_agent config_path", sub.get("config_path"), cfg.get("name")))
    tools = cfg.get("tools") or []
    if not isinstance(tools, list):
        raise BundleError(f"agent {cfg.get('name')}: tools must be a list")
    for tool in tools:
        if not isinstance(tool, dict) or "agent_tool" not in tool:
            continue
        agent_tool = tool["agent_tool"]
        if not isinstance(agent_tool, dict):
            raise BundleError(f"agent {cfg.get('name')}: agent_tool must be a mapping")
        if agent_tool.get("config_path") is not None:
            refs.append(_config_ref("agent_tool config_path", agent_tool.get("config_path"), cfg.get("name")))
    for ref in refs:
        p = (base / ref).resolve()
        if p != bundle and bundle not in p.parents:
            raise BundleError(f"config_path {ref} escapes the bundle")
        if not p.is_file():
            raise BundleError(f"config_path {ref} does not exist")
        sub = _resolve_includes(yaml.load(_read_text(p, ref), Loader=Loader), p.parent, bundle)
        yield from _agents(sub, p.parent, bundle)


def validate_bundle(bundle: Path, allow_unproven: bool = False) -> dict:
    yaml, Loader = _yaml()
    bundle = Path(bundle).resolve()
    files = sorted(p for p in bundle.rglob("*") if p.is_file() or p.is_symlink())
    problems: list[str] = []
    roots = [n for n in ROOT_CONFIGS if (bundle / n).exists()]
    if len(roots) != 1:
        problems.append(f"need exactly one root config, found {roots}")
    for p in files:
        rel = p.relative_to(bundle).as_posix()
        if p.is_symlink():
            problems.append(f"symlink not allowed: {rel}")
            continue
        if p.suffix.lower() not in ALLOWED_EXT:
            problems.append(f"disallowed extension: {rel}")
        if "__pycache__" in rel or rel.endswith(".pyc") or "/." in "/" + rel:
            problems.append(f"cache/hidden file: {rel}")
        if p.suffix == ".py":
            try:
                compile(p.read_bytes(), rel, "exec", dont_inherit=True)
            except SyntaxError as e:
                where = f"{rel}:{e.lineno}" if e.lineno else rel
                problems.append(f"{where}: {e.msg}")
            except (TypeError, ValueError) as e:
                problems.append(f"{rel}: not compilable Python source ({e})")
    total = sum(p.lstat().st_size for p in files)
    if total >= MAX_BYTES:
        problems.append(f"bundle {total} bytes >= 3 GiB")
    if problems:
        raise BundleError("; ".join(problems))
    try:
        root_cfg = _resolve_includes(
            yaml.load(_read_text(bundle / roots[0], roots[0]), Loader=Loader), bundle, bundle
        )
    except yaml.YAMLError as e:
        raise BundleError(f"root config {roots[0]} is not valid YAML: {e}") from None
    if not isinstance(root_cfg, dict):
        problems.append(f"root config {roots[0]} must be a mapping, got {type(root_cfg).__name__}")
        agents = []
    else:
        agents = list(_agents(root_cfg, bundle, bundle))
    models: set[str] = set()
    for a in agents:
        model = a.get("model")
        if not model:
            continue
        if not isinstance(model, str):
            problems.append(f"agent {a.get('name')}: model must be a string, got {model!r}")
            continue
        models.add(re.sub(r"^(openai|google|hosted_vllm|custom)/", "", model))
    if agents and (len(models) != 1 or not models <= ALLOWED_MODELS):
        problems.append(f"models must be exactly one allowed model, got {sorted(models)}")
    for a in agents:
        gc = a.get("generate_content_config")
        if gc is None:
            gc = {}
        if not isinstance(gc, dict):
            problems.append(f"agent {a.get('name')}: generate_content_config must be a mapping")
            gc = {}
        if set(gc) - SAMPLING_KEYS:
            problems.append(f"agent {a.get('name')}: disallowed sampling keys {sorted(set(gc) - SAMPLING_KEYS)}")
        tc = gc.get("thinking_config")
        if tc is not None and not isinstance(tc, dict):
            problems.append(f"agent {a.get('name')}: thinking_config must be a mapping")
            tc = {}
        tc = tc or {}
        if "thinking_level" in tc:
            problems.append(f"agent {a.get('name')}: thinking_level is not forwarded correctly on vLLM")
        mot = _cfg_num(gc.get("max_output_tokens", 16384), "max_output_tokens", a.get("name"), problems)
        tb = _cfg_num(tc.get("thinking_budget", 4096), "thinking_budget", a.get("name"), problems)
        if mot is not None and not 1 <= mot <= 32768:
            problems.append(f"agent {a.get('name')}: max_output_tokens out of [1, 32768]")
        if tb is not None and not 0 <= tb <= 32768:
            problems.append(f"agent {a.get('name')}: thinking_budget out of [0, 32768]")
        if not isinstance(a.get("instruction"), str) or not a["instruction"].strip():
            problems.append(f"agent {a.get('name')}: empty instruction")
        skills = a.get("skills") or []
        if not isinstance(skills, list):
            problems.append(f"agent {a.get('name')}: skills must be a list")
            skills = []
        for skill in skills:
            if not isinstance(skill, str):
                problems.append(f"agent {a.get('name')}: skill entry must be a string, got {skill!r}")
                continue
            d = (bundle / skill).resolve()
            md = d / "SKILL.md"
            if d != bundle and bundle not in d.parents:
                problems.append(f"skill {skill} escapes the bundle")
                continue
            if not md.is_file():
                problems.append(f"skill {skill}: SKILL.md missing")
                continue
            m = re.match(r"^---\n(.*?)\n---\n", _read_text(md, f"{skill}/SKILL.md"), re.DOTALL)
            try:
                fm = yaml.safe_load(m.group(1)) if m else None
            except yaml.YAMLError:
                fm = None
            if not isinstance(fm, dict) or fm.get("name") != d.name or not fm.get("description"):
                problems.append(f"skill {skill}: frontmatter needs name == '{d.name}' and a description")
    ev: dict = {}
    cap = 60.0
    if (bundle / "eval_config.yaml").exists():
        try:
            raw = yaml.safe_load(_read_text(bundle / "eval_config.yaml", "eval_config.yaml")) or {}
        except yaml.YAMLError as e:
            raise BundleError(f"eval_config.yaml is not valid YAML: {e}") from None
        if not isinstance(raw, dict):
            problems.append("eval_config.yaml must be a mapping")
            raw = {}
        ev = raw.get("evaluation", raw)
        if ev is None:
            ev = {}
        if not isinstance(ev, dict):
            problems.append("eval_config: evaluation must be a mapping")
            ev = {}
        if set(ev) - EVAL_KEYS:
            problems.append(f"eval_config: unknown keys {sorted(set(ev) - EVAL_KEYS)}")
        for k, (lo, hi) in EVAL_RANGES.items():
            if k not in ev:
                continue
            v = _cfg_num(ev[k], k, "eval_config", problems)
            if v is not None and not lo < v <= hi:
                problems.append(f"eval_config: {k}={v!r} out of range ({lo}, {hi}]")
        cap = _cfg_num(ev.get("max_time_minutes", 60), "max_time_minutes", "eval_config", problems) or 60.0
        worst_h = (HIDDEN_TASKS * (cap + SETUP_MIN) + FIXED_SETUP_MIN) / 60
        proven = True
        for k, lim in PROVEN.items():
            v = _cfg_num(ev.get(k, float("inf")), k, "eval_config", problems)
            if v is None or v > lim:
                proven = False
        if worst_h > LIMIT_H - 0.5 and not (proven or allow_unproven):
            problems.append(
                f"worst case {worst_h:.2f} h leaves < 30 min of the 12 h limit; "
                f"budget exceeds the proven envelope {PROVEN}"
            )
    else:
        problems.append("eval_config.yaml missing: the 60-minute default cannot fit 12 h")
    if problems:
        raise BundleError("; ".join(problems))
    return {
        "files": len(files),
        "bytes": total,
        "agents": [a.get("name") for a in agents],
        "models": sorted(models),
        "eval": ev,
        "worst_case_hours": round((HIDDEN_TASKS * (cap + SETUP_MIN) + FIXED_SETUP_MIN) / 60, 2),
    }


def _reject_symlinks(bundle: Path) -> None:
    for p in bundle.rglob("*"):
        if p.is_symlink():
            raise BundleError(f"symlink not allowed: {p.relative_to(bundle).as_posix()}")


def bundle_digest(bundle: Path) -> str:
    """SHA-256 over sorted relative paths and file contents of a staged bundle."""
    _reject_symlinks(bundle)
    h = hashlib.sha256()
    for p in sorted(bundle.rglob("*")):
        if not p.is_file():
            continue
        h.update(p.relative_to(bundle).as_posix().encode("utf-8"))
        h.update(b"\0")
        h.update(hashlib.sha256(p.read_bytes()).digest())
    return h.hexdigest()


def _official_env_fingerprint() -> str:
    from harness.official import VENV

    h = hashlib.sha256()
    h.update(OFFICIAL_CACHE_VERSION.encode("utf-8"))
    cfg = VENV / "pyvenv.cfg"
    if cfg.is_file():
        h.update(cfg.read_bytes())
    sp = VENV / "lib" / "python3.13" / "site-packages"
    if sp.is_dir():
        h.update(str(sp.stat().st_mtime_ns).encode("ascii"))
    for name in ("official.py", "official_check.py"):
        p = Path(__file__).resolve().parent / name
        if p.is_file():
            h.update(p.read_bytes())
    return h.hexdigest()[:16]


def official_cache_path(bundle: Path) -> Path:
    return OFFICIAL_CACHE / f"{OFFICIAL_CACHE_VERSION}-{bundle_digest(bundle)}-{_official_env_fingerprint()}.json"


def official_check(bundle: Path, use_cache: bool = True) -> dict:
    cache = official_cache_path(bundle)
    if use_cache and cache.is_file():
        try:
            cached = json.loads(cache.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            cached = None
        if isinstance(cached, dict) and cached:
            return cached

    from harness.official import run

    try:
        r = run([str(ROOT / "harness" / "official_check.py"), str(bundle)])
    except subprocess.TimeoutExpired:
        raise BundleError("official compile timed out") from None
    if r.returncode != 0:
        raise BundleError("official compile failed: " + (r.stdout + r.stderr).strip()[-2000:])
    start = r.stdout.find("{")
    end = r.stdout.rfind("}")
    if start < 0 or end < start:
        raise BundleError("official compile produced no JSON report: " + r.stdout[-1000:])
    report = json.loads(r.stdout[start : end + 1])
    if use_cache:
        cache.parent.mkdir(parents=True, exist_ok=True)
        tmp = cache.with_name(f"{cache.name}.{os.getpid()}.tmp")
        tmp.write_text(json.dumps(report, indent=1), encoding="utf-8")
        tmp.replace(cache)
    return report


def stage(src: Path, dst: Path) -> Path:
    src = Path(src).resolve()
    if dst.exists() or dst.is_symlink():
        if dst.is_symlink() or not dst.is_dir():
            raise BundleError(f"staging target {dst} is not a regular directory; refusing to remove")
        shutil.rmtree(dst)
    for p in sorted(src.rglob("*")):
        rel = p.relative_to(src)
        if p.is_symlink():
            # Following symlinks would silently inline bytes from outside the agent
            # tree (or break on dangling links); bundles must not contain them.
            raise BundleError(f"symlink in agent source: {rel.as_posix()}")
        if p.is_dir() or "__pycache__" in rel.parts or p.suffix == ".pyc" or any(x.startswith(".") for x in rel.parts):
            continue
        target = dst / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, target)
    return dst


def build_zip(bundle: Path) -> bytes:
    _reject_symlinks(bundle)
    buf = io.BytesIO()
    names = sorted(p.relative_to(bundle).as_posix() for p in bundle.rglob("*") if p.is_file())
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name in names:
            p = bundle / name
            info = zipfile.ZipInfo(name, date_time=ZIP_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3  # always record Unix so zips are byte-identical across OSes
            info.external_attr = 0o644 << 16
            data = p.read_bytes()
            if p.suffix.lower() in TEXT_EXT:
                data = data.replace(b"\r\n", b"\n")
            z.writestr(info, data)
    return buf.getvalue()


def freeze(tag: str, staged: Path, manifest: dict) -> None:
    tag = safe_tag(tag)
    if tag == "dev":
        return
    cand = CANDIDATES / tag
    if cand.is_symlink() or (cand.exists() and not cand.is_dir()):
        raise BundleError(f"tag {tag}: candidate path {cand} is not a regular directory")
    man = cand / "MANIFEST.json"
    if man.is_symlink():
        raise BundleError(f"tag {tag}: MANIFEST.json is a symlink; refusing to trust it")
    if man.exists():
        try:
            old = json.loads(man.read_text(encoding="utf-8"))["zip_sha256"]
        except (ValueError, KeyError) as e:
            raise BundleError(f"tag {tag}: corrupt MANIFEST.json ({e}); repair or remove manually") from None
        if old != manifest["zip_sha256"]:
            raise BundleError(f"tag {tag} is frozen with sha {old[:12]}; use a new tag")
        return
    frozen_bundle = cand / "bundle"
    if frozen_bundle.is_symlink():
        raise BundleError(f"tag {tag}: frozen bundle is a symlink; refusing to replace it")
    if frozen_bundle.exists():
        # A bundle dir without MANIFEST.json is a partial freeze from a crashed
        # run; it was never validated, so replace it instead of dying on FileExistsError.
        shutil.rmtree(frozen_bundle)
    cand.mkdir(parents=True, exist_ok=True)
    try:
        shutil.copytree(staged, frozen_bundle)
    except Exception:
        shutil.rmtree(frozen_bundle, ignore_errors=True)
        raise
    man.write_text(json.dumps(manifest, indent=1), encoding="utf-8")


def build(agent: Path, out: Path, tag: str, allow_unproven: bool = False, use_cache: bool = True) -> dict:
    staged = stage(agent, out / "submission")
    info = validate_bundle(staged, allow_unproven=allow_unproven)
    info["official"] = official_check(staged, use_cache=use_cache)
    data = build_zip(staged)
    sha = hashlib.sha256(data).hexdigest()
    out.mkdir(parents=True, exist_ok=True)
    (out / "submission.zip").write_bytes(data)
    info.update(tag=tag, zip_sha256=sha, zip_bytes=len(data))
    (out / "MANIFEST.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
    freeze(tag, staged, info)
    return info


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--agent", type=Path, default=ROOT / "submission")
    ap.add_argument("--out", type=Path, default=ROOT / "build")
    ap.add_argument("--tag", default="dev")
    ap.add_argument("--allow-unproven", action="store_true")
    ap.add_argument("--no-cache", action="store_true", help="bypass and refresh the official-compile cache")
    a = ap.parse_args(argv)
    try:
        info = build(a.agent, a.out, a.tag, a.allow_unproven, use_cache=not a.no_cache)
    except BundleError as e:
        print(f"BUNDLE INVALID: {e}", file=sys.stderr)
        return 1
    print(
        json.dumps(
            {k: info[k] for k in ("tag", "zip_sha256", "zip_bytes", "files", "models", "worst_case_hours", "official")},
            indent=1,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
