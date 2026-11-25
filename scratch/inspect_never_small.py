import json
from pathlib import Path

tasks = {t['instance_id']: t for t in [json.loads(line) for line in Path("data/raw/tasks.jsonl").read_text().splitlines() if line.strip()]}

never_sample = [
    "rich_3278", "rich_3471", "fastapi_14479", "rich_3105", 
    "rich_3469", "rich_3470", "rich_3944", "fastapi_13920", 
    "fastapi_14258", "fastapi_15589", "fastapi_5624", "rich_3063"
]

for tid in never_sample:
    if tid in tasks:
        t = tasks[tid]
        print(f"=== {tid} ({t['repo'].split('/')[-1]}) ===")
        print("Problem Statement:", t['problem_statement'].strip())
        print("Gold Patch:\n", t['patch'].strip())
        print("Test Patch:\n", t['test_patch'].strip())
        print("-" * 60)
