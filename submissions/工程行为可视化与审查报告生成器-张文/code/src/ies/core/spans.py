"""Span 数据模型：具有开始/结束时间的执行单元。

Trace 负责重建完整执行过程，Span 描述一个执行单元，Event 记录具体事实。
三者不可混淆。
"""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from ies.core.enums import SpanStatus, SpanType


class Span(BaseModel):
    """执行单元。"""

    model_config = ConfigDict(extra="forbid")

    span_id: str
    trace_id: str
    parent_span_id: str | None = None
    name: str
    span_type: SpanType
    start_time: datetime
    end_time: datetime | None = None
    status: SpanStatus = SpanStatus.RUNNING
    attributes: dict[str, Any] = Field(default_factory=dict)
