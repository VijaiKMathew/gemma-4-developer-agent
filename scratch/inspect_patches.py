import json
from pathlib import Path

tasks = {t['instance_id']: t for t in [json.loads(line) for line in Path("data/raw/tasks.jsonl").read_text().splitlines() if line.strip()]}

for tid in ['requests_7502', 'rich_4077', 'rich_4079', 'rich_4076', 'rich_4075', 'rich_3506', 'rich_3521']:
    if tid in tasks:
        t = tasks[tid]
        print(f"=== {tid} ===")
        print("Problem statement:\n", t['problem_statement'].strip())
        print("\nGold patch:\n", t['patch'].strip())
        print("\nTest patch:\n", t['test_patch'].strip())
        print("=" * 60)
