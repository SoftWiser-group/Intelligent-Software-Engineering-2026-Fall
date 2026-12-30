"""报告总模型（开发文档 §7.5 / §7.6）。"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from tr.l3.models.change_model import ChangeStatistics
from tr.l3.models.evidence import EvidenceReference
from tr.l3.models.finding import Finding
from tr.l3.models.llm import (
    ArchitectureOrganization,
    DiagramAnnotation,
    FindingExplanation,
    GenerationStatus,
    ReportNarrative,
)
from tr.l3.models.project_model import FileAst, ProjectGraph
from tr.l3.models.statistics_model import DataStatus, ReportOverview, TestSummary
from tr.l3.models.verification import TestResult


class RiskItem(BaseModel):
    """风险 / 关注事项（§7.5）：由 L2 ``risk_records`` 整理，不重新计算。"""

    model_config = ConfigDict(extra="forbid")

    risk_id: str
    category: str
    severity: str     # R1–R4
    status: str       # CONFIRMED / SUSPECTED / UNRESOLVED / REJECTED
    summary: str
    evidence_refs: list[EvidenceReference] = Field(default_factory=list)
    # 风险 → 结构图联动（P9）：L2 risk_records 记下的定位字段，用于 Architecture
    # Explorer 高亮受影响节点。任一字段都可能为空（风险未必落到节点/符号上）。
    change_id: str | None = None
    node_id: str | None = None
    symbol_id: str | None = None


class ReviewReport(BaseModel):
    """工程审查报告总模型（§7.6）。"""

    model_config = ConfigDict(extra="forbid")

    schema_version: str = "2.0"
    run_id: str
    project_id: str
    mode: Literal["project_overview", "agent_review"] = "agent_review"
    overview: ReportOverview
    project_graph: ProjectGraph
    # 文件级 AST（开发文档 §26）：每个源文件一棵结构 AST，供「点击文件名 → 查看 AST」
    # 交互使用；与 project_graph（模块/功能/实体）并列，独立解析、互不影响。
    file_asts: list[FileAst] = Field(default_factory=list)
    changes: ChangeStatistics
    tests: TestSummary
    risks: list[RiskItem] = Field(default_factory=list)
    data_status: dict[str, DataStatus] = Field(default_factory=dict)
    analysis_errors: list[str] = Field(default_factory=list)
    # LLM Enrichment（开发文档 §7.6 / §16）：默认关闭时为 UNAVAILABLE / 空，报告照常生成。
    llm_report: ReportNarrative | None = None
    llm_status: GenerationStatus = Field(default_factory=GenerationStatus)
    annotations: list[DiagramAnnotation] = Field(default_factory=list)
    annotation_status: GenerationStatus = Field(default_factory=GenerationStatus)
    # L3 结构图 LLM 整理（新增）：LLM 归纳出的功能模块总览 + 模块说明 + 关键关系。
    # 为 None 时表示未启用 / 失败 / 校验未通过，报告回退到程序原始结构图。
    architecture_organization: ArchitectureOrganization | None = None
    architecture_organization_status: GenerationStatus = Field(default_factory=GenerationStatus)
    # v3 检测结果（§8/§9/§10 + §11 聚合）：findings 为三领域去重后的统一发现；
    # test_results 为 P5 验证证据适用性；finding_explanations 为 P7 LLM finding 解释。
    findings: list[Finding] = Field(default_factory=list)
    test_results: list[TestResult] = Field(default_factory=list)
    finding_explanations: list[FindingExplanation] = Field(default_factory=list)
    finding_explanation_status: GenerationStatus = Field(default_factory=GenerationStatus)
    generated_at: str
