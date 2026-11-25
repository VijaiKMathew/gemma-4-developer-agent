import json, re
from pathlib import Path

p = json.load(open("configs/panel.json"))
tasks = {t['instance_id']: t for t in [json.loads(line) for line in Path("data/raw/tasks.jsonl").read_text().splitlines() if line.strip()]}

def get_stats(task_ids):
    stats = []
    for tid in task_ids:
        if tid not in tasks:
            continue
        t = tasks[tid]
        p_text = t.get("problem_statement", "") or ""
        patch = t.get("patch", "") or ""
        diff_files = re.findall(r"(?:--- a/|\+\+\+ b/)([^\n\t]+)", patch)
        diff_files = [f for f in diff_files if f != "/dev/null"]
        diff_files = list(dict.fromkeys(diff_files))
        lines = [l for l in patch.splitlines() if l.startswith(("+", "-")) and not l.startswith(("+++", "---"))]
        stats.append({
            "id": tid,
            "repo": t["repo"].split("/")[-1],
            "p_len": len(p_text),
            "n_files": len(diff_files),
            "files": diff_files,
            "n_lines": len(lines),
            "p_text": p_text.strip().replace("\n", " ")[:60]
        })
    return stats

disc_stats = get_stats(p.get("discriminating", []))
never_stats = get_stats(p.get("never", []))
always_stats = get_stats(p.get("always", []))

print(f"=== ALWAYS SOLVED ({len(always_stats)}) ===")
for s in always_stats:
    print(f"  {s['id']:<15} | {s['repo']:<10} | {s['n_files']} files | {s['n_lines']:<3} lines | {s['p_text']}")

print(f"\n=== DISCRIMINATING TASKS ({len(disc_stats)}) ===")
# Sort by n_lines
disc_stats.sort(key=lambda x: x['n_lines'])
print(f"Distribution of lines in discriminating: min={disc_stats[0]['n_lines']}, median={disc_stats[len(disc_stats)//2]['n_lines']}, max={disc_stats[-1]['n_lines']}")
print(f"Disc tasks <= 15 lines: {sum(1 for s in disc_stats if s['n_lines'] <= 15)}")
print(f"Disc tasks 1 file: {sum(1 for s in disc_stats if s['n_files'] == 1)}")
print("Sample small discriminating tasks:")
for s in disc_stats[:15]:
    print(f"  {s['id']:<15} | {s['repo']:<10} | {s['n_files']} files | {s['n_lines']:<3} lines | {s['p_text']}")

print(f"\n=== NEVER SOLVED TASKS ({len(never_stats)}) ===")
never_stats.sort(key=lambda x: x['n_lines'])
print(f"Distribution of lines in never: min={never_stats[0]['n_lines']}, median={never_stats[len(never_stats)//2]['n_lines']}, max={never_stats[-1]['n_lines']}")
print(f"Never tasks <= 15 lines: {sum(1 for s in never_stats if s['n_lines'] <= 15)}")
print(f"Never tasks <= 30 lines: {sum(1 for s in never_stats if s['n_lines'] <= 30)}")
print(f"Never tasks 1 file: {sum(1 for s in never_stats if s['n_files'] == 1)}")
print("Sample small never tasks:")
for s in never_stats[:15]:
    print(f"  {s['id']:<15} | {s['repo']:<10} | {s['n_files']} files | {s['n_lines']:<3} lines | {s['p_text']}")

