"""Record and validate DSH requests, forwarding JSON and SSE unchanged.

The loopback gateway adds no model instructions and executes no tools. It
enforces the configured request budget, records complete model messages, and
keeps the real upstream credential out of the DSH child process and artifacts.
"""
from __future__ import annotations

import json
import threading
import secrets
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .native import write_json


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *_args, **_kwargs):
        return None


class Gateway:
    def __init__(self, *, artifact_dir: Path, model: str, system_prompt: str,
                 tool_count: int, max_turns: int, base_url: str = "", api_key: str = "",
                 timeout: float = 300, responder=None, instruction: str | None = None,
                 request_guard=None, response_accounting=None, upstream_model=None, upstream_session=None):
        self.token = secrets.token_hex(24)
        self.artifact_dir = artifact_dir
        self.model = model
        self.system_prompt = system_prompt
        self.tool_count = tool_count
        self.max_turns = max_turns
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.upstream_model = upstream_model
        self.upstream_session = upstream_session
        self.timeout = timeout
        self.responder = responder
        self.instruction = instruction
        self.request_guard = request_guard
        self.response_accounting = response_accounting
        self.forwarded_requests = 0
        self.fixture_requests = 0
        self.termination = None
        self.requests: list[dict] = []
        self.errors: list[str] = []
        self.lock = threading.Lock()
        self.server = None
        self.thread = None
        handlers = [NoRedirect()]
        if upstream_session is not None:
            handlers.append(urllib.request.ProxyHandler({}))
        self.opener = urllib.request.build_opener(*handlers)

    def validate(self, request: dict) -> None:
        if {"dsh_session_log", "dsh_plugin_packages"} & request.keys():
            raise ValueError("Unexpected framework upload extension")
        if request.get("model") != self.model:
            raise ValueError("Unexpected model route")
        tools = request.get("tools", [])
        names = [t.get("name", "") for t in tools]
        if len(names) != self.tool_count or len(set(names)) != len(names):
            raise ValueError(f"Task tool count changed: expected {self.tool_count}, received {len(names)}")
        if any(not n.startswith("mcp__task_env__") for n in names):
            raise ValueError(f"Unexpected non-task tool: {names}")
        if any("runtime_export" in n for n in names):
            raise ValueError("Administrative snapshot tool exposed")
        # Deliberately fail on injected framework instructions rather than
        # silently measuring a different prompt. Startup tests check this.
        if request.get("system") != self.system_prompt or any(
            m.get("role") == "system" for m in request.get("messages", [])
        ):
            raise ValueError("Effective system prompt differs from the original task prompt")
        if self.instruction is not None:
            first = request.get("messages", [{}])[0]
            content = first.get("content", [])
            text = content if isinstance(content, str) else "".join(
                b.get("text", "") for b in content if b.get("type") == "text"
            )
            if first.get("role") != "user" or text != self.instruction:
                raise ValueError("Initial user message differs from the original task instruction")

    def __enter__(self):
        gateway = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_args):
                pass

            def send_json(self, code, payload):
                data = json.dumps(payload).encode()
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def do_POST(self):
                if self.headers.get("x-api-key") != gateway.token:
                    return self.send_json(403, {"error": {"message": "Invalid task gateway token"}})
                if self.path.rstrip("/") not in {"/messages", "/v1/messages"}:
                    body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
                    write_json(gateway.artifact_dir / "unexpected_request.json", {
                        "path": self.path, "body": json.loads(body),
                    })
                    gateway.errors.append(f"Unsupported API path: {self.path}")
                    return self.send_json(404, {"error": {"message": f"Unsupported API path: {self.path}"}})
                forwarded = False
                upstream_status = None
                try:
                    raw = self.rfile.read(int(self.headers.get("Content-Length", 0)))
                    request = json.loads(raw)
                    with gateway.lock:
                        index = len(gateway.requests) + 1
                        gateway.requests.append(request)
                    capture = gateway.artifact_dir / "model_io" / f"{index:03d}"
                    write_json(capture.with_suffix(".request.json"), request)
                    if index > gateway.max_turns:
                        gateway.termination = {"kind": "max_turns_exceeded",
                                               "request_limit": gateway.max_turns,
                                               "blocked_attempt": index,
                                               "model_abstention": False}
                        raise ValueError("max_turns exceeded")
                    gateway.validate(request)
                    if gateway.request_guard is not None:
                        stop = gateway.request_guard()
                        if stop is not None:
                            gateway.termination = {**stop, "blocked_attempt": index}
                            if stop["tool"] == "trial_budget":
                                raise ValueError("request guard stopped: " + stop["kind"])
                            raise ValueError("loop_guard_stopped: repeated failures of " + stop["tool"])
                    if gateway.responder:
                        gateway.fixture_requests += 1
                        # Offline engineering validation only; never a score.
                        response = gateway.responder(request, index)
                        if request.get("stream"):
                            frames = []
                            def emit(event_type, **data):
                                event = {"type": event_type, **data}
                                frames.append(f"event: {event_type}\ndata: {json.dumps(event)}\n\n")
                            emit("message_start", message={**response, "content": [], "stop_reason": None})
                            for i, block in enumerate(response["content"]):
                                if block["type"] == "text":
                                    emit("content_block_start", index=i, content_block={"type": "text", "text": ""})
                                    emit("content_block_delta", index=i, delta={"type": "text_delta", "text": block["text"]})
                                elif block["type"] == "thinking":
                                    emit("content_block_start", index=i, content_block={"type": "thinking", "thinking": ""})
                                    emit("content_block_delta", index=i, delta={"type": "thinking_delta", "thinking": block["thinking"]})
                                    emit("content_block_delta", index=i, delta={"type": "signature_delta", "signature": "offline-fixture"})
                                elif block["type"] == "tool_use":
                                    emit("content_block_start", index=i, content_block={**block, "input": {}})
                                    emit("content_block_delta", index=i, delta={"type": "input_json_delta", "partial_json": json.dumps(block["input"])})
                                emit("content_block_stop", index=i)
                            emit("message_delta", delta={"stop_reason": response["stop_reason"], "stop_sequence": None},
                                 usage={"output_tokens": 5})
                            emit("message_stop")
                            stream = "".join(frames).encode()
                            capture.with_suffix(".response.sse").write_bytes(stream)
                            self.send_response(200)
                            self.send_header("Content-Type", "text/event-stream")
                            self.end_headers()
                            self.wfile.write(stream)
                        else:
                            write_json(capture.with_suffix(".response.json"), response)
                            self.send_json(200, response)
                        return
                    endpoint = gateway.base_url + ("/messages" if gateway.base_url.endswith("/v1") else "/v1/messages")
                    excluded = {"host", "content-length", "connection", "accept-encoding",
                                "authorization", "x-api-key", "x-dsh-auth-token"}
                    headers = {name: value for name, value in self.headers.items() if name.lower() not in excluded}
                    headers.update({"x-api-key": gateway.api_key, "Content-Type": "application/json",
                                    "anthropic-version": self.headers.get("anthropic-version", "2023-06-01")})
                    if gateway.upstream_model is not None:
                        raw = json.dumps({**request, "model": gateway.upstream_model}, ensure_ascii=False).encode()
                    if gateway.upstream_session is not None:
                        headers = {name: value for name, value in headers.items()
                                   if name.lower() != "x-magpie-session"}
                        headers["X-Magpie-Session"] = gateway.upstream_session
                    outbound = urllib.request.Request(endpoint, data=raw, headers=headers)
                    gateway.forwarded_requests += 1
                    forwarded = True
                    try:
                        upstream = gateway.opener.open(outbound, timeout=gateway.timeout)
                    except urllib.error.HTTPError as exc:
                        upstream_status = exc.code
                        payload = exc.read().replace(gateway.api_key.encode(), b"[REDACTED]")
                        capture.with_suffix(".error.txt").write_bytes(payload)
                        gateway.errors.append(f"api error: upstream HTTP {exc.code}")
                        return self.send_json(exc.code, {"error": {"message": payload.decode(errors="replace")}})
                    with upstream:
                        upstream_status = upstream.status
                        self.send_response(upstream.status)
                        self.send_header("Content-Type", upstream.headers.get("Content-Type", "application/json"))
                        self.end_headers()
                        with capture.with_suffix(".response.raw").open("wb") as log:
                            while chunk := upstream.read1(8192):
                                log.write(chunk)
                                log.flush()
                                self.wfile.write(chunk)
                                self.wfile.flush()
                except Exception as exc:
                    message = str(exc)
                    if gateway.api_key:
                        message = message.replace(gateway.api_key, "[REDACTED]")
                    gateway.errors.append(message)
                    try:
                        self.send_json(400, {"error": {"message": message, "type": "adapter_error"}})
                    except (BrokenPipeError, ConnectionResetError):
                        pass
                finally:
                    if forwarded and gateway.response_accounting is not None:
                        try:
                            gateway.response_accounting(capture, upstream_status)
                        except Exception as exc:
                            gateway.errors.append(f"response accounting failure: {type(exc).__name__}")

        self.server = ThreadingHTTPServer(("0.0.0.0", 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        return self

    @property
    def url(self):
        return f"http://127.0.0.1:{self.server.server_port}"

    def __exit__(self, *_args):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
