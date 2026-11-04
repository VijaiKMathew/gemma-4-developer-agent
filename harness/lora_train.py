#!/usr/bin/env python3
"""LoRA SFT Training & Adapter Validation Orchestrator (P3-1).

Orchestrates parameter-efficient fine-tuning (LoRA) for small-model tracks (E4B / E2B)
and 31B tracks targeting the C9 wrong-file localization failure cohort:
1. Ingests clean trajectories from `data/distill/*_clean.jsonl` (filtered by `harness/distill_filter.py`).
2. Proves panel disjointness against `configs/panel_solvable.json` via `lora_prep.verify_panel_disjointness`.
3. Converts trajectories into QAT-aligned SFT training pairs with concise `<|channel>thought` and `STATE:` blocks.
4. Generates PEFT `adapter_config.json` adhering strictly to allowed target modules (`q_proj`, `k_proj`, `v_proj`, `o_proj`, `gate_proj`, `up_proj`, `down_proj`) with unit scaling ($\alpha = r$).
5. Validates the generated adapter configuration using `lora_prep.validate_adapter_config`.
6. Stages trained `adapter_config.json` and `adapter_model.safetensors` into an agent submission bundle
   and wires `adapter: <name>` in `agent.yaml`.
"""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path
from typing import Any

from harness import lora_prep

ROOT = Path(__file__).resolve().parent.parent


def build_adapter_config(
    model_name_or_path: str = "google/gemma-4-e4b-it",
    r: int = 16,
    lora_alpha: int = 16,
    lora_dropout: float = 0.05,
) -> dict[str, Any]:
    """Generate PEFT LoRA adapter config compatible with vLLM QAT models."""
    return {
        "base_model_name_or_path": model_name_or_path,
        "peft_type": "LORA",
        "task_type": "CAUSAL_LM",
        "r": r,
        "lora_alpha": lora_alpha,
        "lora_dropout": lora_dropout,
        "target_modules": [
            "q_proj",
            "k_proj",
            "v_proj",
            "o_proj",
            "gate_proj",
            "up_proj",
            "down_proj",
        ],
        "bias": "none",
        "modules_to_save": None,
    }


def prepare_lora_dataset(
    input_jsonl_paths: list[Path],
    panel_path: Path,
    output_train_jsonl: Path,
    max_thought_words: int = 180,
) -> dict[str, Any]:
    """Verify panel disjointness and format training dataset."""
    disjoint_rep = lora_prep.verify_panel_disjointness(input_jsonl_paths, panel_path)
    if not disjoint_rep["disjoint"]:
        raise ValueError(
            f"Training data overlaps with evaluation panel: {disjoint_rep['overlapping_task_ids']}"
        )

    output_train_jsonl.parent.mkdir(parents=True, exist_ok=True)
    turn_count = 0

    with open(output_train_jsonl, "w", encoding="utf-8") as out_fh:
        for p in input_jsonl_paths:
            if not p.exists():
                continue
            for line in p.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                rec = json.loads(line)
                steps = rec.get("steps") or []
                for s in steps:
                    thought = s.get("thought") or s.get("reasoning") or "Locating fix location."
                    state = s.get("state") or "LOCALIZE | inspect symbols"
                    tool_name = s.get("tool_name") or "run_command"
                    tool_args = s.get("tool_args") or {}
                    formatted = lora_prep.format_sft_turn(
                        thought=thought,
                        state_line=state,
                        tool_name=tool_name,
                        tool_args=tool_args,
                        max_thought_words=max_thought_words,
                    )
                    out_fh.write(json.dumps({"text": formatted}) + "\n")
                    turn_count += 1
                sft_turns = rec.get("sft_examples") or []
                for st in sft_turns:
                    comp = st.get("completion") or ""
                    if comp:
                        out_fh.write(json.dumps({"text": comp}) + "\n")
                        turn_count += 1

    return {
        "total_records": disjoint_rep["total_records"],
        "turns_formatted": turn_count,
        "output_path": str(output_train_jsonl),
    }


def inject_adapter_into_bundle(
    adapter_dir: Path,
    bundle_dir: Path,
    adapter_subpath: str = "adapters/swe_lora",
    wire_agent_yaml: bool = True,
) -> Path:
    """Validate a trained LoRA adapter directory, copy it into an agent bundle, and wire agent.yaml."""
    cfg_path = adapter_dir / "adapter_config.json"
    if not cfg_path.is_file():
        raise FileNotFoundError(f"Missing adapter_config.json in {adapter_dir}")
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    errs = lora_prep.validate_adapter_config(cfg)
    if errs:
        raise ValueError(f"Invalid adapter_config.json: {errs}")

    weights_path = adapter_dir / "adapter_model.safetensors"
    if not weights_path.is_file():
        raise FileNotFoundError(f"Missing adapter_model.safetensors in {adapter_dir}")

    dst = bundle_dir / adapter_subpath
    dst.mkdir(parents=True, exist_ok=True)
    shutil.copy2(cfg_path, dst / "adapter_config.json")
    shutil.copy2(weights_path, dst / "adapter_model.safetensors")

    adapter_name = (
        Path(adapter_subpath).relative_to("adapters").as_posix().replace("/", "_")
        if adapter_subpath.startswith("adapters/")
        else Path(adapter_subpath).name
    )
    agent_yaml = bundle_dir / "agent.yaml"
    if wire_agent_yaml and agent_yaml.is_file():
        raw = agent_yaml.read_text(encoding="utf-8")
        if "\nadapter:" not in raw and not raw.startswith("adapter:"):
            lines = raw.splitlines()
            out_lines: list[str] = []
            inserted = False
            for ln in lines:
                out_lines.append(ln)
                if not inserted and ln.strip().startswith("model:"):
                    out_lines.append(f"adapter: {adapter_name}")
                    inserted = True
            if not inserted:
                out_lines.append(f"adapter: {adapter_name}")
            agent_yaml.write_text("\n".join(out_lines) + "\n", encoding="utf-8")

    return dst


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out-dir", type=Path, default=ROOT / "build" / "lora_adapter")
    ap.add_argument("--r", type=int, default=16)
    ap.add_argument("--model", choices=["e4b", "31b"], default="e4b")
    args = ap.parse_args(argv)

    base_model = (
        "/kaggle/input/models/google/gemma-4/other/gemma-4-e4b-it-qat-w4a16-ct/2"
        if args.model == "e4b"
        else "/kaggle/input/models/google/gemma-4/other/gemma-4-31b-it-qat-w4a16-ct/2"
    )
    cfg = build_adapter_config(model_name_or_path=base_model, r=args.r, lora_alpha=args.r)
    errs = lora_prep.validate_adapter_config(cfg, model_track=args.model)
    if errs:
        print(f"ERROR: Invalid adapter config: {errs}")
        return 1

    args.out_dir.mkdir(parents=True, exist_ok=True)
    cfg_path = args.out_dir / "adapter_config.json"
    cfg_path.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    print(f"Generated validated adapter config at {cfg_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
