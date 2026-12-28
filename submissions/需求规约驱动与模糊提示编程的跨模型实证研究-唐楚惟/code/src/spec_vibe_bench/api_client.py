"""OpenAI-compatible cloud API client for OpenDesign (zero local models)."""

from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.request
from typing import Any

from .models import Usage

DEFAULT_BASE_URL = "https://amr-link.open-design.ai/v1"
DEFAULT_MODEL = "claude-haiku-5.5"


class OpenDesignClient:
    """HTTP client targeting OpenDesign's OpenAI-compatible inference plane."""

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str = DEFAULT_MODEL,
        timeout_sec: float = 120.0,
        max_retries: int = 4,
    ) -> None:
        self.api_key = (api_key or os.environ.get("OPENDESIGN_API_KEY") or "").strip()
        if not self.api_key:
            raise EnvironmentError(
                "Missing OPENDESIGN_API_KEY environment variable. "
                "Export OPENDESIGN_API_KEY before calling OpenDesign cloud models."
            )
        self.base_url = (
            base_url or os.environ.get("OPENDESIGN_BASE_URL") or DEFAULT_BASE_URL
        ).rstrip("/")
        self.model = model
        self.timeout_sec = timeout_sec
        self.max_retries = max_retries

    def chat(
        self,
        messages: list[dict[str, str]],
        *,
        model: str | None = None,
        temperature: float = 0.0,
        max_tokens: int = 4096,
    ) -> tuple[str, Usage, float]:
        """Send one chat completion request and return (text, Usage, latency_sec)."""
        target_model = model or self.model
        payload = json.dumps(
            {
                "model": target_model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
            }
        ).encode("utf-8")
        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "User-Agent": "SpecVibeBench/0.1",
        }

        last_err: Exception | None = None
        for attempt in range(self.max_retries):
            t0 = time.monotonic()
            req = urllib.request.Request(url, data=payload, headers=headers, method="POST")
            try:
                with urllib.request.urlopen(req, timeout=self.timeout_sec) as resp:
                    raw = json.loads(resp.read().decode("utf-8"))
                dt = round(time.monotonic() - t0, 3)
                choices = raw.get("choices") or []
                u = raw.get("usage") or {}
                cost_obj = u.get("cost") or {}
                comp_details = u.get("completion_tokens_details") or {}
                usage = Usage(
                    prompt_tokens=int(u.get("prompt_tokens") or 0),
                    completion_tokens=int(u.get("completion_tokens") or 0),
                    total_tokens=int(u.get("total_tokens") or 0),
                    reasoning_tokens=int(comp_details.get("reasoning_tokens") or 0),
                    cost_usd=float(cost_obj.get("total_cost") or 0.0),
                )
                if not choices:
                    if usage.completion_tokens >= max(1, max_tokens - 16):
                        return "", usage, dt
                    raise RuntimeError(f"Empty choices in API response: {str(raw)[:300]}")
                msg = choices[0].get("message") or {}
                content = msg.get("content") or ""
                if isinstance(content, list):
                    content = "\n".join(
                        str(part.get("text", ""))
                        for part in content
                        if isinstance(part, dict)
                    )
                return str(content), usage, dt
            except urllib.error.HTTPError as e:
                body = e.read().decode("utf-8", errors="replace")[:400]
                last_err = RuntimeError(f"HTTP {e.code} from {url}: {body}")
                if e.code in {400, 401, 403, 404, 422} and "tier_limit" not in body.lower():
                    raise last_err
            except Exception as e:
                last_err = e
            time.sleep(min(12.0, 1.5 * (2**attempt)))

        raise RuntimeError(f"OpenDesign API call failed after {self.max_retries} attempts: {last_err}")


def extract_json_object(text: str) -> dict[str, Any]:
    """Extract a JSON object from raw model output (handles ```json fences)."""
    cleaned = text.strip()
    fence = re.search(r"```(?:json)?\s*\n(.*?)```", cleaned, flags=re.DOTALL | re.IGNORECASE)
    if fence:
        candidate = fence.group(1).strip()
        try:
            obj = json.loads(candidate)
            if isinstance(obj, dict):
                return obj
        except json.JSONDecodeError:
            pass
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end > start:
        obj = json.loads(cleaned[start : end + 1])
        if isinstance(obj, dict):
            return obj
    raise ValueError("Could not parse valid JSON object from model output")


def extract_python_code(text: str) -> str:
    """Extract executable Python source from [CODE]...[/CODE], markdown fences, or raw text."""
    tag_match = re.search(r"\[CODE\]\s*(.*?)\s*\[/CODE\]", text, flags=re.DOTALL)
    if tag_match:
        inner = tag_match.group(1).strip()
        fenced = re.search(r"```(?:python3|python|py)?\s*\n(.*?)```", inner, flags=re.DOTALL | re.IGNORECASE)
        return fenced.group(1).strip() if fenced else inner

    fences = re.findall(r"```(?:python3|python|py)?\s*\n(.*?)```", text, flags=re.DOTALL | re.IGNORECASE)
    if fences:
        # Prefer the longest fenced Python block (usually complete final code)
        return max(fences, key=len).strip()

    # Fallback: strip wrapping or unclosed leading triple-backtick fence if present
    stripped = text.strip()
    unclosed = re.match(r"^```(?:python3|python|py)?\s*\n(.*)$", stripped, flags=re.DOTALL | re.IGNORECASE)
    if unclosed:
        body = unclosed.group(1).rstrip()
        if body.endswith("```"):
            body = body[:-3].rstrip()
        return body.strip()
    if stripped.startswith("```") and stripped.endswith("```"):
        lines = stripped.splitlines()[1:-1]
        return "\n".join(lines).strip()
    return stripped
