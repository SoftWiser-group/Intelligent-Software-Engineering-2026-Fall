"""Analysis Builder（P0 支撑，开发文档 §7.9 / §16.2）：构建 AnalysisContext。

AnalysisContext 是 LLM 的**唯一事实输入**。本 Builder 只做确定性、只读的预处理：
从 RunContext（L2 只读数据）与 ProjectGraph（P0 已建）中整理出项目 / 模块 /
修改 / 测试 / 风险 / 依赖边 / 事件摘要 / 采集缺口，**不含任何 LLM 推断**。

``findings``（P3–P6 规则引擎产出）由流水线注入（P8 接线），本 Builder 只做
透传（默认空列表），使 AnalysisContext 成为含 findings 的唯一事实输入（§18.2）。
"""

from __future__ import annotations

from typing import Any

from ies.l2.enums import MappingType, SourceChannel
from tr.l3.builders import _common
from tr.l3.builders.statistics_builder import StatisticsBuilder
from tr.l3.models.analysis import (
    AnalysisContext,
    ChangeFact,
    ModuleFact,
    ProjectFact,
    RiskFact,
    TestFact,
)
from tr.l3.models.project_model import ProjectGraph


class AnalysisBuilder:
    """构建 AnalysisContext（确定性事实层）。"""

    def build(
        self,
        ctx,
        project_graph: ProjectGraph,
        *,
        findings: list | None = None,
    ) -> AnalysisContext:
        nodes = ctx.final.nodes if ctx.final is not None else []
        symbols = ctx.final.symbols if ctx.final is not None else []
        node_by_id = {n.node_id: n for n in nodes}
        symbol_by_id = {s.symbol_id: s for s in symbols}

        project = self._project_fact(ctx, nodes, project_graph)
        modules = self._module_facts(project_graph)
        changes = self._change_facts(ctx, node_by_id, symbol_by_id)
        tests = self._test_facts(ctx)
        risks = self._risk_facts(ctx)
        dependency_edges = self._dependency_edges(project_graph)
        events_summary = self._events_summary(ctx)
        evidence_gaps = [g.model_dump(mode="json") for g in ctx.evidence_gaps]
        collection_notes = list(getattr(ctx, "collection_notes", []))

        return AnalysisContext(
            project=project,
            modules=modules,
            changes=changes,
            tests=tests,
            risks=risks,
            findings=list(findings or []),
            dependency_edges=dependency_edges,
            events_summary=events_summary,
            evidence_gaps=evidence_gaps,
            collection_notes=collection_notes,
        )

    # --- 内部辅助 ---

    @staticmethod
    def _project_fact(ctx, nodes, graph: ProjectGraph) -> ProjectFact:
        languages = sorted({n.language for n in nodes if n.language})
        module_count = sum(1 for n in graph.nodes if n.get("kind") == "module")
        return ProjectFact(
            name=ctx.project.name,
            language=languages,
            module_count=module_count,
            root_path=ctx.project.workspace_root,
        )

    @staticmethod
    def _module_facts(graph: ProjectGraph) -> list[ModuleFact]:
        modules: list[ModuleFact] = []
        for n in graph.nodes:
            if n.get("kind") != "module":
                continue
            label = n.get("label") or n["id"]
            entities = [
                (child.get("qualified_name") or child.get("label") or "")
                for child in graph.nodes
                if child.get("kind") in ("feature", "entity")
                and child.get("module") == label
            ]
            modules.append(ModuleFact(module_id=n["id"], name=label, entities=entities))
        return modules

    @staticmethod
    def _change_facts(ctx, node_by_id, symbol_by_id) -> list[ChangeFact]:
        # change_id → 目标符号 id 列表（PHYSICAL 修改→符号 关联，与 ChangeBuilder 一致）。
        symbol_ids_by_change: dict[str, list[str]] = {}
        for m in ctx.mappings:
            if (m.mapping_type == MappingType.PHYSICAL
                    and m.source_change_id is not None
                    and m.target_symbol_id is not None):
                symbol_ids_by_change.setdefault(m.source_change_id, []).append(m.target_symbol_id)

        facts: list[ChangeFact] = []
        for c in ctx.changes:
            op = _common.operation_of(c.change_type)
            path = node_by_id[c.node_id].relative_path if c.node_id in node_by_id else ""
            symbol_name = None
            for sid in symbol_ids_by_change.get(c.change_id, []):
                sym = symbol_by_id.get(sid)
                if sym is not None:
                    symbol_name = sym.qualified_name
                    break  # 取第一个命中的符号（确定性）
            diff_summary = f"{op} {path} (+{c.lines_added}/-{c.lines_deleted})".strip()
            facts.append(ChangeFact(
                change_id=c.change_id,
                file_path=path,
                operation=op,
                symbol_name=symbol_name,
                diff_summary=diff_summary,
                evidence_refs=[c.change_id],
            ))
        return facts

    @staticmethod
    def _test_facts(ctx) -> list[TestFact]:
        test_events = [
            e for e in ctx.events
            if e.source_channel == SourceChannel.TEST_RUNNER
            or (e.event_type or "").startswith("test.")
        ]
        facts: list[TestFact] = []
        for e in test_events:
            result = StatisticsBuilder._outcome(e) or "unknown"
            facts.append(TestFact(
                test_id=e.event_id,
                name=e.event_type or e.command or e.event_id,
                result=result,
                executed_at=e.occurred_at,
                evidence_refs=[e.event_id],
            ))
        return facts

    @staticmethod
    def _risk_facts(ctx) -> list[RiskFact]:
        return [
            RiskFact(
                risk_id=r.risk_id,
                category=r.risk_category.value,
                severity=r.severity.value,
                status=r.status.value,
                title=r.title,
                evidence_refs=[r.risk_id],
            )
            for r in ctx.risks
        ]

    @staticmethod
    def _dependency_edges(graph: ProjectGraph) -> list[dict[str, Any]]:
        return [
            {"source": e["source"], "target": e["target"], "kind": e["kind"]}
            for e in graph.edges
            if e.get("kind") in ("depends", "calls")
        ]

    @staticmethod
    def _events_summary(ctx) -> dict[str, Any]:
        by_type: dict[str, int] = {}
        for e in ctx.events:
            by_type[e.event_type] = by_type.get(e.event_type, 0) + 1
        return {"total": len(ctx.events), "by_type": by_type}
