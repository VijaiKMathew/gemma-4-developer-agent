import json, re
from pathlib import Path

tasks = [json.loads(line) for line in Path("data/raw/tasks.jsonl").read_text().splitlines() if line.strip()]

multi_tasks = []
for t in tasks:
    patch = t.get("patch", "") or ""
    diff_files = re.findall(r"(?:--- a/|\+\+\+ b/)([^\n\t]+)", patch)
    diff_files = [f for f in diff_files if f != "/dev/null"]
    diff_files = list(dict.fromkeys(diff_files))
    lines = [l for l in patch.splitlines() if l.startswith(("+", "-")) and not l.startswith(("+++", "---"))]
    if len(diff_files) > 1:
        multi_tasks.append({
            "id": t["instance_id"],
            "repo": t["repo"].split("/")[-1],
            "n_files": len(diff_files),
            "files": diff_files,
            "n_lines": len(lines),
            "p_text": (t.get("problem_statement") or "").strip().replace("\n", " ")[:50]
        })

print(f"Total multi-file tasks: {len(multi_tasks)}")
multi_tasks.sort(key=lambda x: x["n_lines"])
for m in multi_tasks[:20]:
    print(f"{m['id']:<16} | {m['repo']:<10} | {m['n_files']} files | {m['n_lines']:<4} lines | {m['files'][:3]}")

