import json, re
from pathlib import Path

log_dir = Path("results/kaggle_eval_S49/agent_eval/results/logs")
logs = sorted(log_dir.glob("*.log"))

print(f"{'Task ID':<16} | {'Resolved':<9} | {'Total Time':<10} | {'Total Calls':<11} | {'First Edit Call':<15} | {'First Edit Time':<15}")
print("-" * 85)

for lp in logs:
    tid = lp.stem
    content = lp.read_text(errors="replace")
    resolved = "RESOLVED" in content or "resolved: True" in content
    
    # Extract total time from last line
    time_matches = re.findall(r"\[\s*([\d\.]+)s\]", content)
    total_time = float(time_matches[-1]) if time_matches else 0.0
    
    # Count tool calls
    calls = re.findall(r"(\[   ?\d+\.\ds\] (?:🤖|🔧|📖|✅) (?:run_command|read_file|run_skill_script|submit_patch))", content)
    n_calls = len(calls)
    
    # Find first edit call
    edit_match = re.search(r"\[\s*([\d\.]+)s\] [^\n]*edit\.py", content)
    if edit_match:
        edit_time = float(edit_match.group(1))
        # Find which call number this was
        preceding_calls = [c for c in calls if float(re.search(r"\[\s*([\d\.]+)s\]", c).group(1)) <= edit_time]
        first_edit_call = len(preceding_calls)
        first_edit_str = f"Call {first_edit_call}"
        first_time_str = f"{edit_time:.1f}s"
    else:
        first_edit_str = "NO EDIT"
        first_time_str = "N/A"
        
    print(f"{tid:<16} | {str(resolved):<9} | {total_time:<10.1f} | {n_calls:<11} | {first_edit_str:<15} | {first_time_str:<15}")

