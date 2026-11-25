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
        short_tasks.append((t['instance_id'], t['repo'], len(p_text), len(diff_files), diff_files, len(lines), p_text.strip().replace('\n', ' ')))

print(f"Total short tasks: {len(short_tasks)}")
print(f"{'Task ID':<16} | {'Repo':<15} | {'P_len':<5} | {'Files':<5} | {'Lines':<5} | {'Problem Statement':<40}")
print("-" * 95)
# Sort by diff lines ascending
short_tasks.sort(key=lambda x: x[5])
for tid, repo, plen, nfiles, files, nlines, pdesc in short_tasks:
    repo_short = repo.split('/')[-1]
    print(f"{tid:<16} | {repo_short:<15} | {plen:<5} | {nfiles:<5} | {nlines:<5} | {pdesc[:40]:<40}")

