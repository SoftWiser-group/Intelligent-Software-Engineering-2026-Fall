"""证据引用模型：报告 ↔ 原始数据库跳转（开发文档 §7.7）。"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class EvidenceReference(BaseModel):
    """指向 L2 八表中一条原始记录的引用。

    ``record_id`` 必须是真实数据库主键（``change_id`` / ``event_id`` /
    ``risk_id`` / ``mapping_id``），不得使用报告生成时临时编造的编号。
    """

    model_config = ConfigDict(extra="forbid")

    source_type: str      # event / change / mapping / risk / gap
    record_id: str
    table_name: str       # behavior_events / change_records / mapping_records / risk_records
    run_id: str
