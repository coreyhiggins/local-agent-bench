# Post drafts

Two drafts for launching the repo, written from the Dec 2-9, 2026 research window. Adjust, then post.

## Hacker News (Show HN)

> **Show HN: local-agent-bench - small local models on real tasks, measuring the harness**
>
> Everyone keeps asking what local models can actually do with agents. I stopped arguing and built a tiny bench: three fixed tasks (a CLI, a port scanner, cited document answers), run against any local OpenAI-compatible endpoint (Ollama, llama.cpp, LM Studio, custom engines), that logs what the *harness* had to fix - retries after bad output, code extraction fallbacks, env repairs.
>
> The premise is from r/selfhosted's test of seven agents on a Qwen3.5-4B: the models all finished, "the bottleneck isn't the model - it's the harness around it". This repo makes that bottleneck measurable per model.
>
> Hardware it runs on: a GH200 box and a homelab of a few 3090s (kept vague on purpose). Mock mode ships so you can verify the pipeline with no GPU.

## X / Reddit (short post)

> Small local models are the story this winter: Tencent's HiMaMath thread on HN (977 points), Web Dev Simplified's local agentic coding guide passing 1.5M views, and a college student on r/ollama getting a 4B model to write working programs.
>
> So I built local-agent-bench: three fixed agent tasks, any local endpoint, and a log of what the harness had to fix. Because r/selfhosted already proved the bottleneck is the harness, not the model. Repo in the first reply.

## Notes

- Keep the hardware line vague if wanted ("GH200 + a few 3090s" is the current phrasing; drop the homelab detail entirely for a stricter post).
- Post the live report.md once a real run exists; that table is the artifact, not marketing.