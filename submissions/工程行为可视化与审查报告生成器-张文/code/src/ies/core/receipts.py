"""ExecutionReceipt 数据模型：宿主环境对监督决策执行结果的回执。

Decision 只是 IES 发出的「处理决定」；宿主是否真正执行，必须通过回执反馈。
``ACKNOWLEDGED`` 只表示宿主**收到**决策，不表示操作已被阻止——真正是否阻止，
由本回执的 ``executed`` 确认（见《开发文档.md》§3.5 / §3.6）。
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ExecutionReceipt(BaseModel):
    """决策执行回执。

    ``executed`` 为 True 表示宿主执行了决策（例如阻止了操作），False 表示
    宿主拒绝执行。
    """

    model_config = ConfigDict(extra="forbid")

    receipt_id: str
    decision_id: str
    operation_id: str | None = None
    executed: bool
    result: str
    error: str | None = None
    executed_at: datetime
