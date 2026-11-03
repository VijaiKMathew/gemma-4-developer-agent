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
import re
import shutil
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


class BundleError(ValueError):
    pass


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
        target = (base / obj["__include__"]).resolve()
        if target != bundle and bundle not in target.parents:
            raise BundleError(f"!include {obj['__include__']} escapes the bundle")
        if not target.is_file():
            raise BundleError(f"!include {obj['__include__']} does not exist")
        if target.suffix in (".yaml", ".yml"):
            loaded = yaml.load(target.read_text(encoding="utf-8"), Loader=Loader)
            return _resolve_includes(loaded, target.parent, bundle, depth + 1)
        return target.read_text(encoding="utf-8")
    if isinstance(obj, dict):
        return {k: _resolve_includes(v, base, bundle, depth) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_resolve_includes(v, base, bundle, depth) for v in obj]
    return obj


def _agents(cfg: dict, base: Path, bundle: Path):
    yaml, Loader = _yaml()
    yield cfg
    refs = [s.get("config_path") for s in cfg.get("sub_agents") or [] if isinstance(s, dict)]
    refs += [
        t["agent_tool"].get("config_path")
        for t in cfg.get("tools") or []
        if isinstance(t, dict) and "agent_tool" in t
    ]
    for ref in filter(None, refs):
        p = (base / ref).resolve()
        if p != bundle and bundle not in p.parents:
            raise BundleError(f"config_path {ref} escapes the bundle")
        if not p.is_file():
            raise BundleError(f"config_path {ref} does not exist")
        sub = _resolve_includes(yaml.load(p.read_text(encoding="utf-8"), Loader=Loader), p.parent, bundle)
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
        if p.suffix.lower() not in ALLOWED_EXT:
            problems.append(f"disallowed extension: {rel}")
        if "__pycache__" in rel or rel.endswith(".pyc") or "/." in "/" + rel:
            problems.append(f"cache/hidden file: {rel}")
        if p.suffix == ".py":
            try:
                compile(p.read_bytes(), rel, "exec", dont_inherit=True)
            except SyntaxError as e:
                problems.append(f"{rel}:{e.lineno}: {e.msg}")
    total = sum(p.stat().st_size for p in files)
    if total >= MAX_BYTES:
        problems.append(f"bundle {total} bytes >= 3 GiB")
    if problems:
        raise BundleError("; ".join(problems))
    root_cfg = _resolve_includes(yaml.load((bundle / roots[0]).read_text(encoding="utf-8"), Loader=Loader), bundle, bundle)
    agents = list(_agents(root_cfg, bundle, bundle))
    models = {re.sub(r"^(openai|google|hosted_vllm|custom)/", "", a["model"]) for a in agents if a.get("model")}
    if len(models) != 1 or not models <= ALLOWED_MODELS:
        problems.append(f"models must be exactly one allowed model, got {sorted(models)}")
    for a in agents:
        gc = a.get("generate_content_config") or {}
        if set(gc) - SAMPLING_KEYS:
            problems.append(f"agent {a.get('name')}: disallowed sampling keys {sorted(set(gc) - SAMPLING_KEYS)}")
        if "thinking_level" in (gc.get("thinking_config") or {}):
            problems.append(f"agent {a.get('name')}: thinking_level is not forwarded correctly on vLLM")
        mot = int(gc.get("max_output_tokens", 16384))
        tb = int((gc.get("thinking_config") or {}).get("thinking_budget", 4096))
        if not 1 <= mot <= 32768:
            problems.append(f"agent {a.get('name')}: max_output_tokens out of [1, 32768]")
        if not 0 <= tb <= 32768:
            problems.append(f"agent {a.get('name')}: thinking_budget out of [0, 32768]")
        if not isinstance(a.get("instruction"), str) or not a["instruction"].strip():
            problems.append(f"agent {a.get('name')}: empty instruction")
        for skill in a.get("skills") or []:
            d = (bundle / skill).resolve()
            md = d / "SKILL.md"
            if d != bundle and bundle not in d.parents:
                problems.append(f"skill {skill} escapes the bundle")
                continue
            if not md.is_file():
                problems.append(f"skill {skill}: SKILL.md missing")
                continue
            text = md.read_text(encoding="utf-8")
            m = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
            fm = yaml.safe_load(m.group(1)) if m else None
            if not isinstance(fm, dict) or fm.get("name") != d.name or not fm.get("description"):
                problems.append(f"skill {skill}: frontmatter needs name == '{d.name}' and a description")
    ev = {}
    if (bundle / "eval_config.yaml").exists():
        raw = yaml.safe_load((bundle / "eval_config.yaml").read_text(encoding="utf-8")) or {}
        ev = raw.get("evaluation", raw)
        if set(ev) - EVAL_KEYS:
            problems.append(f"eval_config: unknown keys {sorted(set(ev) - EVAL_KEYS)}")
        cap = float(ev.get("max_time_minutes", 60))
        worst_h = (HIDDEN_TASKS * (cap + SETUP_MIN) + FIXED_SETUP_MIN) / 60
        proven = all(float(ev.get(k, float("inf"))) <= lim for k, lim in PROVEN.items())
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
        "worst_case_hours": round((HIDDEN_TASKS * (float(ev.get("max_time_minutes", 60)) + SETUP_MIN) + FIXED_SETUP_MIN) / 60, 2),
    }


def official_check(bundle: Path) -> dict:
    from harness.official import run

    r = run([str(ROOT / "harness" / "official_check.py"), str(bundle)])
    if r.returncode != 0:
        raise BundleError("official compile failed: " + (r.stdout + r.stderr).strip()[-2000:])
    start = r.stdout.find("{")
    end = r.stdout.rfind("}")
    if start < 0 or end < start:
        raise BundleError("official compile produced no JSON report: " + r.stdout[-1000:])
    return json.loads(r.stdout[start : end + 1])


def stage(src: Path, dst: Path) -> Path:
    if dst.exists():
        shutil.rmtree(dst)
    for p in sorted(src.rglob("*")):
        rel = p.relative_to(src)
        if p.is_dir() or "__pycache__" in rel.parts or p.suffix == ".pyc" or any(x.startswith(".") for x in rel.parts):
            continue
        target = dst / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, target)
    return dst


def build_zip(bundle: Path) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in sorted(bundle.rglob("*")):
            if not p.is_file():
                continue
            info = zipfile.ZipInfo(p.relative_to(bundle).as_posix(), date_time=ZIP_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            data = p.read_bytes()
            if p.suffix.lower() in TEXT_EXT:
                data = data.replace(b"\r\n", b"\n")
            z.writestr(info, data)
    return buf.getvalue()


def freeze(tag: str, staged: Path, manifest: dict) -> None:
    if tag == "dev":
        return
    cand = CANDIDATES / tag
    man = cand / "MANIFEST.json"
    if man.exists():
        old = json.loads(man.read_text(encoding="utf-8"))["zip_sha256"]
        if old != manifest["zip_sha256"]:
            raise BundleError(f"tag {tag} is frozen with sha {old[:12]}; use a new tag")
        return
    cand.mkdir(parents=True, exist_ok=True)
    shutil.copytree(staged, cand / "bundle")
    man.write_text(json.dumps(manifest, indent=1), encoding="utf-8")


def build(agent: Path, out: Path, tag: str, allow_unproven: bool = False) -> dict:
    staged = stage(agent, out / "submission")
    info = validate_bundle(staged, allow_unproven=allow_unproven)
    info["official"] = official_check(staged)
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
    a = ap.parse_args(argv)
    try:
        info = build(a.agent, a.out, a.tag, a.allow_unproven)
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
