"""EvidenceGap 数据模型：采集能力无法观测到的情况。

采集器必须把「看不到的操作」显式记录为缺口，而不是静默忽略或编造，以便
下游（M1 规则、报告）区分「没有发生」与「发生了但没采到」。缺口类别由
``ies.core.enums.GapType`` 定义。
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from ies.core.enums import GapType


class EvidenceGap(BaseModel):
    """一次采集缺口：当前采集方式无法直接观测到的事件或状态。"""

    model_config = ConfigDict(extra="forbid")

    gap_id: str
    run_id: str
    gap_type: GapType
    description: str
    related_refs: list[str] = Field(default_factory=list)
    detected_at: datetime
    resolvable: bool = False
