# Gemma 4 Developer Agent & Staff AI Systems Resources

## Knowledge

- [Paper: _SWE-bench: Can Language Models Resolve Real-World GitHub Issues?_ by Jimenez et al. (ICLR 2024)](https://arxiv.org/abs/2310.06770)
  Foundational benchmark for autonomous coding agents. Use for: understanding test patch mechanics, FAIL_TO_PASS vs PASS_TO_PASS test isolation, and baseline pass rates.
- [Paper: _ReAct: Synergizing Reasoning and Acting in Language Models_ by Yao et al. (ICLR 2023)](https://arxiv.org/abs/2210.03629)
  Core autonomous agent loop specification. Use for: comparing pure ReAct against phase-gated execution and explaining why unconstrained ReAct loops hit tool call deadlocks.
- [Paper: _Reflexion: Language Agents with Verbal Reinforcement Learning_ by Shinn et al. (NeurIPS 2023)](https://arxiv.org/abs/2303.11366)
  Self-reflection and epistemic error-correction in LLMs. Use for: structuring the agent's failure-frame diagnosis in `edit.py` and syntax re-try loops.
- [Paper: _Efficient Memory Management for Large Language Model Serving with PagedAttention_ by Kwon et al. (SOSP 2023)](https://arxiv.org/abs/2309.06180)
  The core architecture of vLLM. Use for: explaining KV-cache memory budgeting, Tensor Parallelism (TP=4) across 4× Nvidia L4s, and why long agent contexts trigger quadratic memory spikes.
- [Google Gemma 4 Technical Report & Model Card](https://ai.google.dev/gemma)
  Architecture and tokenizer details of Gemma 4 (31B Dense and E4B/E2B MoE/Dense architectures). Use for: Int4 QAT quantization mechanics, RoPE positional scaling, and function calling constraints.
- [Python Abstract Syntax Trees (`ast` standard library documentation)](https://docs.python.org/3/library/ast.html)
  Official specification of Python AST grammar and visitors. Use for: defending `localize.py` and `finalize.py` AST verification over regex/search-and-replace.
- [Google Agent Development Kit (ADK) 1.36 Specification](https://cloud.google.com/vertex-ai/docs/agent-builder)
  Declarative runtime contract for multi-turn tool calling and context compaction. Use for: analyzing the 14,336-token compaction cliff and why tool outputs must be capped at 3,800 characters.

## Wisdom (Communities)

- [Kaggle Competition Discussion: Gemma 4 Developer Agent](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion)
  Primary arena for competitor insights, runtime quirks, and 4xL4 GPU kernel constraints. Use for: competitor telemetry and leaderboard calibration.
- [r/LocalLLaMA & r/MachineLearning](https://reddit.com/r/LocalLLaMA)
  High-signal open-source LLM inference community. Use for: QAT w4a16 quantization kernels, vLLM optimizations, and low-latency agent architectures.
- [SWE-bench Official Discord / GitHub Discussions](https://github.com/princeton-nlp/SWE-bench)
  Community of SWE-bench contributors, evaluation harness designers, and leading agent researchers. Use for: debugging evaluation harness edge cases.
