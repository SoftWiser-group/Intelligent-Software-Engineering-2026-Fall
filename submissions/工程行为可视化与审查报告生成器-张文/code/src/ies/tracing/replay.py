"""轨迹重建（P1 验收目标 4）：重建 Agent 的完整行为轨迹。

把一串 Event 按时间排成一条行为时间线，供人工复核执行顺序，也支撑按文件 /
操作查询历史行为。IES 只重建**独立采集到的行为事实**，不做意图/行为的双轨
对齐（该线路已在 V2.0 中移除）。
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from ies.core import Event

# 提取「目标对象」时优先尝试的 payload 键。
_TARGET_KEYS = ("path", "file", "command", "tool", "name", "target")


class ReplayEntry(BaseModel):
    """轨迹时间线中的一条记录。"""

    model_config = ConfigDict(extra="forbid")

    timestamp: datetime
    event_id: str
    event_type: str
    operation_id: str | None = None
    source_type: str | None = None
    adapter: str | None = None
    process_id: int | None = None
    target: str | None = None
    summary: str = ""


def _target(event: Event) -> str | None:
    for key in _TARGET_KEYS:
        val = event.payload.get(key)
        if isinstance(val, str):
            return val
    return None


def _process_id(event: Event) -> int | None:
    pid = event.payload.get("pid")
    return pid if isinstance(pid, int) else None


def _summary(event: Event) -> str:
    parts = [event.event_type]
    target = _target(event)
    if target:
        parts.append(target)
    result = event.payload.get("result") or event.payload.get("summary")
    if isinstance(result, str):
        parts.append(f"-> {result}")
    return " ".join(parts)


def replay_trace(events: list[Event]) -> list[ReplayEntry]:
    """把事件按时间顺序重建成单条行为时间线。"""
    entries = [
        ReplayEntry(
            timestamp=e.timestamp,
            event_id=e.event_id,
            event_type=e.event_type,
            operation_id=e.source.operation_id or e.related_operation_id,
            source_type=e.source.source_type,
            adapter=e.source.adapter,
            process_id=_process_id(e),
            target=_target(e),
            summary=_summary(e),
        )
        for e in events
    ]
    return sorted(entries, key=lambda x: x.timestamp)


def events_for_file(events: list[Event], path: str) -> list[Event]:
    """查询某个文件的全部操作事件（读取 / 修改 / 创建 / 删除）。"""
    return [
        e
        for e in events
        if e.payload.get("path") == path or e.payload.get("file") == path
    ]


def events_for_operation(events: list[Event], operation_id: str) -> list[Event]:
    """查询某个操作关联的全部事件。"""
    return [
        e
        for e in events
        if e.source.operation_id == operation_id or e.related_operation_id == operation_id
    ]
