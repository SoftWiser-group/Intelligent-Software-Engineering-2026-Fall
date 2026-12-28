"""OpenAI-compatible LLM provider, model pricing registry, and retry logic."""

from __future__ import annotations

import os
import random
import re
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv
from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    InternalServerError,
    OpenAI,
    RateLimitError,
)

SERVICE_ROOT = Path(__file__).resolve().parent.parent
PROJECT_ROOT = SERVICE_ROOT.parent
DEFAULT_MODELS_CONFIG = SERVICE_ROOT / "config" / "models.yaml"

# Load project .env once without overriding shell environment variables
load_dotenv(PROJECT_ROOT / ".env", override=False)

_PLACEHOLDER_MARKERS = {
    "your_api_key_here",
    "your_deepseek_api_key_here",
    "your_qwen_api_key_here",
}

_PY_FENCE_RE = re.compile(r"```(?:python|py)\s*\r?\n(.*?)```", re.DOTALL | re.IGNORECASE)
_ANY_FENCE_RE = re.compile(r"```[a-zA-Z0-9_-]*\s*\r?\n(.*?)```", re.DOTALL)
_UNCLOSED_PY_FENCE_RE = re.compile(r"```(?:python|py)?\s*\r?\n(.*)$", re.DOTALL | re.IGNORECASE)


def sanitize_model_id(name: str) -> str:
    """Normalize model name/alias for safe filenames and model-pair identifiers."""
    cleaned = re.sub(r"[^a-zA-Z0-9._-]+", "_", (name or "").strip().lower()).strip("_")
    return cleaned or "model"


def extract_python_code(raw_response: str, entry_point: str | None = None) -> str:
    """Extract clean Python code from an LLM completion (matches `src/utils.py`)."""
    if not raw_response:
        return ""

    text = raw_response.strip()
    blocks = [m.group(1).strip() for m in _PY_FENCE_RE.finditer(text) if m.group(1).strip()]
    if not blocks:
        blocks = [m.group(1).strip() for m in _ANY_FENCE_RE.finditer(text) if m.group(1).strip()]

    if blocks:
        if entry_point:
            entry_pattern = re.compile(rf"^\s*def\s+{re.escape(entry_point)}\s*\(", re.MULTILINE)
            matching = [b for b in blocks if entry_pattern.search(b)]
            if matching:
                return matching[-1]
        return max(blocks, key=len)

    unclosed = _UNCLOSED_PY_FENCE_RE.search(text)
    if unclosed and unclosed.group(1).strip():
        return unclosed.group(1).strip()

    lines = text.splitlines()
    code_start_re = re.compile(r"^\s*(?:import\s+|from\s+\S+\s+import\s+|def\s+|class\s+|@)")
    for idx, line in enumerate(lines):
        if code_start_re.match(line):
            return "\n".join(lines[idx:]).strip()

    return text


@dataclass
class ModelSpec:
    canonical_name: str
    model_name: str
    role: str
    env_prefix: str
    input_usd_per_1m: float
    output_usd_per_1m: float
    default_base_url: str = ""
    default_thinking: str | None = "disabled"
    aliases: list[str] = field(default_factory=list)


@dataclass
class LLMCallResult:
    raw_response: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    latency_sec: float
    cost_usd: float
    model_name: str
    finish_reason: str | None = "stop"
    reasoning_content: str = ""
    reasoning_tokens: int = 0


