"""LLM 结果缓存（开发文档 §16.6）：相同输入复用，输入变化后重新生成。

缓存键（§16.6）由四部分组成：
    hash(analysis_context_hash + prompt_version + model_name + task_type)

- ``analysis_context_hash``：事实输入内容哈希（事实变 → 键变 → 重新生成）；
- ``prompt_version``：提示词版本（改提示词 → 键变 → 重新生成）；
- ``model_name`` / ``task_type``：不同模型或任务不串用结果。

默认进程内内存缓存；传入 ``path`` 时启用**跨进程持久化**（方案 C）：结果连同类型
标签序列化落盘，重跑同一轮（输入未变 → 键相同）直接命中磁盘缓存，只有事实数据
变化才会重新调用 LLM，从而让 LLM 归纳结果（如语义模块划分）在重跑时保持稳定。
磁盘读写失败不抛异常——缓存只是增强，绝不阻断报告生成。
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

_RESULT_MODELS: dict[str, type] = {}


def _result_model_registry() -> dict[str, type]:
    """结果模型「类名 → pydantic 类」注册表（惰性导入，避免反向依赖）。"""
    if not _RESULT_MODELS:
        from tr.l3.models.llm import (
            ArchitectureOrganization,
            DiagramAnnotationResult,
            FindingExplanationResult,
            ReportNarrative,
        )

        for cls in (
            ReportNarrative,
            DiagramAnnotationResult,
            FindingExplanationResult,
            ArchitectureOrganization,
        ):
            _RESULT_MODELS[cls.__name__] = cls
    return _RESULT_MODELS


class LLMCache:
    """进程内缓存 + 可选磁盘持久化：``key`` 计算与 ``get``/``put``。"""

    def __init__(
        self,
        store: dict[str, Any] | None = None,
        *,
        path: str | Path | None = None,
    ) -> None:
        # 允许注入共享 dict，便于测试观察缓存命中。
        self._store: dict[str, Any] = store if store is not None else {}
        self._path = Path(path) if path else None
        # 磁盘层：key → 序列化 JSON（含 ``__class__`` 类型标签），惰性反序列化。
        self._disk: dict[str, Any] = {}
        if self._path is not None and self._path.exists():
            try:
                raw = json.loads(self._path.read_text(encoding="utf-8"))
                if isinstance(raw, dict):
                    self._disk = raw
            except (OSError, ValueError):
                self._disk = {}

    @staticmethod
    def key(
        *,
        task: str,
        model: str,
        prompt_version: str,
        context: Any,
    ) -> str:
        """计算缓存键。``context`` 为 AnalysisContext（或其 model_dump JSON）。"""
        context_json = context.model_dump(mode="json") if hasattr(context, "model_dump") else context
        context_hash = hashlib.sha256(
            json.dumps(context_json, ensure_ascii=False, sort_keys=True, default=str).encode("utf-8")
        ).hexdigest()
        raw = "|".join((task, model, prompt_version, context_hash))
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def get(self, key: str) -> Any | None:
        if key in self._store:
            return self._store[key]
        blob = self._disk.get(key)
        if blob is None:
            return None
        obj = self._reconstruct(blob)
        if obj is not None:
            self._store[key] = obj  # 内存缓存，避免重复反序列化（不触发落盘）
        return obj

    def put(self, key: str, value: Any) -> None:
        self._store[key] = value
        if self._path is not None:
            self._disk[key] = self._serialize(value)
            self._save()

    def __len__(self) -> int:
        return len(self._store)

    # --- 持久化辅助 ---

    @staticmethod
    def _serialize(value: Any) -> Any:
        """pydantic 结果 → ``{"__class__": 类名, "data": model_dump(mode="json")}``。"""
        if hasattr(value, "model_dump"):
            return {
                "__class__": type(value).__name__,
                "data": value.model_dump(mode="json"),
            }
        return value

    @classmethod
    def _reconstruct(cls, blob: Any) -> Any:
        """把磁盘 JSON 还原为 pydantic 结果；无法识别类型时原样返回。"""
        if not isinstance(blob, dict) or "__class__" not in blob or "data" not in blob:
            return blob
        model = _result_model_registry().get(blob["__class__"])
        if model is None:
            return blob.get("data", blob)
        return model.model_validate(blob["data"])

    def _save(self) -> None:
        if self._path is None:
            return
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self._path.with_name(self._path.name + ".tmp")
            tmp.write_text(
                json.dumps(self._disk, ensure_ascii=False, sort_keys=True),
                encoding="utf-8",
            )
            tmp.replace(self._path)
        except OSError:
            # 磁盘缓存写失败不阻断报告生成（缓存只是增强）。
            pass
