import json, re
from pathlib import Path
from collections import Counter

tasks = [json.loads(line) for line in Path("data/raw/tasks.jsonl").read_text().splitlines() if line.strip()]

multi_tasks = []
for t in tasks:
    patch = t.get("patch", "") or ""
    diff_files = re.findall(r"(?:--- a/|\+\+\+ b/)([^\n\t]+)", patch)
    diff_files = [f for f in diff_files if f != "/dev/null"]
    diff_files = list(dict.fromkeys(diff_files))
    lines = [l for l in patch.splitlines() if l.startswith(("+", "-")) and not l.startswith(("+++", "---"))]
    if len(diff_files) > 1:
        # Separate source files from doc files
        src_files = [f for f in diff_files if not f.startswith(("docs", "tutorial", "examples", "scripts"))]
        multi_tasks.append({
            "id": t["instance_id"],
            "repo": t["repo"].split("/")[-1],
            "n_all_files": len(diff_files),
            "n_src_files": len(src_files),
            "src_files": src_files,
            "all_files": diff_files,
            "n_lines": len(lines)
        })

print(f"Total multi-file tasks: {len(multi_tasks)}")
# Count how many have > 1 SOURCE files (vs 1 source file + docs)
multi_src = [m for m in multi_tasks if m['n_src_files'] > 1]
single_src_with_docs = [m for m in multi_tasks if m['n_src_files'] <= 1]
print(f"Tasks with > 1 real source files: {len(multi_src)} ({len(multi_src)/len(tasks)*100:.1f}%)")
print(f"Tasks with 1 source file + docs/tutorials: {len(single_src_with_docs)} ({len(single_src_with_docs)/len(tasks)*100:.1f}%)")

print("\n--- SAMPLE TASKS WITH > 1 REAL SOURCE FILE ---")
for m in multi_src[:15]:
    print(f"{m['id']:<15} | {m['repo']:<10} | {m['n_src_files']} src files | {m['n_lines']} lines | {m['src_files']}")