class ModelRegistry:
    """Loads model specs & pricing from `config/models.yaml` with env-var overrides."""

    def __init__(self, config_path: Path | None = None) -> None:
        self.config_path = config_path or DEFAULT_MODELS_CONFIG
        self._raw = yaml.safe_load(self.config_path.read_text(encoding="utf-8")) or {}
        self.defaults: dict[str, Any] = self._raw.get("defaults", {})
        self.fallback_pricing: dict[str, dict[str, float]] = self._raw.get(
            "fallback_pricing_usd_per_1m",
            {
                "weak": {"input": 0.30, "output": 1.50},
                "strong": {"input": 1.32, "output": 3.96},
                "default": {"input": 1.00, "output": 3.00},
            },
        )
        self._specs: dict[str, ModelSpec] = {}
        self._alias_to_canonical: dict[str, str] = {}

        for canonical, cfg in (self._raw.get("models") or {}).items():
            env_prefix = str(cfg.get("env_prefix", re.sub(r"[^A-Z0-9]+", "_", canonical.upper())))
            pricing = cfg.get("pricing_usd_per_1m", {})
            in_price = self._env_float(f"{env_prefix}_INPUT_PRICE_PER_1M", float(pricing.get("input", 1.0)))
            out_price = self._env_float(f"{env_prefix}_OUTPUT_PRICE_PER_1M", float(pricing.get("output", 3.0)))
            model_name = os.getenv(f"{env_prefix}_MODEL") or str(cfg.get("model_name", canonical))
            thinking = os.getenv(f"{env_prefix}_THINKING") or cfg.get("default_thinking")
            aliases = [str(a).strip().lower() for a in cfg.get("aliases", [])]

            spec = ModelSpec(
                canonical_name=canonical,
                model_name=model_name.strip(),
                role=str(cfg.get("role", "default")),
                env_prefix=env_prefix,
                input_usd_per_1m=in_price,
                output_usd_per_1m=out_price,
                default_base_url=str(cfg.get("default_base_url", "")),
                default_thinking=(str(thinking).strip().lower() if thinking else None),
                aliases=aliases,
            )
            self._specs[canonical] = spec
            self._alias_to_canonical[canonical.lower()] = canonical
            self._alias_to_canonical[spec.model_name.lower()] = canonical
            for al in aliases:
                self._alias_to_canonical[al] = canonical

    @staticmethod
    def _env_float(env_name: str, default: float) -> float:
        raw = os.getenv(env_name)
        if raw is None or not raw.strip():
            return default
        try:
            return float(raw.strip())
        except ValueError:
            return default

    @property
    def default_weak_model(self) -> str:
        raw = os.getenv("ACR_WEAK_MODEL") or str(self.defaults.get("weak_model", "qwen3-coder-flash"))
        return self.resolve_canonical_name(raw)

    @property
    def default_strong_model(self) -> str:
        raw = os.getenv("ACR_STRONG_MODEL") or str(self.defaults.get("strong_model", "deepseek-v4-pro"))
        return self.resolve_canonical_name(raw)

    @property
    def cold_start_safe_tasks(self) -> int:
        raw = os.getenv("ACR_COLD_START_SAFE_TASKS")
        if raw and raw.strip().isdigit():
            return int(raw.strip())
        return int(self.defaults.get("cold_start_safe_tasks", 20))

    def resolve_canonical_name(self, name: str | None, role_hint: str = "default") -> str:
        if not name or not name.strip():
            if role_hint == "weak":
                return self.default_weak_model
            if role_hint == "strong":
                return self.default_strong_model
            return self.default_weak_model
        key = name.strip().lower()
        if key in self._alias_to_canonical:
            return self._alias_to_canonical[key]
        return sanitize_model_id(name)

    def get_spec(self, name: str, role_hint: str = "default") -> ModelSpec:
        canonical = self.resolve_canonical_name(name, role_hint=role_hint)
        if canonical in self._specs:
            return self._specs[canonical]

        env_prefix = re.sub(r"[^A-Z0-9]+", "_", canonical.upper()).strip("_") or "CUSTOM"
        fb = self.fallback_pricing.get(role_hint, self.fallback_pricing.get("default", {"input": 1.0, "output": 3.0}))
        return ModelSpec(
            canonical_name=canonical,
            model_name=os.getenv(f"{env_prefix}_MODEL") or name.strip(),
            role=role_hint,
            env_prefix=env_prefix,
            input_usd_per_1m=self._env_float(f"{env_prefix}_INPUT_PRICE_PER_1M", float(fb["input"])),
            output_usd_per_1m=self._env_float(f"{env_prefix}_OUTPUT_PRICE_PER_1M", float(fb["output"])),
            default_base_url=os.getenv(f"{env_prefix}_BASE_URL") or os.getenv("BASE_URL") or "",
            default_thinking=(os.getenv(f"{env_prefix}_THINKING") or "disabled").strip().lower() or None,
        )

    def compute_cost_usd(
        self,
        model_name: str,
        prompt_tokens: int,
        completion_tokens: int,
        role_hint: str = "default",
    ) -> float:
        spec = self.get_spec(model_name, role_hint=role_hint)
        return (
            float(prompt_tokens) * spec.input_usd_per_1m
            + float(completion_tokens) * spec.output_usd_per_1m
        ) / 1e6

    def resolve_credentials(self, model_name: str, role_hint: str = "default") -> tuple[str, str, str, str | None]:
        spec = self.get_spec(model_name, role_hint=role_hint)
        prefix = spec.env_prefix

        api_key = (
            os.getenv(f"{prefix}_API_KEY")
            or os.getenv("API_KEY")
            or os.getenv("OPENAI_API_KEY")
            or ""
        ).strip()
        base_url = (
            os.getenv(f"{prefix}_BASE_URL")
            or os.getenv("BASE_URL")
            or os.getenv("OPENAI_BASE_URL")
            or spec.default_base_url
            or ""
        ).strip()
        resolved_model = (os.getenv(f"{prefix}_MODEL") or spec.model_name).strip()
        thinking = (os.getenv(f"{prefix}_THINKING") or spec.default_thinking or "").strip().lower() or None

        if not api_key or api_key.lower() in _PLACEHOLDER_MARKERS:
            raise ValueError(
                f"Missing valid API key for model '{model_name}'. "
                f"Set {prefix}_API_KEY or API_KEY in environment / .env."
            )
        if not base_url:
            raise ValueError(
                f"Missing base URL for model '{model_name}'. "
                f"Set {prefix}_BASE_URL or BASE_URL in environment / .env."
            )
        return resolved_model, api_key, base_url, thinking


