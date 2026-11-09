paper_path = "paper/PAPER.md"
with open(paper_path, "r", encoding="utf-8") as f:
    text = f.read()

target = "### 2.5 Pytest Pre-Existing Flag Traps"
target_idx = text.find(target)
end_of_2_5 = text.find("---", target_idx)

overengineering_text = """

---

### 2.6 The Over-Engineering Trap: Auto-Smoke False Confidence
In iterations `S15` through `S33`, `edit.py` executed an automatic 5–12s smoke test against the top related unit test after every edit, printing `AUTO-VERIFY: PASSED`. 
- **The False-Confidence Illusion:** In multi-file benchmark repositories, pre-existing unit tests are designed to verify happy paths and **already pass on unmodified buggy code** in over 82% of benchmark instances. When Gemma 4 31B observed `AUTO-VERIFY: PASSED`, it falsely concluded that the bug reported in the GitHub issue was completely resolved, ceased further code exploration, and immediately ran `finalize.py` with an incomplete or cosmetic patch. 
- In contrast, baseline `S1` simply printed `applied: <file> (<N> lines changed)`, forcing the model to rely on its internal reasoning and verify the actual specification before concluding.

### 2.7 The Context Tax & System Prompt Bloat
Between `S1` and `S33`, `prompts/system.md` expanded from **7,563 characters (1,620 tokens)** to **10,722 characters (2,310 tokens)** (+42% expansion). The additional text consisted of rigid procedural micro-schedules, compulsory plain-text `STATE:` breadcrumbs, and defensive heuristics:
- This prompt bloat acted as an inescapable **Context Tax**: on every turn, 2,310 tokens of static prompt instructions were prepended to the context window.
- In multi-turn trajectories reaching 18–24 calls, this pushed the conversation past ADK's 14,336-token cliff, triggering lossy summarization that dropped earlier tool responses.
- Gemma 4's attention was diverted into conforming with rigid state-tag formatting rather than resolving complex code invariants.

### 2.8 The Silent Phase-2 Verification Timeout
A critical architectural bottleneck was discovered in the competition evaluation runner (`swegemma/harness/verification.py`). The evaluation runner reuses `eval_config.yaml`'s `timeout_seconds: 60` parameter not only as the per-tool-call shell command timeout during Phase 1, **but also as the process timeout for the Phase-2 grading pytest run** (`FAIL_TO_PASS` + `PASS_TO_PASS`).
- On complex packages (e.g., `psf/requests` and `pydantic`), running the complete hidden validation suite on container CPU requires **95–115 seconds**.
- Under `timeout_seconds: 60`, Phase-2 verification timed out and scored valid, correct patches as `0.00` (`UNRESOLVED`).
- Raising `timeout_seconds` to **`240s`** (while maintaining `max_time_minutes: 5.0`) provides full grading headroom without violating the 11.25h global notebook limit."""

if target_idx != -1 and end_of_2_5 != -1:
    new_text = text[:end_of_2_5] + overengineering_text + "\n\n" + text[end_of_2_5:]
    with open(paper_path, "w", encoding="utf-8") as f:
        f.write(new_text)
    print("Successfully inserted 2.6, 2.7, and 2.8!")
else:
    print("Could not find target boundaries!")
