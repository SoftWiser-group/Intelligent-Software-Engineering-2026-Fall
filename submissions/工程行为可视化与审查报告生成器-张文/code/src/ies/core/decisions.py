"""Decision 数据模型：IES 对监督问题采取的处理措施。

Finding 是问题，Decision 是处理方式。一个 Finding 可产生多个 Decision，
也可能随证据变化而更新。Decision 还需独立的执行回执（ExecutionReceipt，
后续阶段实现）以确认宿主环境是否真正执行。
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from ies.core.enums import Action, DecisionStatus


class Decision(BaseModel):
    """统一的监督决策。

    ``requires_human`` 表示是否需要人工确认；``timeout_seconds`` 为可选的
    人工确认超时（仅当 > 0 时生效）。
    """

    model_config = ConfigDict(extra="forbid")

    decision_id: str
    run_id: str
    finding_ids: list[str] = Field(default_factory=list)
    action: Action
    reason: str
    target_operation_id: str | None = None
    requires_human: bool = False
    timeout_seconds: int | None = Field(default=None, gt=0)
    expires_at: datetime | None = None
    status: DecisionStatus = DecisionStatus.PENDING
    created_at: datetime
