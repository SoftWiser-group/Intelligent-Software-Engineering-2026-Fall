"""操作事件与实际操作结果的关联（P1）。

把原始 Event 序列归一并关联成 ``ActionRecord``：文件操作是原子事件（动作与
结果合一），命令/工具操作则需要把 request（``tool.called`` /
``command.requested``）与 result（``tool.completed/failed``、
``command.executed/failed``）按 ``operation_id`` 配对，以确定成功/失败。

这一结果供 M1 行为监督的异常规则使用（命令/工具操作按 operation_id 配对确定成功/失败）。
"""

from pydantic import BaseModel, ConfigDict, Field

from ies.core import Event

# 文件操作：动作即结果，无需配对。
_FILE_OPS = {
    "file.read": "file_read",
    "file.created": "file_write",
    "file.modified": "file_write",
    "file.deleted": "file_delete",
}

# 命令/工具：request -> result 配对。
_REQUEST_OPS = {
    "tool.called": "tool_call",
    "tool.call_started": "tool_call",
    "command.requested": "command_exec",
}
_RESULT_OPS = {
    "tool.completed": True,
    "tool.call_completed": True,
    "tool.failed": False,
    "command.executed": True,
    "command.failed": False,
}


class ActionRecord(BaseModel):
    """归一化后的操作记录：供 M1 规则消费的统一视角。"""

    model_config = ConfigDict(extra="forbid")

    operation_id: str
    operation_type: str
    target: str | None = None
    agent_id: str | None = None
    event_id: str
    succeeded: bool | None = None
    evidence_refs: list[str] = Field(default_factory=list)


def _op_id(event: Event) -> str:
    return event.source.operation_id or event.event_id


def _extract_target(event: Event, operation_type: str) -> str | None:
    payload = event.payload
    if operation_type in ("file_read", "file_write", "file_delete"):
        return payload.get("path")
    if operation_type == "command_exec":
        return payload.get("command") or payload.get("target")
    if operation_type == "tool_call":
        return payload.get("tool") or payload.get("name") or payload.get("target")
    return payload.get("target")


def normalize_and_correlate(events: list[Event]) -> list[ActionRecord]:
    """归一化并关联事件，输出按操作视角的 ActionRecord 列表。"""
    actions: list[ActionRecord] = []
    requests: dict[str, Event] = {}
    results: dict[str, tuple[Event, bool]] = {}

    for ev in events:
        et = ev.event_type
        if et in _FILE_OPS:
            op_type = _FILE_OPS[et]
            actions.append(
                ActionRecord(
                    operation_id=_op_id(ev),
                    operation_type=op_type,
                    target=_extract_target(ev, op_type),
                    agent_id=ev.agent_id,
                    event_id=ev.event_id,
                    succeeded=None,
                    evidence_refs=list(ev.evidence_refs),
                )
            )
        elif et in _REQUEST_OPS:
            requests[_op_id(ev)] = ev
        elif et in _RESULT_OPS:
            results[_op_id(ev)] = (ev, _RESULT_OPS[et])

    for op_id, req in requests.items():
        result = results.get(op_id)
        op_type = _REQUEST_OPS[req.event_type]
        actions.append(
            ActionRecord(
                operation_id=op_id,
                operation_type=op_type,
                target=_extract_target(req, op_type),
                agent_id=req.agent_id,
                event_id=req.event_id,
                succeeded=result[1] if result else None,
                evidence_refs=list(result[0].evidence_refs if result else req.evidence_refs),
            )
        )
    return actions
