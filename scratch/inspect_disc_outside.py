import json, re
from pathlib import Path

panel = json.load(open("configs/panel.json"))
solvable = set(json.load(open("configs/panel_solvable.json")))
discriminating = set(panel.get("discriminating", []))
disc_outside = sorted(discriminating - solvable)

tasks = {t['instance_id']: t for t in [json.loads(line) for line in Path("data/raw/tasks.jsonl").read_text().splitlines() if line.strip()]}

print(f"{'Task ID':<16} | {'Repo':<10} | {'Files':<5} | {'Lines':<5} | {'Problem Statement':<45}")
print("-" * 90)

for tid in disc_outside:
    t = tasks[tid]
    p_text = (t.get("problem_statement") or "").strip().replace("\n", " ")
    patch = t.get("patch") or ""
    diff_files = re.findall(r"(?:--- a/|\+\+\+ b/)([^\n\t]+)", patch)
    diff_files = [f for f in diff_files if f != "/dev/null"]
    diff_files = list(dict.fromkeys(diff_files))
    lines = [l for l in patch.splitlines() if l.startswith(("+", "-")) and not l.startswith(("+++", "---"))]
    print(f"{tid:<16} | {t['repo'].split('/')[-1]:<10} | {len(diff_files):<5} | {len(lines):<5} | {p_text[:45]:<45}")

