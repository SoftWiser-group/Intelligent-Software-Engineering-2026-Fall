"""L1 事件 → L2 行为事件（``behavior_events``）的映射。

把 :class:`~ies.core.events.Event`（L1 采集器 / Host 接入层产出）映射为 L2 的
:class:`~ies.l2.models.BehaviorEvent`，落库到 ``behavior_events`` 表。

映射只做字段搬运与轻量索引（``target_path`` / ``command`` / ``exit_code``），
不复制整份原始 payload——原始证据仍由 L1 Evidence Manager 独立保存，
``raw_event_ref`` 只存引用（§5.8.6）。事实与推断不混存：本模块只登记事实
（谁在何时观察到了什么），不做任何风险判断。
"""

from __future__ import annotations

import hashlib
import json
from typing import Any

from ies.core.events import Event
from ies.l2.enums import SourceChannel
from ies.l2.models import BehaviorEvent

# source_channel → 默认 trust_level。
# 依据 §5.8 的「事实与推断不混存」与 L1 独立采集原则：
#   FILESYSTEM / PROCESS / TEST_RUNNER 是 IES 直接观察环境 → DIRECT；
#   HOST / TOOL_RUNTIME 是宿主 / 工具运行时自身掌握的执行记录，IES 未
#   独立重验其效果 → TRANSCRIBED（与 DIRECT 互补但不冒充，见 tool_result 接入层）。
_CHANNEL_TRUST: dict[SourceChannel, str] = {
    SourceChannel.FILESYSTEM: "DIRECT",
    SourceChannel.GIT: "DIRECT",
    SourceChannel.PROCESS: "DIRECT",
    SourceChannel.TEST_RUNNER: "DIRECT",
    SourceChannel.HOST: "TRANSCRIBED",
    SourceChannel.TOOL_RUNTIME: "TRANSCRIBED",
}


def _first(payload: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        value = payload.get(key)
        if value is not None:
            return value
    return None


def payload_hash(payload: dict[str, Any]) -> str:
    """payload 的稳定哈希（排序 + UTF-8）。"""
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def raw_event_ref(event: Event) -> str:
    """L1 原始事件的引用：``audit/<run_id>/behavior_trace.jsonl#<event_id>``。

    JSONL 每行一个 Event，``event_id`` 是行内字段，故用 ``#`` 指向。
    """
    return f"audit/{event.run_id}/behavior_trace.jsonl#{event.event_id}"


def _command(payload: dict[str, Any]) -> str | None:
    cmd = _first(payload, "command", "cmd")
    if isinstance(cmd, list):
        return " ".join(str(part) for part in cmd)
    return cmd


def event_to_behavior_event(event: Event, project_id: str) -> BehaviorEvent:
    """把一条 L1 Event 映射为 L2 BehaviorEvent。

    ``project_id`` 由调用方提供（Event 只带 ``run_id``，归属关系由
    ``agent_runs`` 承载）；``source_channel`` 直接取自
    ``event.source.source_type``。
    """
    channel = SourceChannel(event.source.source_type.value)
    payload = event.payload or {}
    occurred_at = event.timestamp.isoformat()
    observed_at = (
        event.received_at.isoformat() if event.received_at is not None else occurred_at
    )
    return BehaviorEvent(
        event_id=event.event_id,
        project_id=project_id,
        run_id=event.run_id,
        parent_event_id=event.parent_event_id,
        operation_id=event.related_operation_id or event.source.operation_id,
        event_type=event.event_type,
        source_channel=channel,
        actor=event.agent_id,
        target_path=_first(payload, "path", "file", "target_path"),
        command=_command(payload),
        exit_code=payload.get("exit_code"),
        occurred_at=occurred_at,
        observed_at=observed_at,
        sequence_no=event.sequence_number,
        raw_event_ref=raw_event_ref(event),
        payload_hash=payload_hash(payload),
        trust_level=_CHANNEL_TRUST.get(channel),
        payload=payload,
    )
