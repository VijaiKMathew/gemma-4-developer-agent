# Gemma 4 Developer Agent Context

The autonomous SWE-bench software engineering context, responsible for declarative localization, tool execution, and patch generation within strict compute budgets.

## Language

### Localization & AST Anchoring

**Scorer-Like Snapshot**:
A local offline replica of a SWE-bench task environment replicating the exact Kaggle test container filesystem and dependencies.
_Avoid_: Test repo, mock repo, testbed

**File@1 Localization**:
The proportion of issue tasks where the true patch target file is ranked as the single top localization candidate.
_Avoid_: File hit, file recall, hit rate

**SymFile@1 Localization**:
The AST symbol-level localization precision mapping an issue query directly to the enclosing target function or class.
_Avoid_: Symbol hit, AST match, function recall

**Footer Preservation**:
The invariant that tool output truncation must never truncate metadata summaries containing modified files or related tests.
_Avoid_: Footer guard, tail keep, truncation fix

### Execution & Budget Policies

**Lean-Fit Bundle**:
A declarative agent configuration strictly bounded to 5.0 minutes, 28 tool calls, and 80 turns per task to fit the 12-hour wall-clock budget.
_Avoid_: Fast bundle, light agent, quick mode

**Solvable Panel**:
The curated 21-task gold evaluation benchmark with verified ground-truth patches used for offline finalist promotion gates.
_Avoid_: Dev set, test set, validation subset

**Agent Patch**:
The unified diff emitted by the agent model resolving the stated issue without altering test suite configurations.
_Avoid_: Model output, PR diff, solution code
