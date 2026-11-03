"""Fast local agent evaluation against an OpenAI-compatible MLX server.

This is a filtering loop, not the scorer. It mirrors the four-tool contract, the
budget, and the patch hygiene, then grades the resulting diff with ``harness.grade``.
Finalist decisions must be confirmed on the 4xL4 Kaggle kernel.

Example:
    vllm-mlx serve mlx-community/gemma-4-12B-it-4bit --port 8000 \
        --enable-auto-tool-choice --tool-call-parser gemma4 --reasoning-parser gemma4
    uv run python -m harness.mlx_eval --panel discriminating --n 5 --model gemma-4-12B-it-4bit
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from harness import grade
from harness import panel as panel_mod

ROOT = Path(__file__).resolve().parent.parent
SKILL_SCRIPTS = ROOT / "submission" / "skills" / "swe" / "scripts"
SNAPSHOTS = ROOT / "data" / "snapshots"
DEFAULT_MODEL = "mlx-community/gemma-4-12B-it-4bit"

TOOLS = [
    {"type": "function", "function": {"name": "run_command", "description": "Run a shell command inside /workspace.", "parameters": {"type": "object", "properties": {"command": {"type": "string"}}, "required": ["command"]}}},
    {"type": "function", "function": {"name": "read_file", "description": "Read a file with 1-indexed inclusive line slicing (max 150 lines).", "parameters": {"type": "object", "properties": {"filepath": {"type": "string"}, "start_line": {"type": "integer"}, "end_line": {"type": "integer"}}, "required": ["filepath"]}}},
    {"type": "function", "function": {"name": "edit_file", "description": "Replace a unique old_string with new_string in an existing file.", "parameters": {"type": "object", "properties": {"filepath": {"type": "string"}, "old_string": {"type": "string"}, "new_string": {"type": "string"}, "allow_multiple": {"type": "boolean"}}, "required": ["filepath", "old_string", "new_string"]}}},
    {"type": "function", "function": {"name": "write_file", "description": "Create or overwrite a file.", "parameters": {"type": "object", "properties": {"filepath": {"type": "string"}, "content": {"type": "string"}}, "required": ["filepath", "content"]}}},
    {"type": "function", "function": {"name": "get_status", "description": "Return budget consumption and patch status.", "parameters": {"type": "object", "properties": {}}}},
    {"type": "function", "function": {"name": "submit_patch", "description": "Capture the current git diff and end the session.", "parameters": {"type": "object", "properties": {}}}},
    {"type": "function", "function": {"name": "run_skill_script", "description": "Run a script from the swe skill: file_path scripts/localize.py with args {'query': ...} or scripts/finalize.py.", "parameters": {"type": "object", "properties": {"skill_name": {"type": "string"}, "file_path": {"type": "string"}, "args": {"type": "object"}}, "required": ["skill_name", "file_path"]}}},
]


class Workspace:
    def __init__(self, root: Path, budget: dict):
        self.root = root
        self.budget = budget
        self.calls = 0
        self.turns = 0
        self.patch = ""
        self.submitted = False
        self.start = time.time()
        self.seen: set[tuple[str, str]] = set()

    def tool(self, name: str, args: dict) -> str:
        if name in {"run_command", "read_file", "run_skill_script"}:
            self.calls += 1
            key = (name, json.dumps(args, sort_keys=True))
            if key in self.seen:
                return json.dumps({"status": "error", "error_type": "DuplicateAction", "error_message": "Identical call already made. Do not repeat it; edit the most likely source file now, then submit_patch."})
            self.seen.add(key)
        if name == "run_command":
            return self._run_command(args.get("command", ""))
        if name == "read_file":
            return self._read_file(args.get("filepath", ""), args.get("start_line"), args.get("end_line"))
        if name == "edit_file":
            self.calls += 1
            return self._edit_file(args.get("filepath", ""), args.get("old_string", ""), args.get("new_string", ""), bool(args.get("allow_multiple", False)))
        if name == "write_file":
            self.calls += 1
            return self._write_file(args.get("filepath", ""), args.get("content", ""))
        if name == "get_status":
            return json.dumps({"status": "ok", "tool_calls_used": self.calls, "max_tool_calls": self.budget["max_tool_calls"], "time_seconds_remaining": max(0, self.budget["max_time_minutes"] * 60 - (time.time() - self.start)), "patch_submitted": self.submitted, "patch_size": len(self.patch)})
        if name == "submit_patch":
            self.patch = grade.capture_patch(self.root)
            self.submitted = True
            return json.dumps({"status": "ok", "patch_size": len(self.patch), "files_changed": len(grade.diff_paths(self.patch))})
        if name == "run_skill_script":
            return self._run_skill(args.get("skill_name", ""), args.get("file_path", ""), args.get("args") or {})
        return json.dumps({"status": "error", "error_type": "UnknownTool", "error_message": name})

    def _edit_file(self, filepath: str, old: str, new: str, allow_multiple: bool = False) -> str:
        filepath = filepath.replace(str(self.root) + "/", "").replace("/workspace/", "")
        p = (self.root / filepath.lstrip("/")).resolve()
        if self.root not in p.parents or not p.is_file():
            return json.dumps({"status": "error", "error_type": "FileEditError", "error_message": "missing file"})
        text = p.read_text(encoding="utf-8", errors="replace")
        count = text.count(old)
        if count == 0:
            return json.dumps({"status": "error", "error_type": "FileEditError", "error_message": "old_string not found"})
        if count > 1 and not allow_multiple:
            return json.dumps({"status": "error", "error_type": "FileEditError", "error_message": f"old_string is not unique ({count})"})
        p.write_text(text.replace(old, new, 1 if not allow_multiple else -1), encoding="utf-8")
        return json.dumps({"status": "ok", "filepath": filepath, "occurrences": count, "strategy": "exact"})

    def _write_file(self, filepath: str, content: str) -> str:
        filepath = filepath.replace(str(self.root) + "/", "").replace("/workspace/", "")
        p = (self.root / filepath.lstrip("/")).resolve()
        if self.root not in p.parents:
            return json.dumps({"status": "error", "error_type": "ValidationError", "error_message": "path escapes workspace"})
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        return json.dumps({"status": "ok", "filepath": filepath, "size": len(content)})

    def _run_command(self, command: str) -> str:
        command = command.replace("/workspace", str(self.root))
        try:
            r = subprocess.run(["/bin/bash", "-c", command], cwd=self.root, capture_output=True, text=True, timeout=min(self.budget["timeout_seconds"], max(5, int(self.budget["max_time_minutes"] * 60 - (time.time() - self.start)))), check=False)
        except subprocess.TimeoutExpired:
            return json.dumps({"status": "error", "error_type": "TimeoutExceeded", "error_message": "command timed out"})
        out = (r.stdout or "")[:5000]
        err = (r.stderr or "")[:5000]
        if r.returncode == 0:
            return json.dumps({"status": "ok", "stdout": out, "stderr": err, "exit_code": 0})
        return json.dumps({"status": "error", "error_type": "CommandError", "error_message": err[-1000:] or out[-1000:], "details": {"stdout": out, "stderr": err, "exit_code": r.returncode}})

    def _read_file(self, filepath: str, start_line=None, end_line=None) -> str:
        filepath = filepath.replace(str(self.root) + "/", "").replace("/workspace/", "")
        p = (self.root / filepath.lstrip("/")).resolve()
        if self.root not in p.parents and p != self.root:
            return json.dumps({"status": "error", "error_type": "ValidationError", "error_message": "path escapes workspace"})
        if not p.is_file():
            return json.dumps({"status": "error", "error_type": "FileNotFound", "error_message": filepath})
        lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
        s = max(1, int(start_line or 1))
        e = min(len(lines), int(end_line or s + 39), s + 39)
        chunk = "\n".join(lines[s - 1 : e])
        if len(chunk) > 10000:
            chunk = chunk[:10000]
        return json.dumps({"status": "ok", "filepath": filepath, "content": chunk, "start_line": s, "end_line": e, "total_lines": len(lines), "is_truncated": e < len(lines) or len(chunk) >= 10000})

    def _run_skill(self, skill_name: str, file_path: str, args: dict) -> str:
        if skill_name != "swe":
            return json.dumps({"status": "error", "error_type": "UnknownSkill", "error_message": skill_name})
        script = (self.root / ".git" / "swe" / Path(file_path).name).resolve()
        if not script.is_file():
            return json.dumps({"status": "error", "error_type": "FileNotFound", "error_message": file_path})
        cmd = [sys.executable, str(script), "--root", str(self.root)]
        for k, v in args.items():
            if isinstance(v, dict):
                v = json.dumps(v)
            cmd += [f"--{k}", str(v)]
        r = subprocess.run(cmd, cwd=self.root, capture_output=True, text=True, timeout=self.budget["timeout_seconds"], check=False)
        out = ((r.stdout or "") + (r.stderr or ""))[:5000]
        if r.returncode == 0:
            return json.dumps({"status": "ok", "stdout": out, "exit_code": 0})
        return json.dumps({"status": "error", "error_type": "CommandError", "error_message": out[-1000:], "details": {"stdout": out, "exit_code": r.returncode}})


def tree(root: Path) -> str:
    lines = []
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root)
        if any(x.startswith(".") or x in {"__pycache__", "node_modules"} for x in rel.parts):
            continue
        if len(rel.parts) > 3 or not p.is_file():
            continue
        lines.append(rel.as_posix())
        if len(lines) >= 200:
            break
    return "\n".join(lines)


def prelocalize(workspace: Path, task: dict) -> str:
    script = workspace / ".git" / "swe" / "localize.py"
    if not script.is_file():
        return ""
    query = " ".join((task.get("problem_statement") or "").split())[:800]
    try:
        r = subprocess.run([sys.executable, str(script), "--query", query, "--root", str(workspace), "--k", "25"], cwd=workspace, capture_output=True, text=True, timeout=60, check=False)
        return ((r.stdout or "") + (r.stderr or ""))[:4000]
    except Exception as e:  # noqa: BLE001 - localizer is best-effort; report failure inline instead of aborting the eval
        return f"localizer failed: {type(e).__name__}: {e}"


def initial_prompt(task: dict, budget: dict, workspace: Path, localized: str = "") -> str:
    hints = (task.get("hints_text") or "").strip()
    hint_block = f"\n## Hints:\n{hints}\n" if hints else ""
    return f"""You are evaluating a software engineering task for repository {task.get('repo')}.

