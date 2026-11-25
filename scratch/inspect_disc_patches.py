import json
from pathlib import Path

disc_sample = [
    "fastapi_14361", "fastapi_14360", "fastapi_14791", "fastapi_14430",
    "requests_7315", "requests_7328", "requests_7205", "rich_3130"
]

tasks = {t['instance_id']: t for t in [json.loads(line) for line in Path("data/raw/tasks.jsonl").read_text().splitlines() if line.strip()]}

for tid in disc_sample:
    t = tasks[tid]
    print(f"==================== {tid} ====================")
    print("Problem:\n", t.get("problem_statement", "").strip()[:200])
    print("\nGold Patch:\n", t.get("patch", "").strip())
    print("\nTest Patch:\n", t.get("test_patch", "").strip()[:300])

