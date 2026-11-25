import json, re
from pathlib import Path

tasks = [json.loads(line) for line in Path("data/raw/tasks.jsonl").read_text().splitlines() if line.strip()]

short_tasks = []
for t in tasks:
    p_text = t.get("problem_statement", "") or ""
    patch = t.get("patch", "") or ""
    diff_files = re.findall(r"(?:--- a/|\+\+\+ b/)([^\n\t]+)", patch)
    diff_files = [f for f in diff_files if f != "/dev/null"]
    diff_files = list(dict.fromkeys(diff_files))
    lines = [l for l in patch.splitlines() if l.startswith(("+", "-")) and not l.startswith(("+++", "---"))]
    
    if len(p_text) < 300:
        short_tasks.append({
            "instance_id": t["instance_id"],
            "repo": t["repo"],
            "problem_statement": p_text.strip(),
            "n_files": len(diff_files),
            "files": diff_files,
            "n_lines": len(lines),
            "patch": patch
        })

print(f"Total short tasks (<300 chars): {len(short_tasks)}")
print("\n--- SAMPLE SHORT TASKS ---")
for st in short_tasks[:10]:
    print(f"[{st['instance_id']}] ({st['repo']}) Files: {st['files']} ({st['n_lines']} lines)")
    print(f"Problem: {st['problem_statement']}")
    print("-" * 60)
