import sys, os
from pathlib import Path

# Add submission/skills/swe/scripts to sys.path
sys.path.insert(0, str(Path("submission/skills/swe/scripts").resolve()))
import localize

test_queries = [
    ("psf/requests", "Fix `_encode_files` detection for `__getattr__`-based file wrappers"),
    ("Textualize/rich", "proxy isatty Fixes https://github.com/Textualize/rich/issues/4041"),
    ("Textualize/rich", "Inline table code Fixes https://github.com/Textualize/rich/issues/4038"),
    ("Textualize/rich", "Fixed exception in append_tokens"),
    ("Textualize/rich", "preserve newlines Fixes https://github.com/Textualize/rich/issues/3577"),
    ("Textualize/rich", "Segment.split_cells fix Fixes https://github.com/Textualize/textual/issues/5090"),
]

for repo, q in test_queries:
    print(f"\n==================== [{repo}] Query: {q} ====================")
    # Check if local repo clone or data repo exists
    repo_name = repo.split("/")[-1]
    # Check if repo exists in data/repos or similar
    possible_roots = [
        Path(f"data/repos/{repo_name}"),
        Path(f"data/{repo_name}"),
        Path(f"/workspace"),
    ]
    root = None
    for pr in possible_roots:
        if pr.exists():
            root = str(pr)
            break
    print(f"Target root: {root}")
