"""Real DeepSeek-Flash comparison. Default mode is offline replay, never a paid call."""
import argparse
import getpass
import hashlib
import json
import os
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from benchmark.hardswe_bench40 import get_hardswe40_tasks

URL = "https://api.minimax.cn/v1/chat/completions"
MODEL = "DeepSeek-Flash"
COMMON = """Repair this small Python 3.9 repository. Use the issue and public tests.
Preserve signatures, generalize to unseen inputs, make minimal changes.
Do not modify tests. No new imports, I/O, introspection, external code, or dependencies.
Output only a JSON object. Provide complete contents of changed files, with escaped newlines."""
DIRECT = """Give one best patch. You may edit several source files together.
Format: {"files":{"file.py":"complete updated code"}}"""
GUIDED = """You are the patch generator in a repair workflow. The ranked functions are hints.
Propose up to three independent candidate patches, best first. Each must change only
ONE function of ONE listed file. If several functions fail, propose separate candidates
for each, never combine them. Alternative implementations are welcome when meaningful.
Each candidate starts from the given current files. Use the exact listed symbol.
Format: {"candidates":[{"file":"file.py","symbol":"func","source":"complete updated code"}]}"""


def request_body(mode, task, files, hints=None):
    public = {"issue": task["issue_title"] + "\n" + task["issue_body"],
              "files": {k: v for k, v in sorted(files.items()) if not k.startswith("holdout")}}
    if mode == "graph":
        public["localization"] = hints
    return {"model": MODEL, "stream": False, "temperature": 0.2, "max_tokens": 1600,
            "thinking": {"type": "disabled"},
            "messages": [{"role": "system", "content": COMMON + "\n" + (
                GUIDED if mode == "graph" else DIRECT)},
                {"role": "user", "content": json.dumps(public, ensure_ascii=False)}]}


def save(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


class Client:
    """Cache completed calls. Never store headers, keys, chain of thought or the raw envelope."""
    def __init__(self, root, key, limit):
        self.root = root
        self.key = key
        self.limit = limit
        self.lock = threading.Lock()
        self.used = 0
        self.entries = {}
        if key:
            root.mkdir(parents=True, exist_ok=True)

    def call(self, task, mode, iteration, files, hints=None):
        tid = task["task_id"]
        body = request_body(mode, task, files, hints)
        payload = json.dumps(body, ensure_ascii=False)
        digest = hashlib.sha256(payload.encode()).hexdigest()
        path = self.root / f"{tid}-{mode}-{iteration}.json"
        if path.exists():
            record = json.loads(path.read_text(encoding="utf-8"))
            if record["input_sha256"] != digest or record["model"] != MODEL:
                raise ValueError(f"Request changed: {path.name}. Use a fresh directory.")
        elif not self.key:
            raise RuntimeError("Missing replay file " + path.name)
        else:
            with self.lock:
                if self.used >= self.limit:
                    raise RuntimeError("Run call limit reached")
                self.used += 1
            start = time.monotonic()
            # -q disables user curl configs. No redirects, retry or credentials in argv.
            response = subprocess.run(
                ["curl", "-q", "-sS", "--max-time", "90", "-H", "@-",
                 "--data-binary", payload, URL],
                input="Content-Type: application/json\nAuthorization: Bearer " + self.key + "\n",
                capture_output=True, text=True)
            if response.returncode:
                raise RuntimeError(f"{tid}: curl error {response.returncode}")
            obj = json.loads(response.stdout)
            if not obj.get("choices") or obj.get("model") != MODEL:
                error = obj.get("base_resp") or obj.get("error") or {}
                raise RuntimeError(f"{tid}: API error {error.get('status_code',error.get('code'))}")
            choice = obj["choices"][0]
            answer = (choice["message"].get("content") or "").strip()
            if self.key in answer or "<think>" in answer:
                raise ValueError("Unexpected content type, refusing to save")
            if answer.startswith("```") and answer.endswith("```"):
                answer = answer.partition("\n")[2][:-3].strip()
            try:
                patch = json.loads(answer)
            except ValueError:
                patch = None
            usage = obj["usage"]
            record = dict(task_id=tid, arm=mode, iteration=iteration, model=obj["model"],
                          utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                          input_sha256=digest, finish=choice.get("finish_reason"),
                          elapsed_sec=round(time.monotonic()-start, 3),
                          usage={k: usage[k] for k in ("prompt_tokens","completion_tokens","total_tokens")},
                          response_id_hash=hashlib.sha256(str(obj.get("id","")).encode()).hexdigest(),
                          patch=patch)
            save(path, record)
            print(path.stem, usage["total_tokens"], record["finish"],
                  "JSON" if patch else "invalid JSON", flush=True)
        usage = record["usage"]
        if ((record["task_id"], record["arm"], record["iteration"]) != (tid, mode, iteration)
                or usage["total_tokens"] != usage["prompt_tokens"] + usage["completion_tokens"]):
            raise ValueError(f"Invalid call record {path.name}")
        self.entries[path.name] = record
        return record["patch"] or {}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="Use paid API for uncached requests")
    parser.add_argument("--root", type=Path, default=Path("runs/llm"))
    parser.add_argument("--tasks", nargs="+")
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--max-calls", type=int, default=100)
    parser.add_argument("--direct-only", action="store_true", help="Only collect direct patches")
    args = parser.parse_args()
    tasks = get_hardswe40_tasks()
    if args.tasks:
        tasks = [t for t in tasks if t["task_id"] in args.tasks]
        if len(tasks) != len(set(args.tasks)):
            parser.error("Unknown task")
    if args.jobs < 1 or args.max_calls < 1:
        parser.error("Jobs and max-calls must be positive")
    if args.live and (args.root / "summary.json").exists():
        parser.error("Results already exist here. Use a fresh --root or replay without --live.")
    key = None
    if args.live:
        key = os.environ.pop("MINIMAX_API_KEY", "") or getpass.getpass("MiniMax API key: ")
        if not key or not key.isascii() or any(c.isspace() for c in key):
            parser.error("Invalid key format")
    client = Client(args.root / "calls", key, args.max_calls)
    if not args.direct_only:
        from experiments.llm_eval import evaluate, summarize

    def run(t):
        direct = client.call(t, "direct", 1, t["files"])
        if not args.direct_only:
            return evaluate(t, direct, client)
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        rows = list(pool.map(run, tasks))
    if not args.direct_only:
        if set(client.entries) != {p.name for p in client.root.glob("*.json")}:
            raise ValueError("Unexpected cached calls. Use a separate run directory per experiment.")
        summarize(rows, client.entries, args.root, args.live)


if __name__ == "__main__":
    main()
