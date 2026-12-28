"""Run DSH on macOS with an isolated workspace and a metered loopback model route."""
import json
import os
import secrets
import shutil
import tempfile
import http.client
import shlex
import sys
import threading
import time
import urllib.error
import urllib.request
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from gateway import fetch, smaller_output_cap
from deepseek_harness_runtime import resolve_bundled_launch_args

ROOT = Path(__file__).resolve().parents[1]
GRADE_ENV = ROOT / (".batch-env" if os.environ.get("SSE_BATCH_TASK") else ".grade-env")
MODEL = os.environ.get("SSE_MODEL", "qwen4-max")
RESPONSES = MODEL in {"gpt-6.2-sol", "gpt-6.2-astra"}
PROVIDER = "sse-gateway" if RESPONSES else "deepseek-official"
ENDPOINT = "/responses" if RESPONSES else "/messages"
MAX_CALLS = 1000
MAX_OUTPUT = 2_000_000
MAX_PER_CALL = 131_072
MAX_SECONDS = 1800


def save(path, obj):
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n")


class Meter:
    def __init__(self, key, url, report):
        self.started = time.monotonic()
        self.rows = []
        self.ceiling = MAX_OUTPUT
        self.per_call = MAX_PER_CALL
        self.report = report
        self.secret = secrets.token_hex(24)
        meter = self

        class Route(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                if self.path.rstrip("/") != "/v1" + ENDPOINT:
                    self.send_error(404)
                    return
                if meter.secret not in (self.headers.get("x-api-key"), self.headers.get("Authorization", "").removeprefix("Bearer ")):
                    self.send_error(403)
                    return
                with meter.lock:
                    self.forward()

            def start_reply(self, content_type):
                self.send_response(200)
                self.send_header("Content-Type", content_type)
                self.end_headers()

            @contextmanager
            def keepalive(self, streaming):
                self.stream_started = False
                if not streaming:
                    yield
                    return
                stop = threading.Event()

                def ping():
                    try:
                        while not stop.wait(15):
                            if not self.stream_started:
                                self.start_reply("text/event-stream")
                                self.stream_started = True
                            self.wfile.write(b": keepalive\n\n")
                            self.wfile.flush()
                    except OSError:
                        return

                thread = threading.Thread(target=ping, daemon=True)
                thread.start()
                try:
                    yield
                finally:
                    stop.set()
                    thread.join()

            def upstream_error(self, code):
                if not self.stream_started:
                    self.send_error(code)
                    return
                message = {"type": "api_error", "message": f"Gateway returned HTTP {code}"}
                event = {"type": "error", "error": message}
                if RESPONSES:
                    event.update(code="upstream_error", message=message["message"])
                self.wfile.write(b"event: error\ndata: " + json.dumps(event).encode() + b"\n\n")

            def forward(self):
                data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                remaining = meter.ceiling - sum(r["charged_output"] for r in meter.rows)
                if (data.get("model") != MODEL or remaining < 1 or len(meter.rows) >= MAX_CALLS
                        or time.monotonic() - meter.started > MAX_SECONDS):
                    self.send_error(400, "run limit or model mismatch")
                    return
                cap = min(meter.per_call, remaining)
                data["max_output_tokens" if RESPONSES else "max_tokens"] = cap
                if MODEL in {"claude-opus-5-5", "claude-sonnet-5-5"}:
                    data["thinking"] = {"type": "adaptive"}
                row = {"call": len(meter.rows) + 1, "charged_output": cap,
                       "model": data["model"], "effort": data.get("reasoning" if RESPONSES else "output_config", {}).get("effort")}
                meter.rows.append(row)
                req = urllib.request.Request(url.rstrip("/") + ENDPOINT,
                    data=json.dumps(data).encode(), headers={"Content-Type": "application/json",
                                                             "x-api-key": key, "anthropic-version": "2023-06-01", "Authorization": "Bearer " + key})
                begin = time.monotonic()
                row.update(requested_cap=cap, attempts=[], charged_output=0)
                try:
                    with tempfile.SpooledTemporaryFile(max_size=2**20) as body:
                        with self.keepalive(data.get("stream", False)):
                            while True:
                                try:
                                    content_type, receipt = fetch(req, body, row["attempts"],
                                                                  meter.started + MAX_SECONDS, RESPONSES)
                                    break
                                except urllib.error.HTTPError as exc:
                                    lower = smaller_output_cap(exc, cap)
                                    if lower is None:
                                        raise
                                    exc.close()
                                    cap = meter.per_call = lower
                                    row["effective_cap"] = cap
                                    data["max_output_tokens" if RESPONSES else "max_tokens"] = cap
                                    req.data = json.dumps(data).encode()
                        row.update(receipt)
                        reported = receipt.get("usage", {}).get("output_tokens")
                        # Preserve the raw receipt, even when it exceeds the requested allowance.
                        row["charged_output"] = cap if reported is None else max(0, min(cap, reported))
                        row["status"] = 200
                        if not self.stream_started:
                            self.start_reply(content_type)
                        shutil.copyfileobj(body, self.wfile)
                except urllib.error.HTTPError as exc:
                    row["status"] = exc.code
                    self.upstream_error(exc.code)
                    exc.close()
                except (ConnectionError, TimeoutError, urllib.error.URLError,
                        http.client.IncompleteRead, json.JSONDecodeError) as exc:
                    if row.get("status") == 200:  # The downstream client disconnected.
                        row["delivery_error"] = type(exc).__name__
                    else:
                        row.update(status=502, error=type(exc).__name__)
                        self.upstream_error(502)
                finally:
                    row["seconds"] = round(time.monotonic() - begin, 2)
                    save(meter.report, meter.rows)

        self.lock = threading.Lock()
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Route)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    @property
    def port(self):
        return self.server.server_port

    def close(self):
        self.server.shutdown()
        self.server.server_close()


