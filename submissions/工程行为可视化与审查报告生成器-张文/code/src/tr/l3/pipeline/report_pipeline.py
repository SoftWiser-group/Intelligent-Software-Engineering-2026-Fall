"""Report Pipeline：编排所有 Builder，组装 ReviewReport（开发文档 §5.1 / §7.6）。

失败隔离（§5.2）：单个 Builder 失败时记录到 ``analysis_errors``，用最小默认值
填充对应字段，不阻断整份报告；``data_status`` 逐段标记 AVAILABLE / UNAVAILABLE / FAILED。
"""

from __future__ import annotations

from ies.l2.models import utcnow_iso
from tr.l3.builders.analysis_builder import AnalysisBuilder
from tr.l3.builders.change_builder import ChangeBuilder
from tr.l3.builders.dependency_builder import DependencyBuilder
from tr.l3.builders.file_ast_builder import FileAstBuilder
from tr.l3.builders.project_builder import ProjectBuilder
from tr.l3.builders.risk_organizer import RiskOrganizer
from tr.l3.builders.statistics_builder import StatisticsBuilder
from tr.l3.llm.config import LLMConfig
from tr.l3.llm.service import LLMService
from tr.l3.models.change_model import ChangeStatistics
from tr.l3.models.llm import GenerationStatus
from tr.l3.models.project_model import ProjectGraph
from tr.l3.models.report_model import ReviewReport
from tr.l3.models.statistics_model import DataStatus, ReportOverview, TestSummary
from tr.l3.reader.run_reader import RunContext


class ReportPipeline:
    """把一次 RunContext 组装为完整 ReviewReport。

    LLM Enrichment（§16）默认关闭：``llm_service`` 缺省时按 ``TR_LLM_*`` 环境变量
    惰性创建（默认 ``enabled=False``），报告与结构图照常生成；测试可注入
    ``LLMService``（含 FakeProvider）走离线路径。
    """

    def __init__(self, *, llm_service: LLMService | None = None) -> None:
        self.project_builder = ProjectBuilder()
        self.dependency_builder = DependencyBuilder()
        self.file_ast_builder = FileAstBuilder()
        self.change_builder = ChangeBuilder()
        self.statistics_builder = StatisticsBuilder()
        self.risk_organizer = RiskOrganizer()
        self.analysis_builder = AnalysisBuilder()
        self.llm_service = llm_service

    def build(self, ctx: RunContext, *, detection=None) -> ReviewReport:
        """组装 ReviewReport。

        ``detection``（:class:`~tr.l3.analysis.pipeline.DetectionResult`）为可选注入：
        P3–P6 检测产物（findings / test_results）。未传入时报告不含检测结果，
        仍照常生成（§16 失败隔离）。
        """
        errors: list[str] = list(ctx.analysis_errors)
        failed: set[str] = set()
        findings = list(detection.findings) if detection is not None else []
        test_results = list(detection.test_results) if detection is not None else []

        try:
            project_graph = self.project_builder.build(ctx)
        except Exception as exc:  # 失败隔离
            project_graph = ProjectGraph()
            failed.add("project_graph")
            errors.append(f"project_graph: {exc}")

        # P3：依赖 / 调用边（重扫工作区），失败不影响结构图本身。
        try:
            project_graph = self.dependency_builder.build(ctx, project_graph)
        except Exception as exc:
            errors.append(f"dependencies: {exc}")

        try:
            changes = self.change_builder.build(ctx)
        except Exception as exc:
            changes = ChangeStatistics()
            failed.add("changes")
            errors.append(f"changes: {exc}")

        try:
            overview, tests = self.statistics_builder.build(ctx)
        except Exception as exc:
            overview = ReportOverview(project_name=ctx.project.name, run_id=ctx.run_id)
            tests = TestSummary(data_status="FAILED")
            failed.add("statistics")
            errors.append(f"statistics: {exc}")

        try:
            risks = self.risk_organizer.build(ctx)
        except Exception as exc:
            risks = []
            failed.add("risks")
            errors.append(f"risks: {exc}")

        # 文件级 AST（§26）：逐文件确定性解析，失败不影响其他字段。
        try:
            file_asts = self.file_ast_builder.build(ctx)
        except Exception as exc:
            file_asts = []
            errors.append(f"file_asts: {exc}")

        # LLM Enrichment（§16）：确定性 AnalysisContext（含 findings）+ 四个独立 LLM 任务。
        try:
            analysis = self.analysis_builder.build(ctx, project_graph, findings=findings)
            (
                llm_report, llm_status, annotations, annotation_status,
                explanations, explain_status, organization, org_status,
            ) = self._enrich(analysis, project_graph)
        except Exception as exc:
            llm_report = None
            llm_status = GenerationStatus(status="FAILED", error=f"llm_enrichment: {exc}")
            annotations = None
            annotation_status = GenerationStatus(status="FAILED", error=f"llm_enrichment: {exc}")
            explanations = None
            explain_status = GenerationStatus(status="FAILED", error=f"llm_enrichment: {exc}")
            organization = None
            org_status = GenerationStatus(status="FAILED", error=f"llm_enrichment: {exc}")
            errors.append(f"llm_enrichment: {exc}")

        return ReviewReport(
            run_id=ctx.run_id,
            project_id=ctx.project_id,
            mode="agent_review",
            overview=overview,
            project_graph=project_graph,
            file_asts=file_asts,
            changes=changes,
            tests=tests,
            risks=risks,
            llm_report=llm_report,
            llm_status=llm_status,
            annotations=annotations.annotations if annotations is not None else [],
            annotation_status=annotation_status,
            architecture_organization=organization,
            architecture_organization_status=org_status,
            findings=findings,
            test_results=test_results,
            finding_explanations=[] if explanations is None else list(explanations.explanations),
            finding_explanation_status=explain_status,
            data_status=self._data_status(ctx, failed, tests),
            analysis_errors=errors,
            generated_at=utcnow_iso(),
        )

    def _enrich(self, analysis, graph: ProjectGraph):
        """惰性创建 LLM Service 并执行四个任务；默认关闭时返回 UNAVAILABLE。"""
        service = self.llm_service or LLMService(LLMConfig.from_env())
        narrative, report_status, annotations, annotate_status = service.enrich(analysis, graph)
        explanations, explain_status = service.enrich_findings(analysis)
        organization, org_status = service.organize_architecture(analysis, graph)
        return (
            narrative, report_status, annotations, annotate_status,
            explanations, explain_status, organization, org_status,
        )

    @staticmethod
    def _data_status(
        ctx: RunContext,
        failed: set[str],
        tests: TestSummary,
    ) -> dict[str, DataStatus]:
        status: dict[str, DataStatus] = {"overview": "AVAILABLE"}

        if "project_graph" in failed:
            status["project_graph"] = "FAILED"
        elif ctx.final is None:
            status["project_graph"] = "UNAVAILABLE"
        else:
            status["project_graph"] = "AVAILABLE"

        if "changes" in failed:
            status["changes"] = "FAILED"
        elif ctx.base is None or ctx.final is None:
            status["changes"] = "UNAVAILABLE"
        else:
            status["changes"] = "AVAILABLE"

        if "statistics" in failed:
            status["tests"] = "FAILED"
        else:
            status["tests"] = tests.data_status

        if "risks" in failed:
            status["risks"] = "FAILED"
        elif not ctx.risks:
            status["risks"] = "UNAVAILABLE"
        else:
            status["risks"] = "AVAILABLE"

        return status
