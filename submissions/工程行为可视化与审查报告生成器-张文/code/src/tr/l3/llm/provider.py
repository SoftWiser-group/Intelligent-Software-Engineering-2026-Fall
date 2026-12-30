"""Provider 适配接口（开发文档 §16.1）。

业务代码（Report Writer / Diagram Annotator）只依赖抽象 ``Provider``，不绑定具体
模型供应商；供应商名只出现在 ``config.py`` 的 ``provider`` 字段里，由工厂按名创建。

当前内置 ``OpenAICompatibleProvider``（兼容 OpenAI Chat Completions 接口的通用
厂商），用标准库 ``urllib`` 实现，**零额外运行时依赖**（httpx 不安装也可用）。
"""

from __future__ import annotations

import json
import urllib.request
from abc import ABC, abstractmethod


class Provider(ABC):
    """LLM 供应商抽象：只暴露「Prompt 进、JSON 文本出」。"""

    @abstractmethod
    def complete_json(self, prompt: str, *, max_tokens: int) -> str:
        """调用模型并返回模型生成的文本（期望是 JSON，但仍是原始字符串）。"""


class OpenAICompatibleProvider(Provider):
    """兼容 OpenAI ``/chat/completions`` 接口的通用实现。"""

    def __init__(
        self,
        base_url: str,
        api_key: str,
        model: str,
        *,
        timeout: int = 120,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.timeout = timeout

    def complete_json(self, prompt: str, *, max_tokens: int) -> str:
        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.2,
            "max_tokens": max_tokens,
        }
        req = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:  # noqa: S310
            body = json.loads(resp.read().decode("utf-8"))
        return body["choices"][0]["message"]["content"]
