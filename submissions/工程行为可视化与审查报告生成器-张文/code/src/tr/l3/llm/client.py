"""LLM Client（开发文档 §16.1）：统一模型请求 + 结构化 JSON 输出 + 重试。

职责：
- 按 Provider 抽象调用模型，不关心具体厂商；
- 把模型输出解析为 ``response_schema`` 指定的 Pydantic 模型（含校验）；
- 解析 / 校验失败时重试，耗尽后抛出 ``LLMError``（由上层做失败隔离）。
"""

from __future__ import annotations

import json
from typing import Any, Type, TypeVar

from pydantic import BaseModel

from tr.l3.llm.config import LLMConfig
from tr.l3.llm.provider import OpenAICompatibleProvider, Provider

T = TypeVar("T", bound=BaseModel)


class LLMError(RuntimeError):
    """LLM 调用失败（网络 / 超时 / 解析 / 校验）统一异常。"""


def make_provider(config: LLMConfig) -> Provider:
    """按配置创建 Provider（§16.1「不要把模型供应商写死在业务代码中」）。"""
    if config.provider != "openai_compatible":
        raise LLMError(f"不支持的 provider：{config.provider!r}")
    if not config.base_url or not config.model:
        raise LLMError("LLM 已启用但缺少 base_url / model 配置")
    return OpenAICompatibleProvider(
        config.base_url,
        config.api_key or "",
        config.model,
        timeout=config.timeout,
    )


class LLMClient:
    """把 ``prompt`` 变成已校验的 Pydantic 模型，失败重试。"""

    def __init__(self, provider: Provider, *, max_retries: int = 2) -> None:
        self.provider = provider
        self.max_retries = max_retries

    @classmethod
    def from_config(cls, config: LLMConfig) -> "LLMClient":
        return cls(make_provider(config), max_retries=config.max_retries)

    def generate_json(
        self,
        prompt: str,
        response_schema: Type[T],
        *,
        max_tokens: int,
    ) -> T:
        last: Exception | None = None
        for _ in range(self.max_retries + 1):
            try:
                raw = self.provider.complete_json(prompt, max_tokens=max_tokens)
                data = self._extract_json(raw)
                return response_schema.model_validate(data)
            except Exception as exc:  # noqa: BLE001 — 网络 / 解析 / 校验统一重试
                last = exc
        raise LLMError(f"LLM 生成失败（重试 {self.max_retries} 次）：{last}")

    @staticmethod
    def _extract_json(raw: str) -> Any:
        """容忍模型包裹 ```json ... ``` 或前后多余文字，取出纯 JSON。"""
        text = raw.strip()
        if text.startswith("```"):
            lines = text.splitlines()
            if lines and lines[0].strip().startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            text = "\n".join(lines).strip()
        return json.loads(text)
