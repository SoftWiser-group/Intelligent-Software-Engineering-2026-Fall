"""Context 数据模型：任务目标、约束与执行上下文。

没有上下文，IES 无法判断操作是否合理——事件必须能够关联到对应的任务
上下文（用户需求、约束、授权范围）。
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class SessionContext(BaseModel):
    """一次用户会话的上下文（用户、项目、会话信息）。

    设计文档仅给出高层描述，未展开字段；此处为最小实现。
    """

    model_config = ConfigDict(extra="forbid")

    session_id: str
    user_id: str | None = None
    project_id: str | None = None
    created_at: datetime
    metadata: dict[str, str] = Field(default_factory=dict)


class TaskContext(BaseModel):
    """一次任务的上下文：用户需求、约束、授权范围。

    字段 ``allowed_paths`` / ``restricted_paths`` / ``authorized_operations``
    属于**监督约束**，不应直接等同于最终安全判定（还需考虑任务依赖与动态
    授权）。
    """

    model_config = ConfigDict(extra="forbid")

    context_id: str
    session_id: str
    run_id: str
    project_id: str
    workspace_id: str
    user_request: str
    task_constraints: list[str] = Field(default_factory=list)
    allowed_paths: list[str] = Field(default_factory=list)
    restricted_paths: list[str] = Field(default_factory=list)
    authorized_operations: list[str] = Field(default_factory=list)
    created_at: datetime


class ExecutionContext(BaseModel):
    """执行期间的动态上下文。"""

    model_config = ConfigDict(extra="forbid")

    trace_id: str
    current_agent: str
    current_phase: str | None = None
    current_task: str | None = None
    parent_span_id: str | None = None
    active_operations: list[str] = Field(default_factory=list)
    workspace_snapshot_id: str | None = None
