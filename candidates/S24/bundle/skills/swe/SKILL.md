---
name: swe
description: Fast issue localization (ranked symbols with file:line ranges, 1-hop call boost, signatures and related tests), a 5-tier SEARCH/REPLACE file editor driven from run_command, and patch hygiene before submit_patch.
---
# swe skill

Run the scripts directly with run_skill_script or run_command; loading this file is not needed. Always precede
every tool call with a one-line `STATE: <phase> | <file:lines> | <note>` breadcrumb in plain text.

## scripts/localize.py: where to edit
run_skill_script with skill_name swe, file_path scripts/localize.py and args {"query": "one line: identifiers,
file paths, function or class names, options, config keys, quoted error text, a few distinctive words"}.

Output: mode (anchored = names in the query resolved to symbols + 1-hop callees; lexical = ranking by word overlap),
the top symbols as path:first-last, symbol name, signature and docstring, the files they live in, literal matches of
quoted text, and related test files. Re-rank the list using the issue, then read_file only the best one to three
line ranges. Optional: args {"query": "...", "k": 30} for a longer list. It also installs both
`/workspace/.git/swe/edit.py` and `/workspace/.git/swe/finalize.py`.

## the editor: how to change files
Call run_command with the code in a quoted heredoc, each marker on its own line:

python3 /workspace/.git/swe/edit.py path/to/module.py <<'EOF'
<<<<<<< SEARCH
exact current lines, copied from read_file
=======
replacement lines
>>>>>>> REPLACE
EOF

Several blocks for the same file may follow each other in one call; they apply in order, all or nothing. Other
forms: python3 /workspace/.git/swe/edit.py path/to/module.py 120-125 followed by the same heredoc holding only the new lines
replaces lines 120 to 125 (120-119 inserts before line 120); a path that does not exist yet creates that file
with the heredoc as its content. A SEARCH that is missing or not unique, or a result that would not compile,
changes nothing and prints the closest lines with their numbers. Applied edits print the new region.

## scripts/finalize.py: before submit_patch
Run `python3 /workspace/.git/swe/finalize.py` via `run_command` (or call `run_skill_script` with `skill_name: swe` and
`file_path: scripts/finalize.py`).

Reverts edits to tests and test configuration, deletes scratch files left in the workspace, normalizes trailing
newlines, compiles and imports every changed Python file, and prints the diff stat. Fix any reported syntax or import
error, then call submit_patch.
