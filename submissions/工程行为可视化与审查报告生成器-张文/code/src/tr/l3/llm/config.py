"""LLM 配置（开发文档 §16.1）：经 ``TR_LLM_*`` 环境变量注入。

不引入 ``pydantic-settings`` 硬依赖，用标准库 ``os.getenv`` + 纯 pydantic 实现。
默认 ``enabled=False``：**LLM 关闭时报告与结构图仍照常生成**（§16.5）。
"""

from __future__ import annotations

import os

from pydantic import BaseModel, ConfigDict


class LLMConfig(BaseModel):
    """LLM 运行时配置（可插拔 Provider，§16.1）。"""

    model_config = ConfigDict(extra="forbid")

    enabled: bool = False
    provider: str = "openai_compatible"
    base_url: str | None = None
    api_key: str | None = None
    model: str = ""
    timeout: int = 300
    max_retries: int = 2
    # 推理型模型（deepseek-reasoner）会把大量 token 用于 CoT，默认预算需同时覆盖
    # 推理 + 最终 JSON，否则 content 会被 reasoning 耗尽为空。四个任务统一抬到
    # 20000（chat 模型会提前 stop，只影响上限，不影响正常用量）。
    report_max_tokens: int = 20000
    annotation_max_tokens: int = 20000
    # 结构整理任务要把全部实体逐条列进 JSON（成员 id 长且量大），reasoning 吃掉的
    # 预算更大，第四轮曾因 20000 上限截断 JSON 而回退。单独抬到 64000（deepseek-
    # reasoner 的输出上限 64K），确保 reasoning + 完整成员清单都放得下。
    organization_max_tokens: int = 64000

    @classmethod
    def from_env(cls, environ: dict[str, str] | None = None) -> "LLMConfig":
        """从环境变量（默认 ``os.environ``）读取配置。

        通过 ``environ`` 参数可注入字典，便于测试覆盖。
        """
        env = os.environ if environ is None else environ

        def _bool(v: str | None) -> bool:
            return (v or "").strip().lower() in ("1", "true", "yes", "on")

        def _int(v: str | None, default: int) -> int:
            try:
                return int(v) if v is not None else default
            except ValueError:
                return default

        return cls(
            enabled=_bool(env.get("TR_LLM_ENABLED")),
            provider=env.get("TR_LLM_PROVIDER", "openai_compatible"),
            base_url=env.get("TR_LLM_BASE_URL"),
            api_key=env.get("TR_LLM_API_KEY"),
            model=env.get("TR_LLM_MODEL", ""),
            timeout=_int(env.get("TR_LLM_TIMEOUT"), 300),
            max_retries=_int(env.get("TR_LLM_MAX_RETRIES"), 2),
            report_max_tokens=_int(env.get("TR_LLM_REPORT_MAX_TOKENS"), 20000),
            annotation_max_tokens=_int(env.get("TR_LLM_ANNOTATION_MAX_TOKENS"), 20000),
            organization_max_tokens=_int(env.get("TR_LLM_ORGANIZATION_MAX_TOKENS"), 64000),
        )
