"""Operation 数据模型：区分「已经发生的事件」与「尚未执行的操作」。

Event 描述已发生的事实；Operation 描述尚未执行的操作提案（ActionProposal），
用于事前检查（路径 B）。真正的实时拦截必须在操作发生前检查 Operation，
而不是在收到 ``file.modified`` 事件后再返回 ``BLOCK``——那时文件可能已经被
修改了。

.. note::
    ``operation_type`` 设计为开放的 ``str``（参考 enums.OperationType），
    与 ``Event.event_type`` 保持一致的可扩展策略。
"""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from ies.core.enums import OperationStatus


class Operation(BaseModel):
    """统一的操作提案（亦称作 ActionProposal）。

    ``operation_id`` 是幂等去重的关键：同一个操作重试时不得产生重复审批或
    相互冲突的决策。
    """

    model_config = ConfigDict(extra="forbid")

    operation_id: str
    operation_type: str
    target: str
    parameters: dict[str, Any] = Field(default_factory=dict)
    requested_by: str
    context_id: str
    proposed_at: datetime
    execution_event_ids: list[str] = Field(default_factory=list)
    status: OperationStatus = OperationStatus.PROPOSED