def sandbox(path, readable, writable, port=None):
    def sub(p):
        return "(subpath " + json.dumps(str(Path(p).resolve()), ensure_ascii=False) + ")"
    # Hide home directories, other experiment workspaces, reference material and user temp files.
    policy = ['(version 1)', '(allow default)', '(deny file-read* (subpath "/Users") (subpath "/private/tmp") (subpath "/private/var/folders") (subpath "/Volumes"))',
              '(allow file-read-metadata)', '(deny file-write*)', '(allow file-write* (subpath "/dev"))', '(deny network*)']
    for directory in [*readable, *writable]:
        policy.append(f"(allow file-read* {sub(directory)})")
    for directory in writable:
        policy.append(f"(allow file-write* {sub(directory)})")
    if port:
        policy.append(f'(allow network-outbound (remote tcp "localhost:{port}"))')
    path.write_text("\n".join(policy))
    return ["/usr/bin/sandbox-exec", "-f", str(path)]


def interpreter_paths():
    grade = GRADE_ENV
    return [Path(sys.prefix), Path(sys.base_prefix), grade,
            (grade / "bin/python").resolve().parents[1]]


def launcher(control, workspace, meter):
    home = control / "home"
    tmp = control / "tmp"
    for p in (home, tmp):
        p.mkdir(exist_ok=True)
    profile = home / "profiles/sdk-minimal"
    profile.mkdir(parents=True, exist_ok=True)
    patch = (ROOT / "pilot/mac.patch.yml").read_text()
    if RESPONSES:
        patch += "\n" + (ROOT / "pilot/responses.patch.yml").read_text()
    (profile / "cordis.patch.yml").write_text(patch)
    args = sandbox(control / "role.sb", interpreter_paths(), [home, tmp, workspace], meter.port)
    executable = control / "dsh"
    args.extend(resolve_bundled_launch_args())
    executable.write_text('#!/bin/sh\nexec ' + shlex.join(args) + ' "$@"\n')
    executable.chmod(0o700)
    env = {"HOME": str(home), "TMPDIR": str(tmp), "PATH": str(GRADE_ENV / "bin") + ":/usr/bin:/bin:/usr/sbin:/sbin",
           "PYTHONDONTWRITEBYTECODE": "1", "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
           "BASH_ENV": "/dev/null", "ZDOTDIR": str(home), "SHELL": "/bin/bash",
           "LC_ALL": "en_US.UTF-8"}
    return executable, home, env
