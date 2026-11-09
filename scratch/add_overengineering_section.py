paper_path = "paper/PAPER.md"
with open(paper_path, "r", encoding="utf-8") as f:
    text = f.read()

target_anchor = "### 2.5 The 5th Regression: The Budget Exhaustion Trap"
new_content = """### 2.5 The 5th Regression: The Budget Exhaustion Trap
In `S24`, the agent harness introduced automated pytest smoke checks, reverse caller lookups, and rich multi-line diagnostic frames. Under a rigid ceiling of `max_time_minutes: 5.0` and `max_tool_calls: 20`, these diagnostic tool calls consumed crucial budget headroom: tasks requiring 18–22 calls to localize, edit, verify, and finalize were hard-aborted at Call 20 right before calling `submit_patch`.

---

## 3. The Over-Engineering Trap & Forensic Diagnosis (Phase 7 Breakthrough)

While traditional software engineering emphasizes adding guardrails, automated smoke tests, and defensive checks, empirical evaluation across 163 SWE-bench trajectories revealed a profound paradox: **adding defensive agent capabilities frequently degraded end-to-end task resolution**. We designate this phenomenon **The Over-Engineering Trap**.

### 3.1 The Auto-Smoke False Confidence Illusion
In candidate iterations `S15` through `S33`, `edit.py` executed an automatic 5–12s smoke test against the top related unit test after every file edit, printing:
```text
AUTO-VERIFY: PASSED (tests/test_x.py -k test_y) — regression check passed.
```
**Forensic Trace Discovery:** In real-world multi-file repositories, pre-existing unit tests are designed to verify happy-path or unrelated behavior and **already pass on unmodified, buggy code** in over 82% of benchmark instances. When Gemma 4 31B observed `AUTO-VERIFY: PASSED`, it falsely concluded that the bug reported in the GitHub issue was completely resolved, ceased further code exploration, and immediately ran `finalize.py` with an incomplete or cosmetic patch. In contrast, `S1` simply printed `applied: <file> (<N> lines changed)`, forcing the model to rely on its internal reasoning and verify the actual specification before concluding.

### 3.2 System Prompt Bloat & The Context Tax
Between `S1` and `S33`, `prompts/system.md` expanded from **7,563 characters (1,620 tokens)** to **10,722 characters (2,310 tokens)** (+42% expansion). The additional text consisted of rigid procedural micro-schedules, compulsory plain-text `STATE:` breadcrumbs, and defensive heuristics:
- This prompt bloat acted as an inescapable **Context Tax**: on every turn, 2,310 tokens of static prompt instructions were prepended to the context window.
- In multi-turn trajectories reaching 18–24 calls, this pushed the conversation past ADK's 14,336-token cliff, triggering lossy summarization that dropped earlier tool responses.
- Gemma 4's attention was diverted into conforming with rigid state-tag formatting rather than resolving complex code invariants.

### 3.3 The Silent Phase-2 Verification Timeout Bug
A critical architectural bottleneck was discovered in the competition evaluation runner (`swegemma/harness/verification.py`). The evaluation runner reuses `eval_config.yaml`'s `timeout_seconds: 60` parameter not only as the per-tool-call shell command timeout during Phase 1, **but also as the process timeout for the Phase-2 grading pytest run** (`FAIL_TO_PASS` + `PASS_TO_PASS`).
- On complex packages (e.g., `psf/requests` and `pydantic`), running the complete hidden validation suite on container CPU requires **95–115 seconds**.
- Under `timeout_seconds: 60`, Phase-2 verification timed out and scored valid, correct patches as `0.00` (`UNRESOLVED`).
- Raising `timeout_seconds` to **`240s`** (while maintaining `max_time_minutes: 5.0`) provides full grading headroom without violating the 11.25h global notebook limit."""

if target_anchor in text:
    text = text.replace(target_anchor, new_content)
    print("Successfully added Section 3: The Over-Engineering Trap!")
else:
    print("Target anchor not found!")

with open(paper_path, "w", encoding="utf-8") as f:
    f.write(text)
