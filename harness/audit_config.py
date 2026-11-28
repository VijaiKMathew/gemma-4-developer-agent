"""Audit a bundle against the known silent-no-op and off-regime settings.

    uv run python -m harness.audit_config candidates/S48/bundle
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from harness import ui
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
            import struct
            for ad_name in sorted(declared_adapters):
                st_path = adapters_dir / ad_name / "adapter_model.safetensors"
                if not st_path.is_file():
                    warnings.append(f"declared adapter '{ad_name}' is missing adapter_model.safetensors")
                else:
                    try:
                        raw = st_path.read_bytes()
                        hlen = struct.unpack("<Q", raw[:8])[0]
                        hdr = json.loads(raw[8 : 8 + hlen].decode("utf-8"))
                        t_keys = [k for k in hdr if k != "__metadata__"]
                        if len(t_keys) <= 4:
                            warnings.append(f"declared adapter '{ad_name}' has only {len(t_keys)} tensors (stub adapter)")
                    except Exception as e:
                        warnings.append(f"declared adapter '{ad_name}' unreadable safetensors ({e})")
            infos.append(f"declared_adapters={sorted(declared_adapters)}")
    return {"bundle": str(bundle), "models": sorted(models), "eval": ev, "warnings": warnings, "infos": infos}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("bundles", nargs="+", type=Path)
    a = ap.parse_args(argv)
    for b in a.bundles:
        r = audit(b)
        tag = b.parent.name if b.name == "bundle" else b.name
        models_str = ", ".join(r["models"])
        eval_cfg = r["eval"]
        max_time = eval_cfg.get("max_time_minutes", "N/A")
        timeout = eval_cfg.get("timeout_seconds", "N/A")
        max_calls = eval_cfg.get("max_tool_calls", "N/A")
        max_turns = eval_cfg.get("max_turns", "N/A")

        lines = [
            f"Candidate Tag:      {ui.style(tag, bold=True, fg=ui.BRIGHT_GREEN)}",
            f"Base Model:         {ui.style(models_str, fg=ui.CYAN)}",
            f"Budget Settings:    {ui.metric_pill('Time', f'{max_time}m')} {ui.metric_pill('Timeout', f'{timeout}s')} {ui.metric_pill('Calls', f'{max_calls}')} {ui.metric_pill('Turns', f'{max_turns}')}",
        ]
        for inf in r["infos"]:
            lines.append(f"Operational Info:   {ui.badge(inf, 'info')}")

        if r["warnings"]:
            warn_count = len(r["warnings"])
            lines.append(f"Audit Feedback:     {ui.badge(f'{warn_count} item(s) to optimize', 'diagnostic')}")
            for w in r["warnings"]:
                lines.append(f"  • {ui.style(w, fg=ui.YELLOW)}")
            print(ui.box(f"Bundle Configuration Audit: {tag}", lines, style_color="yellow", icon="🔍"))
        else:
            lines.append(f"Regime Status:      {ui.badge('Clean & Optimal (0 audit warnings)', 'ok')}")
            print(ui.box(f"Bundle Configuration Audit: {tag}", lines, style_color="green", icon="✨"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
