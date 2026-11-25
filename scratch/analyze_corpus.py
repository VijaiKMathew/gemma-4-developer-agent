import json, re
from pathlib import Path
from collections import Counter

tasks_file = Path("data/raw/tasks.jsonl")
tasks = [json.loads(line) for line in tasks_file.read_text().splitlines() if line.strip()]

print(f"Total tasks in corpus: {len(tasks)}")

repos = Counter(t["repo"] for t in tasks)
print("Repositories:", dict(repos))

patch_stats = []
for t in tasks:
    patch = t.get("patch", "") or ""
    p_text = t.get("problem_statement", "") or ""
    
    # Extract file names from --- a/ or +++ b/ or diff --git a/
    diff_files = re.findall(r"(?:--- a/|\+\+\+ b/|diff --git a/)(\S+)", patch)
    diff_files = list(dict.fromkeys(f for f in diff_files if f != "/dev/null"))
    
    lines = [l for l in patch.splitlines() if l.startswith(("+", "-")) and not l.startswith(("+++", "---"))]
    
    patch_stats.append({
        "instance_id": t["instance_id"],
        "repo": t["repo"],
        "n_files": len(diff_files),
        "files": diff_files,
        "n_diff_lines": len(lines),
        "problem_len": len(p_text),
        "has_repro_snippet": bool(re.search(r"```python|def test_|Traceback \(most recent call last\):", p_text))
    })

print(f"Tasks with problem_len < 300 chars: {sum(1 for s in patch_stats if s['problem_len'] < 300)}")
print(f"Tasks with problem_len < 500 chars: {sum(1 for s in patch_stats if s['problem_len'] < 500)}")
print(f"Tasks with code/traceback snippets: {sum(1 for s in patch_stats if s['has_repro_snippet'])}")
print(f"Tasks without code/traceback snippets: {sum(1 for s in patch_stats if not s['has_repro_snippet'])}")

single_file = [s for s in patch_stats if s['n_files'] == 1]
print(f"Single-file tasks: {len(single_file)} ({len(single_file)/len(tasks)*100:.1f}%)")

small_single = [s for s in patch_stats if s['n_files'] == 1 and s['n_diff_lines'] <= 15]
print(f"Small single-file tasks (<= 15 diff lines, 1 file): {len(small_single)} ({len(small_single)/len(tasks)*100:.1f}%)")

medium_single = [s for s in patch_stats if s['n_files'] == 1 and 15 < s['n_diff_lines'] <= 40]
print(f"Medium single-file tasks (16-40 diff lines, 1 file): {len(medium_single)} ({len(medium_single)/len(tasks)*100:.1f}%)")

multi_file = [s for s in patch_stats if s['n_files'] > 1]
print(f"Multi-file tasks (> 1 file): {len(multi_file)} ({len(multi_file)/len(tasks)*100:.1f}%)")

multi_diff_lines = [s['n_diff_lines'] for s in multi_file]
print(f"Multi-file tasks median lines: {sorted(multi_diff_lines)[len(multi_diff_lines)//2] if multi_diff_lines else 0}")
print(f"Multi-file tasks with <= 30 lines: {sum(1 for s in multi_file if s['n_diff_lines'] <= 30)}")

# Distribution of line changes across all 129 tasks
all_lines = sorted(s['n_diff_lines'] for s in patch_stats)
print(f"Diff lines quartiles: min={all_lines[0]}, 25%={all_lines[len(all_lines)//4]}, 50%={all_lines[len(all_lines)//2]}, 75%={all_lines[3*len(all_lines)//4]}, max={all_lines[-1]}")

