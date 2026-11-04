#!/usr/bin/env python3
"""LoRA SFT Dataset Preparation & Adapter Configuration Validator (P3-1).

Provides offline, deterministic utilities for preparing QAT-aligned LoRA SFT trajectories
and validating PEFT adapter configurations before bundling into a Kaggle submission:
  1. Panel Disjointness Guard (`verify_panel_disjointness`): proves zero task_id or repo
     overlap between training trajectories and `configs/panel_solvable.json`.
  2. Trajectory Turn Formatter (`format_sft_turn`): enforces concise `<|channel>thought`
     blocks (<= 180 words), mandatory `STATE:` breadcrumbs, and heredoc `edit.py` tool calls.
  3. PEFT Adapter Config Validator (`validate_adapter_config`): enforces rank r in {8, 16},
     alpha == r, and restricts target_modules to the 7 text decoder linear projections
     (preventing vLLM Multimodal/PLE crashes and logit drift on 4-bit QAT weights).
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ALLOWED_TARGET_MODULES = frozenset({
    "q_proj",
    "k_proj",
    "v_proj",
    "o_proj",
    "gate_proj",
    "up_proj",
    "down_proj",
})

FORBIDDEN_TARGET_MODULES = frozenset({
    "all-linear",
    "embed_tokens",
    "lm_head",
    "embed_tokens_per_layer",
    "per_layer_model_projection",
})


def verify_panel_disjointness(
    jsonl_paths: list[str | Path],
    panel_path: str | Path,
    allow_same_repo: bool = False,
) -> dict[str, Any]:
    """Verify that SFT JSONL files share zero task_ids (and optionally zero repos) with the evaluation panel."""
    panel_data = json.loads(Path(panel_path).read_text(encoding="utf-8"))
    if isinstance(panel_data, list):
        panel_ids = {t["instance_id"] if isinstance(t, dict) else str(t) for t in panel_data}
        panel_repos = {t["repo"] for t in panel_data if isinstance(t, dict) and "repo" in t}
    elif isinstance(panel_data, dict):
        tasks = panel_data.get("tasks", [])
        panel_ids = {t["instance_id"] if isinstance(t, dict) else str(t) for t in tasks}
        panel_repos = {t["repo"] for t in tasks if isinstance(t, dict) and "repo" in t}
    else:
        panel_ids = set()
        panel_repos = set()

    overlapping_ids: set[str] = set()
    overlapping_repos: set[str] = set()
    total_records = 0

    for p in jsonl_paths:
        path = Path(p)
        if not path.exists():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            rec = json.loads(line)
            total_records += 1
            tid = rec.get("instance_id") or rec.get("task_id") or ""
            repo = rec.get("repo") or ""
            if tid in panel_ids:
                overlapping_ids.add(tid)
            if repo and repo in panel_repos and not allow_same_repo:
                overlapping_repos.add(repo)

    disjoint = not overlapping_ids and (allow_same_repo or not overlapping_repos)
    return {
        "disjoint": disjoint,
        "total_records": total_records,
        "overlapping_task_ids": sorted(overlapping_ids),
        "overlapping_repos": sorted(overlapping_repos),
    }


def format_sft_turn(
    thought: str,
    state_line: str,
    tool_name: str,
    tool_args: dict[str, Any],
    max_thought_words: int = 180,
) -> str:
    """Format a single assistant turn preserving concise reasoning, STATE breadcrumb, and tool call."""
    words = thought.strip().split()
    if len(words) > max_thought_words:
        thought_clean = " ".join(words[:max_thought_words])
    else:
        thought_clean = " ".join(words)

    state_clean = state_line.strip()
    if not state_clean.startswith("STATE:"):
        state_clean = f"STATE: {state_clean}"

    parts = []
    for k in sorted(tool_args.keys()):
        val = tool_args[k]
        val_str = val if isinstance(val, str) else json.dumps(val, ensure_ascii=False)
        parts.append(f'{k}:<|"|>{val_str}<|"|>')
    call_body = ",".join(parts)
    return (
        f"<|channel>thought\n{thought_clean}<channel|>"
        f"{state_clean}\n"
        f"<|tool_call>call:{tool_name}{{{call_body}}}<tool_call|><|turn|>"
    )


def validate_adapter_config(config: dict[str, Any], model_track: str = "31b") -> list[str]:
    """Return a list of validation errors for a LoRA `adapter_config.json` payload (empty list = valid)."""
    errors: list[str] = []
    if config.get("peft_type") != "LORA":
        errors.append(f"peft_type must be 'LORA', got {config.get('peft_type')!r}")

    r = config.get("r")
    alpha = config.get("lora_alpha")
    if r not in (8, 16):
        errors.append(f"LoRA rank r must be 8 or 16 for QAT weight stability, got {r!r}")
    if alpha != r:
        errors.append(f"lora_alpha ({alpha!r}) must equal r ({r!r}) (unit scaling alpha/r = 1.0)")

    target = config.get("target_modules")
    if isinstance(target, str):
        errors.append(f"target_modules must be an explicit list of linear projections, not {target!r}")
    elif isinstance(target, list):
        tset = set(target)
        forbidden = tset & FORBIDDEN_TARGET_MODULES
        if forbidden:
            errors.append(f"target_modules contains forbidden modules: {sorted(forbidden)}")
        unknown = tset - ALLOWED_TARGET_MODULES
        if unknown:
            errors.append(f"target_modules contains unsupported modules: {sorted(unknown)}")
        if not tset:
            errors.append("target_modules cannot be empty")
    else:
        errors.append("target_modules must be a non-empty list of strings")

    if config.get("modules_to_save"):
        errors.append(f"modules_to_save must be empty/None to avoid tied-embedding vLLM crashes, got {config.get('modules_to_save')!r}")

    return errors
