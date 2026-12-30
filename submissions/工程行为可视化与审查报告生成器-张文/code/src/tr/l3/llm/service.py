"""LLM Service（开发文档 §18.5）：统一组织 Report Writer / Diagram Annotator /
Finding Explainer 三个任务。

设计要点（§18）：
- 三个任务**独立执行、独立失败隔离**：一个失败只标记其自身 status，不阻断其他；
- LLM 关闭（``enabled=False``）时返回 ``UNAVAILABLE`` 状态与空结果，报告/结构图照常生成；
- 结果经 ``LLMCache`` 复用（§18.6）：相同输入 + 相同模型 + 相同提示词版本命中缓存。
"""

from __future__ import annotations

from tr.l3.llm.architecture_organizer import (
    PROMPT_VERSION as ORGANIZE_PROMPT_VERSION,
)
from tr.l3.llm.architecture_organizer import (
    ArchitectureOrganizer,
    build_architecture_summary,
)
from tr.l3.llm.cache import LLMCache
from tr.l3.llm.client import LLMClient
from tr.l3.llm.config import LLMConfig
from tr.l3.llm.diagram_annotator import PROMPT_VERSION as ANNOTATE_PROMPT_VERSION
from tr.l3.llm.diagram_annotator import DiagramAnnotator
from tr.l3.llm.finding_explainer import PROMPT_VERSION as EXPLAIN_PROMPT_VERSION
from tr.l3.llm.finding_explainer import FindingExplainer
from tr.l3.llm.report_writer import PROMPT_VERSION as REPORT_PROMPT_VERSION
from tr.l3.llm.report_writer import ReportWriter
from tr.l3.models.analysis import AnalysisContext
from tr.l3.models.llm import (
    ArchitectureOrganization,
    DiagramAnnotationResult,
    FindingExplanationResult,
    GenerationStatus,
    ReportNarrative,
)
from tr.l3.models.project_model import ProjectGraph

from ies.l2.models import utcnow_iso


