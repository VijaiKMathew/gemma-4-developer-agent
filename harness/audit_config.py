"""Audit a bundle against the known silent-no-op and off-regime settings.

    uv run python -m harness.audit_config candidates/S4/bundle
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from harness.build_submission import _agents, _resolve_includes, _yaml


def audit(bundle: Path) -> dict:
    yaml, Loader = _yaml()
    bundle = Path(bundle).resolve()
    root = next(p for p in bundle.glob("*.y*ml") if p.stem in ("agent", "root_agent"))
    cfg = _resolve_includes(yaml.load(root.read_text(encoding="utf-8"), Loader=Loader), bundle, bundle)
    agents = list(_agents(cfg, bundle, bundle))
    ev = (yaml.safe_load((bundle / "eval_config.yaml").read_text(encoding="utf-8")) or {}).get("evaluation", {})
    warnings: list[str] = []
    infos: list[str] = []
    calls = int(ev.get("max_tool_calls", 0))
    minutes = float(ev.get("max_time_minutes", 0))
    timeout = int(ev.get("timeout_seconds", 0))
    if calls < 20:
        warnings.append(f"max_tool_calls={calls} < 20: the harness budget_warning never fires")
    else:
        infos.append(f"budget_warning starts at call {calls - 10}")
    if timeout >= minutes * 60:
        warnings.append(f"timeout_seconds={timeout} >= session {minutes * 60:.0f}s: one command can consume the task")
    models = {a.get("model") for a in agents if a.get("model")}
    for a in agents:
        gc = a.get("generate_content_config") or {}
        out = int(gc.get("max_output_tokens", 16384))
        think = int((gc.get("thinking_config") or {}).get("thinking_budget", 4096))
        thoughts = (gc.get("thinking_config") or {}).get("include_thoughts")
        if out < 2048:
            warnings.append(f"{a.get('name')}: max_output_tokens={out} < 2048 truncates edits")
        if out != 8192:
            warnings.append(f"{a.get('name')}: max_output_tokens={out}; reference regime is 8192")
        if think >= out:
            warnings.append(f"{a.get('name')}: thinking_budget={think} >= output={out}")
        if not (1024 <= think <= 4096):
            warnings.append(
                f"{a.get('name')}: thinking_budget={think}; valid regime is 1024..4096 (2048 for 5-6m cadence, 4096 for 8m+)"
            )
        if thoughts is False:
            warnings.append(f"{a.get('name')}: include_thoughts=false; public ablation 51/129 on vs 35/129 off")
        tools = a.get("tools") or []
        graph = {"search_similar_code", "get_code_neighbors", "get_code_subgraph"}
        declared = {t for t in tools if isinstance(t, str)} & graph
        if declared:
            warnings.append(f"{a.get('name')}: declares graph tools {sorted(declared)}; this injects a navigation paragraph")
    adapters_dir = bundle / "adapters"
    if adapters_dir.is_dir():
        from harness import lora_prep

        st_files = list(adapters_dir.rglob("*.safetensors"))
        cfg_files = list(adapters_dir.rglob("adapter_config.json"))
        declared_adapters = {a.get("adapter") for a in agents if a.get("adapter")}
        if st_files and not declared_adapters:
            warnings.append("adapters/ contains .safetensors weights but no agent declares 'adapter:' in agent.yaml")
        for cf in cfg_files:
            try:
                acfg = json.loads(cf.read_text(encoding="utf-8"))
                for err in lora_prep.validate_adapter_config(acfg):
                    warnings.append(f"{cf.relative_to(bundle)}: {err}")
            except Exception as e:
                warnings.append(f"{cf.relative_to(bundle)}: unreadable adapter_config.json ({e})")
        if declared_adapters:
            infos.append(f"declared_adapters={sorted(declared_adapters)}")
    return {"bundle": str(bundle), "models": sorted(models), "eval": ev, "warnings": warnings, "infos": infos}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("bundles", nargs="+", type=Path)
    a = ap.parse_args(argv)
    for b in a.bundles:
        r = audit(b)
        print(f"\n== {b} ==")
        print(json.dumps({"models": r["models"], "eval": r["eval"]}, indent=1))
        for w in r["warnings"]:
            print("  WARN", w)
        for i in r["infos"]:
            print("  info", i)
    return 0


if __name__ == "__main__":
    sys.exit(main())
