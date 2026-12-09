#!/usr/bin/env python3
"""local-agent-bench: run small local models against fixed agent tasks and log what the harness had to fix.

No dependencies. Works against any OpenAI-compatible /v1/chat/completions endpoint (Ollama, llama.cpp server,
LM Studio, strata/custom engines) and in a --mock mode for verifying the pipeline without a GPU.

Usage:
  python bench.py --task tasks/todo-cli.json --mock
  python bench.py --task tasks/todo-cli.json --endpoint http://localhost:11434/v1 --model qwen2.5-coder:7b
  python bench.py --tasks tasks/ --out report.md
"""
import argparse
import json
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

MAX_ATTEMPTS = 3


def load_task(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def extract_code(text):
    """Harness repair 1: pull the python block out of the reply. Small models wrap or ramble."""
    blocks = re.findall(r"```(?:python)?\s*\n(.*?)```", text, flags=re.DOTALL)
    if blocks:
        return max(blocks, key=len).strip()
    if "def " in text or "import " in text or "print(" in text:
        return text.strip()
    return None


def call_endpoint(endpoint, model, prompt):
    url = endpoint.rstrip("/") + "/chat/completions"
    body = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.2,
    }).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=180) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["choices"][0]["message"]["content"]


def mock_answers(task, attempt):
    """Scripted answers so the pipeline is testable with no GPU. Attempts escalate: bad prose, then bare code."""
    name = task["name"]
    if name == "todo-cli":
        code = (
            "import sys, pathlib\n"
            "cmd = sys.argv[1] if len(sys.argv) > 1 else 'list'\n"
            "f = pathlib.Path('todos.txt')\n"
            "if cmd == 'add':\n"
            "    f.parent.mkdir(parents=True, exist_ok=True)\n"
            "    with f.open('a', encoding='utf-8') as fh:\n"
            "        fh.write(sys.argv[2] + '\\n')\n"
            "else:\n"
            "    if f.exists():\n"
            "        print(f.read_text(encoding='utf-8'))\n"
        )
        if attempt == 1:
            return "Sure! A todo CLI could be written with pathlib. Here are some ideas you might try."
        return "```python\n" + code + "\n```"
    if name == "port-scan":
        code = (
            "import sys, socket\n"
            "for p in sys.argv[1:]:\n"
            "    port = int(p)\n"
            "    s = socket.socket()\n"
            "    s.settimeout(0.5)\n"
            "    ok = s.connect_ex(('127.0.0.1', port)) == 0\n"
            "    s.close()\n"
            "    print(f'{port} ' + ('open' if ok else 'closed'))\n"
        )
        return "```python\n" + code + "\n```"
    if name == "doc-answer":
        return "[SETUP] pip install local-agent-bench\n[TASKS] todo-cli, port-scan, doc-answer\n[REPORTS] bench.py --tasks tasks/ --out report.md"
    raise SystemExit(f"no mock answers for task {name!r}")


def check_result(task, run_dir):
    spec = task["check"]
    run = task.get("run") or spec.get("run") or []
    if run:
        proc = subprocess.run(run, cwd=run_dir, capture_output=True, text=True, timeout=60)
        out = proc.stdout
        after = spec.get("after")
        if after:
            out += subprocess.run(after, cwd=run_dir, capture_output=True, text=True, timeout=60).stdout
    else:
        out = (run_dir / "answer.txt").read_text(encoding="utf-8") if (run_dir / "answer.txt").exists() else ""
    kind = spec["kind"]
    if kind == "stdout-contains":
        return all(e in out for e in spec["expect"]), out
    if kind == "stdout-exact-lines":
        got = [ln.strip() for ln in out.strip().splitlines() if ln.strip()]
        return got == spec["expect"], out
    if kind == "stdout-lines-regex":
        got = [ln.strip() for ln in out.strip().splitlines() if ln.strip()]
        if len(got) != len(spec["expect"]):
            return False, out
        for line, pattern in zip(got, spec["expect"]):
            if not re.fullmatch(pattern, line):
                return False, out
        return True, out
    return False, out