Problem Statement:
{task.get('problem_statement','')}
{hint_block}
## Task Budget (the session ends when any budget is exhausted)
- Time allowance: {budget['max_time_minutes']} minutes
- Tool calls allowance: {budget['max_tool_calls']} calls
- Max turns: {budget['max_turns']}

## Execution Environment Rules
- Single command timeout: {budget['timeout_seconds']} seconds
- Command output limit: 5000 characters
- File view limit: 150 lines per read_file call
- Work strictly under the workspace. Never modify test files or test configuration.
- Verify with one targeted test, then call submit_patch with a non-empty source patch.

## Localizer Output (ranked candidate symbols; you are the re-ranker)
{localized}

## Workspace Layout
{tree(workspace)}
"""


def parse_text_calls(content: str) -> list[dict]:
    """Fallback for local models that emit XML/JSON tool calls as text."""
    calls: list[dict] = []
    for m in re.finditer(r"<(run_command|read_file|get_status|submit_patch|run_skill_script)>\s*(\{.*?\})\s*</\1>", content, re.DOTALL):
        calls.append({"id": f"text_{len(calls)}", "function": {"name": m.group(1), "arguments": m.group(2)}})
    if calls:
        return calls
    for m in re.finditer(r"```(?:json)?\s*(\{.*?\})\s*```", content, re.DOTALL):
        try:
            obj = json.loads(m.group(1))
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict) and "name" in obj:
            calls.append({"id": f"text_{len(calls)}", "function": {"name": obj["name"], "arguments": json.dumps(obj.get("arguments", obj.get("parameters", {})))}})
    return calls


def chat(url: str, model: str, messages: list[dict], budget: dict, timeout: int = 900, max_tokens: int = 2048) -> dict:
    body = {
        "model": model,
        "messages": messages,
        "tools": TOOLS,
        "tool_choice": "auto",
        "temperature": 0.2,
        "top_p": 0.95,
        "max_tokens": max_tokens,
    }
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json", "Authorization": "Bearer EMPTY"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def run_task(task: dict, bundle: Path, model: str, url: str, workroot: Path, grade_it: bool = True, full_prompt: bool = False, max_tokens: int = 4096) -> dict:
    import yaml

    cfg = yaml.safe_load((bundle / "eval_config.yaml").read_text())["evaluation"]
    budget = {
        "max_time_minutes": float(cfg.get("max_time_minutes", 5)),
        "max_tool_calls": int(cfg.get("max_tool_calls", 20)),
        "max_turns": int(cfg.get("max_turns", 60)),
        "timeout_seconds": int(cfg.get("timeout_seconds", 60)),
    }
    task_dir = workroot / task["instance_id"]
    workspace = grade.extract_snapshot(task["instance_id"], task_dir / "workspace")
    grade.prepare_baseline(workspace)
    skill_dir = workspace / ".git" / "swe"
    skill_dir.mkdir(parents=True, exist_ok=True)
    for name in ("localize.py", "edit.py", "finalize.py"):
        shutil.copy2(SKILL_SCRIPTS / name, skill_dir / name)
    if full_prompt:
        system = (bundle / "prompts" / "system.md").read_text(encoding="utf-8")
    else:
        system = ("You are an autonomous software engineer. Use run_command, read_file, run_skill_script, get_status and submit_patch. "
                  "Make the smallest correct source edit. Never modify tests or test configuration. "
                  "Never repeat an identical tool call. After reading one candidate, edit it immediately. "
                  "Call submit_patch once with a non-empty source patch.")
    localized = prelocalize(workspace, task)
    messages: list[dict[str, Any]] = [{"role": "system", "content": system}, {"role": "user", "content": initial_prompt(task, budget, workspace, localized)}]
    ws = Workspace(workspace, budget)
    t0 = time.time()
    errors: list[str] = []
    while ws.turns < budget["max_turns"] and ws.calls < budget["max_tool_calls"] and (time.time() - t0) < budget["max_time_minutes"] * 60:
        ws.turns += 1
        try:
            resp = chat(url, model, messages, budget, max_tokens=max_tokens)
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError) as e:
            errors.append(f"transport: {type(e).__name__}: {e}")
            break
        msg = resp.get("choices", [{}])[0].get("message", {})
        calls = msg.get("tool_calls") or []
        content = (msg.get("content") or "").strip()
        if not calls:
            calls = parse_text_calls(content)
        if not calls:
            if ws.submitted:
                break
            # The recorded regime is 8192 output / 4096 thinking: below ~2k output tokens
            # the template floods on repeated <|channel>thought markers until the cap.
            if content.count("<|channel>") > 5:
                errors.append("thought-flood: repeated <|channel>thought markers without a tool call (max_tokens too small or reasoning parser off)")
                break
            # Nudge once, then end.
            if ws.turns >= 4:
                break
            messages.append({"role": "assistant", "content": content})
            messages.append({"role": "user", "content": "Emit a tool call now. Read the best localizer candidate, edit it, then call submit_patch."})
            continue
        messages.append({"role": "assistant", "content": msg.get("content") or "", "tool_calls": calls})
        for call in calls:
            fn = call.get("function", {})
            name = fn.get("name", "")
            try:
                args = json.loads(fn.get("arguments") or "{}")
            except json.JSONDecodeError:
                args = {}
            result = ws.tool(name, args)
            messages.append({"role": "tool", "tool_call_id": call.get("id", name), "content": result})
            if ws.submitted:
                break
        if ws.submitted:
            break
    if not ws.submitted:
        ws.patch = grade.capture_patch(workspace)
    elapsed = round(time.time() - t0, 1)
    outcome = {"id": task["instance_id"], "repo": task.get("repo"), "calls": ws.calls, "turns": ws.turns, "elapsed_s": elapsed, "patch_chars": len(ws.patch), "files_changed": len(grade.diff_paths(ws.patch)), "submitted": ws.submitted, "errors": errors, "patch": ws.patch}
    if grade_it:
        try:
            g = grade.grade(task, ws.patch, workroot / "grade", snapshots=SNAPSHOTS)
            outcome.update({"resolved": g.resolved, "test_exit": g.exit_code, "test_error": g.error, "test_output": g.output[-2000:]})
        except Exception as e:  # noqa: BLE001 - missing test deps must not lose the recorded agent result
            outcome.update({"resolved": False, "test_error": f"grade exception: {type(e).__name__}: {e}"})
    (task_dir / "messages.json").write_text(json.dumps(messages, indent=1), encoding="utf-8")
    (task_dir / "result.json").write_text(json.dumps(outcome, indent=1), encoding="utf-8")
    (task_dir / "patch.diff").write_text(ws.patch, encoding="utf-8")
    return outcome


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--panel", default="discriminating")
    ap.add_argument("--n", type=int, default=3)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--tasks", nargs="+")
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--url", default="http://127.0.0.1:8000/v1/chat/completions")
    ap.add_argument("--bundle", type=Path, default=ROOT / "submission")
    ap.add_argument("--out", type=Path, default=ROOT / "build" / "mlx_eval")
    ap.add_argument("--no-grade", action="store_true")
    ap.add_argument("--full-prompt", action="store_true")
    ap.add_argument("--max-tokens", type=int, default=8192)
    a = ap.parse_args(argv)
    ids = a.tasks or panel_mod.select(a.panel, n=a.n, seed=a.seed)
    tasks = panel_mod.load_tasks()
    missing = [i for i in ids if i not in tasks]
    if missing:
        raise SystemExit(f"unknown task ids: {missing}")
    if not all((SNAPSHOTS / f"{i}.tgz").exists() for i in ids):
        need = [i for i in ids if not (SNAPSHOTS / f"{i}.tgz").exists()]
        raise SystemExit(f"missing snapshots: {need}\nrun: uv run python -m harness.fetch_data --snapshots {' '.join(need)}")
    a.out.mkdir(parents=True, exist_ok=True)
    rows = []
    for i, tid in enumerate(ids, 1):
        r = run_task(tasks[tid], a.bundle, a.model, a.url, a.out, grade_it=not a.no_grade, full_prompt=a.full_prompt, max_tokens=a.max_tokens)
        rows.append(r)
        print(f"[{i}/{len(ids)}] {tid} resolved={r.get('resolved')} patch={r['patch_chars']} calls={r['calls']} turns={r['turns']} t={r['elapsed_s']}s", flush=True)
    summary = {"model": a.model, "panel": a.panel, "n": len(rows), "resolved": sum(bool(r.get("resolved")) for r in rows), "mean_elapsed_s": round(sum(r["elapsed_s"] for r in rows) / max(1, len(rows)), 1), "tasks": ids}
    (a.out / "summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print(json.dumps(summary, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
