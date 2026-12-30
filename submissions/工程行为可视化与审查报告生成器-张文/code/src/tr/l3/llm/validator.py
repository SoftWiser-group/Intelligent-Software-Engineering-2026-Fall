"""LLM 输出校验（开发文档 §16.5）：把不可信 LLM 输出清洗为可追溯、不越界的结果。

校验规则（§16.5）：
- ``evidence_refs`` 只保留事实里真实存在的 change_id / test_id / risk_id；
- 注释的 ``node_id`` 必须存在于结构图；未知 node_id 的注释丢弃；
- ``confidence`` 超出 [0, 1] 视为校验失败，丢弃该条注释；
- ``related_node_ids`` 只保留结构图内的节点（关系推断仅作注释，不写回图结构）。
"""

from __future__ import annotations

from tr.l3.models.analysis import AnalysisContext
from tr.l3.models.llm import (
    DiagramAnnotation,
    DiagramAnnotationResult,
    FindingExplanationResult,
    ReportNarrative,
)
from tr.l3.models.finding import Finding


class Validator:
    """对一份 AnalysisContext 的 LLM 产出做真实性 / 边界校验。"""

    def __init__(
        self,
        context: AnalysisContext,
        *,
        node_ids: set[str] | None = None,
    ) -> None:
        self.context = context
        self.node_ids = node_ids if node_ids is not None else set()
        self.valid_refs = self._valid_evidence_refs(context)

    @staticmethod
    def _valid_evidence_refs(context: AnalysisContext) -> set[str]:
        refs: set[str] = set()
        refs.update(c.change_id for c in context.changes)
        refs.update(t.test_id for t in context.tests)
        refs.update(r.risk_id for r in context.risks)
        return refs

    def _clean_refs(self, refs: list[str]) -> list[str]:
        return [r for r in refs if r in self.valid_refs]

    def validate_report(self, narrative: ReportNarrative) -> ReportNarrative:
        """剔除报告文字里不存在的证据引用（§16.5）。"""
        groups = (
            narrative.change_overview,
            narrative.module_summaries,
            narrative.risk_explanations,
            narrative.review_points,
        )
        for group in groups:
            for block in group:
                block.evidence_refs = self._clean_refs(block.evidence_refs)
        return narrative

    def validate_annotations(self, result: DiagramAnnotationResult) -> DiagramAnnotationResult:
        """丢弃越界注释、剔除无效引用（§16.5）。"""
        kept: list[DiagramAnnotation] = []
        for a in result.annotations:
            if a.node_id not in self.node_ids:
                continue  # 未知 node_id → 丢弃
            if not (0.0 <= a.confidence <= 1.0):
                continue  # confidence 越界 → 校验失败，丢弃
            a.evidence_refs = self._clean_refs(a.evidence_refs)
            a.related_node_ids = [n for n in a.related_node_ids if n in self.node_ids]
            kept.append(a)
        return DiagramAnnotationResult(annotations=kept)

    def validate_findings(
        self,
        result: FindingExplanationResult,
        findings: list[Finding],
    ) -> FindingExplanationResult:
        """丢弃未知 finding_id 的解释，剔除该 finding 证据之外的白名单引用（§18.5）。"""
        evidence_by_id = {
            f.finding_id: {r.record_id for r in f.evidence_refs} for f in findings
        }
        kept = []
        for e in result.explanations:
            valid = evidence_by_id.get(e.finding_id)
            if valid is None:
                continue  # finding_id 不在输入中 → 丢弃
            e.evidence_refs = [r for r in e.evidence_refs if r in valid]
            kept.append(e)
        return FindingExplanationResult(explanations=kept)
