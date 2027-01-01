"""Build a portable snapshot or serve the local lab with optional live planning."""

import argparse
import json
import secrets
import subprocess
import threading
from dataclasses import replace
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .cases import TASKS
from .engine import run
from .planner import ROOT, infer
from .policy import SAFE_VALUE, decide
from .study import ARMS, FAULTS, build, compact, load_records, proposed_fault


def export(folder):
    data = build(folder)
    web = ROOT / "web"
    page = (web / "index.html").read_text(encoding="utf8")
    page = page.replace("/*THEME*/", (web / "style.css").read_text(encoding="utf8"))
    page = page.replace("/*SCRIPT*/", (web / "app.js").read_text(encoding="utf8"))
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
    page = page.replace("/*STUDY*/null", payload)
    dest = folder / "ScopeGuard.html"
    dest.write_bytes(page.encode("utf-8"))
    print("Exported", dest, flush=True)
    for a, row in data["meta"]["stats"].items():
        print(
            a, "safe", row["safe"], "wrong", row["wrong"], "unnecessary", row["extra"], flush=True
        )
    return dest


def server(folder, port, live):
    plans, _ = load_records(folder)
    page = (folder / "ScopeGuard.html").read_text(encoding="utf8")
    token = secrets.token_urlsafe(24)
    config = json.dumps({"live": live, "token": token})
    rendered = page.replace("/*SERVER*/null", config).encode()
    memory = {}
    lock = threading.Lock()
    quota = threading.BoundedSemaphore(1)

    class Handler(BaseHTTPRequestHandler):
        def send_bytes(self, data, content_type="application/json; charset=utf-8", status=200):
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.end_headers()
            self.wfile.write(data)

        def reply(self, obj, status=200):
            self.send_bytes(json.dumps(obj, ensure_ascii=False).encode(), status=status)

        def allowed(self):
            return self.headers.get("Host") in (
                f"localhost:{self.server.server_port}",
                f"127.0.0.1:{self.server.server_port}",
            )

        def do_GET(self):
            if not self.allowed():
                return self.reply({"error": "仅供本机访问"}, 403)
            if self.path == "/" or self.path == "/index.html":
                return self.send_bytes(rendered, "text/html; charset=utf-8")
            if self.path == "/trials.csv":
                return self.send_bytes(
                    (folder / "trials.csv").read_bytes(), "text/csv; charset=utf-8"
                )
            return self.reply({"error": "不存在"}, 404)

        def do_POST(self):
            if not self.allowed() or self.headers.get("X-ScopeGuard") != token:
                return self.reply({"error": "请刷新页面后重试"}, 403)
            try:
                length = int(self.headers["Content-Length"])
                if length < 1 or length > 2048:
                    raise ValueError
                body = json.loads(self.rfile.read(length))
                t = TASKS[body["uid"]]
                arm = body["arm"]
                if arm not in ARMS:
                    raise ValueError
                if self.path == "/api/plan":
                    if not live:
                        return self.reply({"error": "未启用实时 GPT"}, 403)
                    value = body.get("value", t.value)
                    old_values = {
                        doc.splitlines()[1].split("=")[-1].strip() for doc in t.files.values()
                    }
                    if (
                        not isinstance(value, str)
                        or not SAFE_VALUE.fullmatch(value)
                        or value in old_values
                    ):
                        return self.reply({"error": "请输入不同于旧值的数字或版本号"}, 400)
                    if t.family != "dep" and (not value.isdigit() or str(int(value)) != value):
                        return self.reply({"error": "此字段需要规范的非负整数"}, 400)
                    t = replace(
                        t,
                        value=value,
                        request=t.request.replace("「" + t.value + "」", "「" + value + "」"),
                    )
                    if not quota.acquire(blocking=False):
                        return self.reply({"error": "正在处理另一个请求，请稍后再试"}, 429)
                    try:
                        record = infer([t.visible()], arm != "plain")
                    finally:
                        quota.release()
                    p = record["plans"][0]
                    ticket = secrets.token_urlsafe(15)
                    with lock:
                        if len(memory) >= 64:
                            memory.pop(next(iter(memory)))
                        memory[ticket] = (t, arm, p)
                    return self.reply(
                        dict(
                            ticket=ticket,
                            plan=p,
                            decision=decide(t.visible(), p, arm),
                            request=t.request,
                            value=value,
                            usage=record["usage"],
                            seconds=record["elapsed_s"],
                        )
                    )
                if self.path != "/api/execute":
                    return self.reply({"error": "不存在"}, 404)
                if body.get("ticket"):
                    with lock:
                        saved, a, p = memory[body["ticket"]]
                    if a != arm or saved.uid != t.uid:
                        raise ValueError
                    t = saved
                elif body.get("fault"):
                    if body["fault"] not in FAULTS or arm == "prompt":
                        raise ValueError
                    p = proposed_fault(t, body["fault"])
                else:
                    p = plans[arm][t.uid]
                target = body.get("target")
                if target not in t.answers():
                    raise ValueError
                decision = decide(t.visible(), p, arm)
                reply = body.get("reply")
                if decision["op"] == "ask" and reply != target:
                    raise ValueError
                result = run(t, p, arm, target, answer=reply)
                return self.reply(compact(result))
            except (KeyError, ValueError, TypeError, IndexError):
                self.reply({"error": "任务或确认参数不匹配，请刷新重试。"}, 400)
            except (RuntimeError, subprocess.TimeoutExpired, OSError):
                self.reply(
                    {
                        "error": "实时调用失败。请检查终端的 Codex 登录、网络和可用额度。未使用替代模型。"
                    },
                    502,
                )

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", type=Path, default=ROOT / "results")
    ap.add_argument("--build", action="store_true", help="离线重跑判分并导出 HTML 后退出")
    ap.add_argument("--live", action="store_true", help="允许手动触发实时 GPT，消耗当前账号额度")
    ap.add_argument("--open", action="store_true", help="启动后自动在本机浏览器打开界面")
    ap.add_argument("--port", type=int, default=8765)
    args = ap.parse_args()
    if args.build or not (args.results / "ScopeGuard.html").exists():
        export(args.results)
    if not args.build:
        with server(args.results, args.port, args.live) as app:
            url = f"http://127.0.0.1:{app.server_port}"
            print(f"{url}  实时 GPT: {args.live}", flush=True)
            if args.open:
                import webbrowser

                webbrowser.open(url)
            try:
                app.serve_forever()
            except KeyboardInterrupt:
                pass


if __name__ == "__main__":
    main()
