"""Fetch a complete model turn before exposing tool calls to the local agent."""
import email.utils
import http.client
import json
import random
import shutil
import re
import time
import urllib.error
import urllib.request

MAX_RETRIES = 5
TRANSIENT_STATUS = {408, 425, 429, 500, 502, 503, 504, 529}


class StreamInterrupted(ConnectionError):
    pass


def retry_delay(attempt, retry_after):
    delay = 2 ** (attempt + 1) * random.uniform(0.8, 1.2)
    if retry_after:
        try:
            minimum = float(retry_after)
        except ValueError:
            try:
                minimum = email.utils.parsedate_to_datetime(retry_after).timestamp() - time.time()
            except (TypeError, ValueError, OverflowError):
                minimum = 0
        delay = max(delay, minimum)
    return delay


def smaller_output_cap(exc, requested):
    """Negotiate a lower ceiling only for an explicit output-limit validation error."""
    if exc.code not in (400, 422):
        return None
    detail = exc.read(8192).decode(errors="replace").lower()
    if not re.search(r"max[_ ](?:output[_ ])?tokens|maximum output tokens", detail):
        return None
    if not re.search(r"too (large|high)|exceed|at most|less than|must be (?:<=|between)|maximum (?:is|allowed)|supports (?:up to|at most)|cannot be (?:more|greater)", detail):
        return None
    limits = re.findall(r"(?:at most|up to|maximum is|<=|less than or equal to)\s*([0-9][0-9,]*)", detail)
    if limits:
        value = int(limits[-1].replace(",", ""))
        if 0 < value < requested:
            return value
    return requested // 2 if requested > 2048 else None


def record_usage(event, receipt, responses):
    message = event.get("response", {}) if responses else event.get("message", {})
    if message.get("model"):
        receipt["response_model"] = message["model"]
    usage = message.get("usage") or event.get("usage") or {}
    if isinstance(usage.get("output_tokens"), int):
        receipt["usage"] = {k: v for k, v in usage.items() if k != "attribution"}


def read_reply(reply, body, responses):
    receipt = {}
    if reply.headers.get_content_type() != "text/event-stream":
        shutil.copyfileobj(reply, body)
        body.seek(0)
        record = json.load(body)
        record_usage({"response" if responses else "message": record}, receipt, responses)
        return receipt

    complete = False
    for line in reply:
        body.write(line)
        if not line.startswith(b"data:"):
            continue
        data = line[5:].strip()
        if not data.startswith(b"{"):
            continue
        try:
            event = json.loads(data)
        except json.JSONDecodeError as exc:
            raise StreamInterrupted("truncated stream event") from exc
        kind = event.get("type")
        error = event.get("error") or (event.get("response") or {}).get("error") or {}
        if kind in {"error", "response.failed"}:
            if (error.get("code") or error.get("type")) in {
                "overloaded_error", "rate_limit_error", "rate_limit_exceeded",
                "api_error", "server_error", "internal_server_error"
            }:
                raise StreamInterrupted("transient gateway stream error")
            complete = True  # Forward the provider's terminal error to DSH.
        if kind in {"message_stop", "response.completed", "response.incomplete"}:
            complete = True
        record_usage(event, receipt, responses)
    if not complete:
        raise StreamInterrupted("missing terminal stream event")
    return receipt


def fetch(request, body, attempts, deadline, responses):
    for index in range(MAX_RETRIES + 1):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("experiment request deadline exceeded")
        attempt = {"number": len(attempts) + 1}
        attempts.append(attempt)
        body.seek(0)
        body.truncate()
        retry_after = None
        try:
            with urllib.request.urlopen(request, timeout=min(180, remaining)) as reply:
                receipt = read_reply(reply, body, responses)
                body.seek(0)
                attempt["status"] = reply.status
                return reply.headers["Content-Type"], receipt
        except urllib.error.HTTPError as exc:
            attempt["status"] = exc.code
            if exc.code not in TRANSIENT_STATUS or index == MAX_RETRIES:
                raise
            retry_after = exc.headers.get("Retry-After")
            exc.close()
        except (urllib.error.URLError, ConnectionError, TimeoutError, http.client.IncompleteRead,
                json.JSONDecodeError) as exc:
            attempt["error"] = type(exc).__name__
            if index == MAX_RETRIES:
                raise
        delay = retry_delay(index, retry_after)
        if delay >= deadline - time.monotonic():
            raise TimeoutError("retry would exceed experiment deadline")
        attempt["backoff_seconds"] = round(delay, 3)
        time.sleep(delay)
