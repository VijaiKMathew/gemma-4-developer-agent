#!/usr/bin/env python3
"""Build and stage S41-8m candidate bundle with proven 8.0-minute budget envelope."""
import shutil
import re
from pathlib import Path
from harness import build_submission

ROOT = Path(__file__).resolve().parent.parent

def build_s41_8m():
    src_dir = ROOT / "candidates" / "S41" / "bundle"
    if not src_dir.exists():
        raise FileNotFoundError(f"Source bundle {src_dir} does not exist")
    
    staged_dir = ROOT / "build" / "staged_s41_8m"
    if staged_dir.exists():
        shutil.rmtree(staged_dir)
    shutil.copytree(src_dir, staged_dir)
    
    # 1. Update eval_config.yaml: max_time_minutes: 8.0
    eval_cfg = staged_dir / "eval_config.yaml"
    cfg_text = eval_cfg.read_text(encoding="utf-8")
    cfg_text = re.sub(r"max_time_minutes:\s*[\d.]+", "max_time_minutes: 8.0", cfg_text)
    eval_cfg.write_text(cfg_text, encoding="utf-8")
    
    # 2. In scripts (localize.py, edit.py, finalize.py), ensure emergency flush is dynamically synced or 390s
    for scr_name in ["localize.py", "edit.py", "finalize.py"]:
        scr_path = staged_dir / "skills" / "swe" / "scripts" / scr_name
        txt = scr_path.read_text(encoding="utf-8")
        # In edit.py, EMERGENCY_FLUSH_S default can be 390.0 for 8m
        txt = txt.replace("EMERGENCY_FLUSH_S = 210.0", "EMERGENCY_FLUSH_S = 390.0")
        scr_path.write_text(txt, encoding="utf-8")
        
    out_dir = ROOT / "candidates" / "S41-8m"
    if out_dir.exists():
        shutil.rmtree(out_dir)
        
    info = build_submission.build(staged_dir, out_dir, "S41-8m", allow_unproven=False)
    print(f"Successfully built S41-8m: sha256={info['zip_sha256'][:12]}, worst_case_hours={info['worst_case_hours']}")
    return info

if __name__ == "__main__":
    build_s41_8m()