class BaseLLMProvider(ABC):
    """Abstract chat completion provider for easy dependency injection & testing."""

    @abstractmethod
    def generate(
        self,
        model_name: str,
        messages: list[dict[str, str]],
        temperature: float = 0.0,
        max_tokens: int = 4096,
        role_hint: str = "default",
        timeout: float = 120.0,
    ) -> LLMCallResult:
        """Invoke chat completion and return `LLMCallResult` with exact token & USD cost."""


class OpenAIProvider(BaseLLMProvider):
    """OpenAI-compatible client with exponential-backoff retry and real-time USD accounting."""

    def __init__(
        self,
        registry: ModelRegistry | None = None,
        max_retries: int = 5,
        base_backoff_sec: float = 1.5,
        max_backoff_sec: float = 45.0,
    ) -> None:
        self.registry = registry or ModelRegistry()
        self.max_retries = max_retries
        self.base_backoff_sec = base_backoff_sec
        self.max_backoff_sec = max_backoff_sec

    def generate(
        self,
        model_name: str,
        messages: list[dict[str, str]],
        temperature: float = 0.0,
        max_tokens: int = 4096,
        role_hint: str = "default",
        timeout: float = 120.0,
    ) -> LLMCallResult:
        resolved_model, api_key, base_url, thinking = self.registry.resolve_credentials(
            model_name, role_hint=role_hint
        )
        client = OpenAI(api_key=api_key, base_url=base_url, timeout=timeout)

        request_kwargs: dict[str, Any] = {
            "model": resolved_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if thinking == "disabled":
            request_kwargs["extra_body"] = {"thinking": {"type": "disabled"}}
        elif thinking in {"low", "medium", "high", "max"}:
            request_kwargs["extra_body"] = {"thinking": {"type": "enabled"}}
            request_kwargs["reasoning_effort"] = thinking

        last_error: Exception | None = None
        for attempt in range(1, self.max_retries + 1):
            start_time = time.perf_counter()
            try:
                response = client.chat.completions.create(**request_kwargs)
                latency = round(time.perf_counter() - start_time, 4)

                choice = response.choices[0]
                content = choice.message.content or ""
                reasoning_content = getattr(choice.message, "reasoning_content", None) or ""
                finish_reason = getattr(choice, "finish_reason", None)

                usage = getattr(response, "usage", None)
                prompt_tokens = int(getattr(usage, "prompt_tokens", 0) or 0)
                completion_tokens = int(getattr(usage, "completion_tokens", 0) or 0)
                total_tokens = int(getattr(usage, "total_tokens", 0) or (prompt_tokens + completion_tokens))
                comp_details = getattr(usage, "completion_tokens_details", None)
                reasoning_tokens = int(
                    getattr(comp_details, "reasoning_tokens", 0)
                    or getattr(usage, "reasoning_tokens", 0)
                    or 0
                )
                cost_usd = self.registry.compute_cost_usd(
                    model_name, prompt_tokens, completion_tokens, role_hint=role_hint
                )
                return LLMCallResult(
                    raw_response=content,
                    prompt_tokens=prompt_tokens,
                    completion_tokens=completion_tokens,
                    total_tokens=total_tokens,
                    latency_sec=latency,
                    cost_usd=cost_usd,
                    model_name=resolved_model,
                    finish_reason=finish_reason,
                    reasoning_content=reasoning_content,
                    reasoning_tokens=reasoning_tokens,
                )
            except (RateLimitError, APITimeoutError, APIConnectionError, InternalServerError) as exc:
                last_error = exc
            except APIStatusError as exc:
                if exc.status_code not in {408, 409, 429} and exc.status_code < 500:
                    raise
                last_error = exc

            if attempt < self.max_retries:
                sleep_sec = min(self.base_backoff_sec * (2 ** (attempt - 1)), self.max_backoff_sec)
                sleep_sec += random.uniform(0.0, 0.5 * self.base_backoff_sec)
                time.sleep(sleep_sec)

        raise RuntimeError(
            f"Chat completion failed after {self.max_retries} attempts for model '{resolved_model}': {last_error}"
        ) from last_error
