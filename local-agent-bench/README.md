# local-agent-bench

![Banner](banner.png)

A tiny harness that tests small local models on real agent tasks, and logs what the **harness** had to fix along the way.

The thesis comes from the community, not from us:

- r/selfhosted tested seven agents on a Qwen3.5-4B: all seven finished the tasks, and the conclusion was that "the bottleneck at this difficulty level isn't the model - it's the harness around it" ([thread](https://www.reddit.com/r/selfhosted/comments/1xb6hmh/top_10_ai_agents_for_small_local_llms_in_2026/)).
- Web Dev Simplified's local agentic coding workflow (1.5M+ views) drew the pushback: "If you are using a small parameter local model, you have to drastically scope down what you ask it to do" ([video](https://www.youtube.com/watch?v=UngVdAsQEiU)).

So this repo measures two things per task: did the model ship working code, and how many harness repairs (retry loops, code extraction, environment fixes) were needed to make it work.

## Hardware context

Built for a mixed setup: a GH200 workstation for bigger models, and a homelab of a few 3090s for smaller ones. Any OpenAI-compatible endpoint works, so a strata engine, a custom engine, llama.cpp server, Ollama or LM Studio all plug in the same way.

## Quick start

```bash
# No GPU needed - verifies the whole pipeline with scripted answers:
python bench.py --task tasks/todo-cli.json --mock

# Against a local server (Ollama, llama.cpp, LM Studio, or a custom engine):
python bench.py --task tasks/todo-cli.json --endpoint http://localhost:11434/v1 --model qwen2.5-coder:7b

# All tasks, one report:
python bench.py --tasks tasks/ --out report.md
```

## The tasks

| Task | What the model must do | Pass check |
|---|---|---|
| `todo-cli` | Write a Python CLI that adds and lists todos in a file | CLI runs and `list` shows the added item |
| `port-scan` | Write a scanner for a fixed port list | One valid `PORT open`/`PORT closed` line per port |
| `doc-answer` | Answer three questions from a small document | Each answer cites the right section |

## What gets logged

Each run records: attempts, wall time per attempt, the model's raw output length, which harness repairs fired (retry after bad output, code extraction fallback, env fixes), and the final pass/fail. That log is the publishable artifact: it is the "what the harness had to fix" table.

## Status

v0.1 - three tasks, mock mode verified, live mode ready for any OpenAI-compatible endpoint. Post drafts for the launch live in `posts/`.

## Sources from the research window (Dec 2-9, 2026)

- [r/selfhosted small-local-LLM agent test](https://www.reddit.com/r/selfhosted/comments/1xb6hmh/top_10_ai_agents_for_small_local_llms_in_2026/)
- [r/ollama JS/TS 30-day local roadmap](https://www.reddit.com/r/ollama/comments/1yfz58o/got_tired_of_ai_tutorials_that_need_python_and/)
- [r/OpenSourceAI Synaplan](https://www.reddit.com/r/OpenSourceAI/comments/1yfvrgh/synaplan_explained_ai_answers_from_your_own/)
- [Web Dev Simplified local agentic coding guide](https://www.youtube.com/watch?v=UngVdAsQEiU)