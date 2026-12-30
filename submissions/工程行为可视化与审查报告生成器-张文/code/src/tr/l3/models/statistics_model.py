"""L3 统计模型：数据状态、报告概览、测试汇总（开发文档 §7.1 / §7.4）。"""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict


class DataStatus(StrEnum):
    """数据段状态（§6.2 / §12.1）。

    AVAILABLE 完整 / PARTIAL 部分 / UNAVAILABLE 未采集 / FAILED 失败。
    """

    AVAILABLE = "AVAILABLE"
    PARTIAL = "PARTIAL"
    UNAVAILABLE = "UNAVAILABLE"
    FAILED = "FAILED"


class ReportOverview(BaseModel):
    """报告概览（§7.1）：Run 元信息 + 修改 / 事件 / 风险计数。"""

    model_config = ConfigDict(extra="forbid")

    project_name: str
    run_id: str
    started_at: str | None = None
    finished_at: str | None = None
    total_events: int = 0
    modified_files: int = 0
    added_files: int = 0
    deleted_files: int = 0
    modified_entities: int = 0
    risk_count: int = 0


class TestSummary(BaseModel):
    """测试汇总（§7.4）。无测试事件时 ``data_status=UNAVAILABLE``，而非 0% 通过率。"""

    model_config = ConfigDict(extra="forbid")

    total: int = 0
    passed: int = 0
    failed: int = 0
    skipped: int = 0
    unknown: int = 0
    data_status: DataStatus = "UNAVAILABLE"
