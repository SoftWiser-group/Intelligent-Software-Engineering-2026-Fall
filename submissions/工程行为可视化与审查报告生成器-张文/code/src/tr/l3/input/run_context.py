"""RunContext（开发文档 §6.2）：Input Adapter 对一次分析的统一只读输入。

相对 v2 的 ``reader/run_reader.py``，v3 RunContext 的关键变化：

- 显式 ``mode``（PROJECT_OVERVIEW / AGENT_REVIEW，§6.1）；
- 结构扁平化：``nodes`` / ``symbols`` 直接列出（final / current 快照内容），
  base / final 只保留 ``*_snapshot_id`` 指针，base 结构由 :class:`InputAdapter`
  的 ``load_snapshot`` 按需加载（§5.2 snapshot_loader / §8.5）；
- ``data_status`` 逐段标记 AVAILABLE / UNAVAILABLE / FAILED，区分「查询成功但
  结果为空」与「读取失败」（§6.3）；
- ``task_context`` 可空（L2 八表未持久化任务上下文，可外部注入，§6.3 note 7）。
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from ies.core.context import TaskContext
from ies.core.gaps import EvidenceGap
from ies.l2.models import (
    BehaviorEvent,
    ChangeRecord,
    MappingRecord,
    Project,
    ProjectNode,
    ProjectSymbol,
    RiskRecord,
)
from tr.l3.models.statistics_model import DataStatus


class RunNotFoundError(LookupError):
    """请求的 ``run_id``（或其所属 project）不存在。"""


class ProjectNotFoundError(LookupError):
    """请求的 ``project_id`` 不存在。"""


class RunContext(BaseModel):
    """一次分析（Project Overview 或 Agent Review）的完整只读输入（§6.2）。

    字段全部来自 L2 八表的只读查询；``data_status`` 逐段记录读取状态，读取失败
    不抛异常、不吞成空列表，而是标 ``FAILED``。
    """

    model_config = ConfigDict(extra="forbid")

    project_id: str
    run_id: str | None
    mode: Literal["PROJECT_OVERVIEW", "AGENT_REVIEW"]

    workspace_root: str
    base_snapshot_id: str | None
    final_snapshot_id: str | None

    project: Project
    task_context: TaskContext | None = None

    nodes: list[ProjectNode] = Field(default_factory=list)
    symbols: list[ProjectSymbol] = Field(default_factory=list)
    events: list[BehaviorEvent] = Field(default_factory=list)
    changes: list[ChangeRecord] = Field(default_factory=list)
    mappings: list[MappingRecord] = Field(default_factory=list)
    risks: list[RiskRecord] = Field(default_factory=list)

    data_status: dict[str, DataStatus] = Field(default_factory=dict)
    evidence_gaps: list[EvidenceGap] = Field(default_factory=list)
