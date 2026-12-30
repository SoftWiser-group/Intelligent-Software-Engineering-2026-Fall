"""Normalizer：把 Host / Tool Runtime 接入层的执行记录归一化为统一 Event。

三个采集器各自产出已归一化的 ``Event``；Normalizer 服务于 Host 接入层
（``tool_result.py``），把宿主自己掌握的执行记录（工具调用 / 结果 / 测试结果）
转成统一 Event，与采集器互补、不冒充。
"""

from __future__ import annotations

from datetime import datetime, timezone

from ies.core import Event, EventSource
from ies.core.enums import EventSourceType


class Normalizer:
    """Host 侧事件构造器（持有运行期标识 + 序列号）。"""

    def __init__(
        self,
        *,
        run_id: str,
        session_id: str,
        adapter: str = "host",
        agent_id: str = "host",
        source_type: EventSourceType = EventSourceType.TOOL_RUNTIME,
    ) -> None:
        self.run_id = run_id
        self.session_id = session_id
        self.adapter = adapter
        self.agent_id = agent_id
        self.source_type = source_type
        self._seq = 0

    def event(
        self,
        event_type: str,
        *,
        component: str,
        payload: dict,
        operation_id: str | None = None,
        timestamp: datetime | None = None,
        event_id: str | None = None,
    ) -> Event:
        self._seq += 1
        return Event(
            event_id=event_id or f"{self.run_id}-host-{self._seq:04d}",
            event_type=event_type,
            timestamp=timestamp or datetime.now(timezone.utc),
            session_id=self.session_id,
            run_id=self.run_id,
            trace_id=self.run_id,
            span_id=self.run_id,
            agent_id=self.agent_id,
            source=EventSource(
                adapter=self.adapter,
                component=component,
                source_type=self.source_type,
                operation_id=operation_id,
            ),
            sequence_number=self._seq,
            payload=payload,
        )
