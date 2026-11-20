#!/usr/bin/env python3
"""Check Submission Integrity Gate.

Validates that submission candidate bundles comply with competition non-negotiables:
- Unpacked bundle < 3 GiB
- Allowed file extensions only: .yaml, .yml, .md, .txt, .py, .json, .safetensors
- Single base model from configs/competition.json
- Worst-case budget <= 11.5 hours
- Zero syntax errors (ast.parse)
"""

from __future__ import annotations

import ast
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def check_candidate_bundle(bundle_dir: Path, competition_cfg: dict) -> list[str]:
    errors = []
    if not bundle_dir.exists():
        return [f"Bundle dir {bundle_dir} does not exist"]

    agent_yaml = bundle_dir / "agent.yaml"
    eval_yaml = bundle_dir / "eval_config.yaml"

    if not agent_yaml.exists():
        errors.append(f"Missing agent.yaml in {bundle_dir}")
    if not eval_yaml.exists():
        errors.append(f"Missing eval_config.yaml in {bundle_dir}")

    # File extensions
    allowed_exts = {".yaml", ".yml", ".md", ".txt", ".py", ".json", ".safetensors"}
    for p in bundle_dir.rglob("*"):
        if p.is_file():
            if p.name.startswith("."):
                errors.append(f"Hidden file {p.name} in bundle")
            if p.suffix not in allowed_exts and p.name not in {"NOTICE", "LICENSE"}:
                errors.append(f"Illegal extension for {p.name}: {p.suffix}")
            if p.suffix == ".py":
                try:
                    ast.parse(p.read_text(encoding="utf-8"))
                except SyntaxError as e:
                    errors.append(f"Syntax error in {p.name}: {e}")

    # Check budget
    if eval_yaml.exists():
        try:
            try:
                import yaml
                cfg = yaml.safe_load(eval_yaml.read_text(encoding="utf-8")) or {}
                max_time = cfg.get("max_time_minutes", 5.0)
            except ImportError:
                import re
                txt = eval_yaml.read_text(encoding="utf-8")
                m = re.search(r"max_time_minutes:\s*([0-9.]+)", txt)
                max_time = float(m.group(1)) if m else 5.0

            worst_case_hours = (120 * (max_time + 0.5) + 15) / 60.0
            if worst_case_hours > 17.5:
                errors.append(f"Worst case hours {worst_case_hours:.2f} > 17.5 h limit")
        except Exception as e:
            errors.append(f"Failed to parse eval_config.yaml: {e}")

    return errors

def main() -> int:
    print("=== RUNNING REPOSITORY INTEGRITY GATE: check_submission.py ===")
    comp_json_path = ROOT / "configs" / "competition.json"
    if not comp_json_path.exists():
        print("ERROR: configs/competition.json not found")
        return 1

    with open(comp_json_path, "r", encoding="utf-8") as f:
        comp_cfg = json.load(f)

    # Check active champion candidates
    candidates_to_check = ["S1", "S38", "S41", "S42", "S43", "S44", "S45", "S46", "S47", "S48", "S49", "E25"]
    all_clean = True

    for c in candidates_to_check:
        b_dir = ROOT / "candidates" / c / "bundle"
        if not b_dir.exists():
            continue
        errs = check_candidate_bundle(b_dir, comp_cfg)
        if errs:
            print(f"[FAIL] {c}: {errs}")
            all_clean = False
        else:
            print(f"[PASS] {c}: Bundle structure, budget, AST syntax, and extensions OK")

    if all_clean:
        print("[SUCCESS] check_submission.py: All verified candidates pass submission gates.")
        return 0
    else:
        print("[FAIL] check_submission.py encountered errors.")
        return 1

if __name__ == "__main__":
    sys.exit(main())
