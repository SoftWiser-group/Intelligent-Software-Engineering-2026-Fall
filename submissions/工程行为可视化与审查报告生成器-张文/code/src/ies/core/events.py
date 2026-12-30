"""Event 数据模型：描述 Agent 执行过程中发生的**事实**。

Event 只记录事实，不做行为正确性判断——例如 ``file.modified`` 只表示文件
发生了修改，不意味着存在风险；风险判断交由 Operational Safety 模块。
"""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from ies.core.enums import EventSourceType


class EventSource(BaseModel):
    """事件来源描述。

    ``source_type`` 区分采集通道（HOST / 工具运行时 / 文件系统 / 进程 / 测试
    执行器），``adapter`` / ``component`` 区分具体接入点。
    """

    model_config = ConfigDict(extra="forbid")

    adapter: str
    component: str
    source_type: EventSourceType = EventSourceType.HOST
    operation_id: str | None = None


class Event(BaseModel):
    """统一的 Agent 事件模型。

    说明：``event_id`` 采用 ``str``（而非 UUID）以兼容人类可读 ID（如
    ``evt-001``），与 Context / Evidence / Finding / Decision 的 ID 风格
    保持一致；仍要求全局唯一，供幂等去重使用。
    """

    model_config = ConfigDict(extra="forbid")

    event_id: str
    schema_version: str = "1.0"
    event_type: str
    timestamp: datetime
    received_at: datetime | None = None
    session_id: str
    run_id: str
    trace_id: str
    span_id: str
    parent_span_id: str | None = None
    parent_event_id: str | None = None
    agent_id: str
    source: EventSource
    sequence_number: int | None = Field(default=None, ge=0)
    payload: dict[str, Any] = Field(default_factory=dict)
    context_id: str | None = None
    evidence_refs: list[str] = Field(default_factory=list)
    causation_id: str | None = None
    related_operation_id: str | None = None