class LLMService:
    """组织 LLM 两个任务，产出（叙事, 状态, 注释, 状态）。"""

    def __init__(
        self,
        config: LLMConfig,
        *,
        client: LLMClient | None = None,
        cache: LLMCache | None = None,
    ) -> None:
        self.config = config
        self.cache = cache if cache is not None else LLMCache()
        if client is not None:
            self.client = client
        elif config.enabled:
            self.client = LLMClient.from_config(config)
        else:
            self.client = None

    @property
    def enabled(self) -> bool:
        return self.config.enabled and self.client is not None

    def enrich(
        self,
        context: AnalysisContext,
        graph: ProjectGraph,
    ) -> tuple[ReportNarrative | None, GenerationStatus, DiagramAnnotationResult, GenerationStatus]:
        if not self.enabled:
            return (
                None,
                GenerationStatus(status="UNAVAILABLE"),
                DiagramAnnotationResult(),
                GenerationStatus(status="UNAVAILABLE"),
            )

        narrative, report_status = self._run_report(context)
        annotations, annotate_status = self._run_annotations(context, graph)
        return narrative, report_status, annotations, annotate_status

    def enrich_findings(
        self,
        context: AnalysisContext,
    ) -> tuple[FindingExplanationResult, GenerationStatus]:
        """第三个 LLM 任务（§18）：为 ``context.findings`` 生成解释，独立失败隔离。"""
        if not self.enabled:
            return FindingExplanationResult(), GenerationStatus(status="UNAVAILABLE")
        if not context.findings:
            # 无 finding 可解释不是失败：返回空结果（§18.5 LLM 失败不能阻断报告）。
            return FindingExplanationResult(), GenerationStatus(
                status="SUCCESS", model=self.config.model, generated_at=utcnow_iso()
            )

        key = self.cache.key(
            task="findings",
            model=self.config.model,
            prompt_version=EXPLAIN_PROMPT_VERSION,
            context=context,
        )
        cached = self.cache.get(key)
        if cached is not None:
            return cached, GenerationStatus(
                status="SUCCESS", model=self.config.model, generated_at=utcnow_iso()
            )

        try:
            explainer = FindingExplainer(
                self.client,
                max_tokens=self.config.annotation_max_tokens,
                model_id=self.config.model,
            )
            result = explainer.generate(context)
        except Exception as exc:  # noqa: BLE001 — 失败隔离
            return FindingExplanationResult(), GenerationStatus(
                status="FAILED", model=self.config.model, error=str(exc)
            )

        self.cache.put(key, result)
        return result, GenerationStatus(
            status="SUCCESS", model=self.config.model, generated_at=utcnow_iso()
        )

    def organize_architecture(
        self,
        context: AnalysisContext,
        graph: ProjectGraph,
    ) -> tuple[ArchitectureOrganization | None, GenerationStatus]:
        """第四个 LLM 任务（L3 结构图整理）：把扁平结构归纳为功能模块。

        失败隔离 + 降级：LLM 关闭 / 无实体 / 调用失败 / 校验失败时返回 ``None``，
        由报告回退到程序原始结构图（LLM 只是增强步骤，不成为必要依赖）。
        """
        if not self.enabled:
            return None, GenerationStatus(status="UNAVAILABLE")

        summary = build_architecture_summary(graph, project_name=context.project.name)
        if not summary.entities:
            return None, GenerationStatus(
                status="UNAVAILABLE", model=self.config.model, generated_at=utcnow_iso()
            )

        key = self.cache.key(
            task="architecture",
            model=self.config.model,
            prompt_version=ORGANIZE_PROMPT_VERSION,
            context=summary,
        )
        cached = self.cache.get(key)
        if cached is not None:
            return cached, GenerationStatus(
                status="SUCCESS", model=self.config.model, generated_at=utcnow_iso()
            )

        try:
            organizer = ArchitectureOrganizer(
                self.client, max_tokens=self.config.organization_max_tokens
            )
            result = organizer.generate(summary)
        except Exception as exc:  # noqa: BLE001 — 失败隔离
            return None, GenerationStatus(
                status="FAILED", model=self.config.model, error=str(exc)
            )

        if result is None:
            return None, GenerationStatus(
                status="FAILED", model=self.config.model,
                error="architecture validation failed; fallback to program graph",
            )

        self.cache.put(key, result)
        return result, GenerationStatus(
            status="SUCCESS", model=self.config.model, generated_at=utcnow_iso()
        )

    # --- 内部辅助 ---

    def _run_report(
        self,
        context: AnalysisContext,
    ) -> tuple[ReportNarrative | None, GenerationStatus]:
        key = self.cache.key(
            task="report",
            model=self.config.model,
            prompt_version=REPORT_PROMPT_VERSION,
            context=context,
        )
        cached = self.cache.get(key)
        if cached is not None:
            return cached, GenerationStatus(
                status="SUCCESS", model=self.config.model, generated_at=utcnow_iso()
            )

        try:
            writer = ReportWriter(self.client, max_tokens=self.config.report_max_tokens)
            narrative = writer.generate(context)
        except Exception as exc:  # noqa: BLE001 — 失败隔离
            return None, GenerationStatus(
                status="FAILED", model=self.config.model, error=str(exc)
            )

        self.cache.put(key, narrative)
        return narrative, GenerationStatus(
            status="SUCCESS", model=self.config.model, generated_at=utcnow_iso()
        )

    def _run_annotations(
        self,
        context: AnalysisContext,
        graph: ProjectGraph,
    ) -> tuple[DiagramAnnotationResult, GenerationStatus]:
        key = self.cache.key(
            task="annotations",
            model=self.config.model,
            prompt_version=ANNOTATE_PROMPT_VERSION,
            context=context,
        )
        cached = self.cache.get(key)
        if cached is not None:
            return cached, GenerationStatus(
                status="SUCCESS", model=self.config.model, generated_at=utcnow_iso()
            )

        try:
            annotator = DiagramAnnotator(
                self.client, max_tokens=self.config.annotation_max_tokens
            )
            result = annotator.generate(context, graph.nodes, graph.edges)
        except Exception as exc:  # noqa: BLE001 — 失败隔离
            return DiagramAnnotationResult(), GenerationStatus(
                status="FAILED", model=self.config.model, error=str(exc)
            )

        self.cache.put(key, result)
        return result, GenerationStatus(
            status="SUCCESS", model=self.config.model, generated_at=utcnow_iso()
        )