def run_task(task, endpoint, model, mock, work_root):
    repairs = []
    run_dir = work_root / task["name"]
    run_dir.mkdir(parents=True, exist_ok=True)
    started = time.time()
    last_output = ""
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            reply = mock_answers(task, attempt) if mock else call_endpoint(endpoint, model, task["prompt"])
        except Exception as exc:
            repairs.append(f"endpoint error on attempt {attempt}: {exc}")
            continue
        last_output = reply
        (run_dir / "answer.txt").write_text(reply, encoding="utf-8")
        if not task.get("run"):
            ok, out = check_result(task, run_dir)
            elapsed = time.time() - started
            return {"task": task["name"], "pass": ok, "attempts": attempt, "seconds": round(elapsed, 1),
                    "repairs": repairs, "output": out.strip()[:400]}
        code = extract_code(reply)
        if code is None:
            repairs.append(f"attempt {attempt}: no extractable code, retried")
            continue
        if "```" in reply and not reply.strip().startswith("```"):
            repairs.append(f"attempt {attempt}: extracted code from prose wrapper")
        (run_dir / "main.py").write_text(code, encoding="utf-8")
        run_cmd = task.get("run")
        target = run_cmd[1] if run_cmd and len(run_cmd) > 1 and run_cmd[1].endswith(".py") else "main.py"
        target_path = run_dir / target
        if target != "main.py":
            target_path.write_text(code, encoding="utf-8")
        ok, out = check_result(task, run_dir)
        elapsed = time.time() - started
        return {"task": task["name"], "pass": ok, "attempts": attempt, "seconds": round(elapsed, 1),
                "repairs": repairs, "output": out.strip()[:400]}
    elapsed = time.time() - started
    return {"task": task["name"], "pass": False, "attempts": MAX_ATTEMPTS, "seconds": round(elapsed, 1),
            "repairs": repairs or ["no usable reply in 3 attempts"], "output": last_output[:400]}


def render_report(results, model, endpoint):
    lines = ["# local-agent-bench report", "", f"- Model: {model}", f"- Endpoint: {endpoint}", ""]
    for r in results:
        mark = "PASS" if r["pass"] else "FAIL"
        lines.append(f"## {r['task']}: {mark} ({r['attempts']} attempt(s), {r['seconds']}s)")
        for rep in r["repairs"]:
            lines.append(f"- harness repair: {rep}")
        if r["repairs"] == []:
            lines.append("- harness repairs: none, first attempt worked")
        if not r["pass"]:
            lines.append("- last output (truncated): " + r["output"][:200])
        lines.append("")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description="Run small local models against fixed agent tasks.")
    ap.add_argument("--task", help="One task JSON")
    ap.add_argument("--tasks", help="Directory of task JSONs")
    ap.add_argument("--endpoint", default="", help="OpenAI-compatible base URL, e.g. http://localhost:11434/v1")
    ap.add_argument("--model", default="", help="Model name on the endpoint")
    ap.add_argument("--mock", action="store_true", help="Scripted answers, no GPU needed")
    ap.add_argument("--out", help="Write a Markdown report here")
    ap.add_argument("--workdir", default=".bench-run", help="Scratch dir for generated code")
    args = ap.parse_args()

    paths = []
    if args.task:
        paths.append(Path(args.task))
    if args.tasks:
        paths.extend(sorted(Path(args.tasks).glob("*.json")))
    if not paths:
        ap.error("give --task or --tasks")
    if not args.mock and (not args.endpoint or not args.model):
        ap.error("live runs need --endpoint and --model (or use --mock)")

    results = [run_task(load_task(p), args.endpoint, args.model, args.mock, Path(args.workdir)) for p in paths]
    for r in results:
        status = "PASS" if r["pass"] else "FAIL"
        print(f"{r['task']}: {status} | attempts={r['attempts']} | repairs={len(r['repairs'])} | {r['seconds']}s")

    if args.out:
        Path(args.out).write_text(render_report(results, args.model or "mock", args.endpoint or "mock"), encoding="utf-8")
        print(f"report written to {args.out}")
    return 0 if all(r["pass"] for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())