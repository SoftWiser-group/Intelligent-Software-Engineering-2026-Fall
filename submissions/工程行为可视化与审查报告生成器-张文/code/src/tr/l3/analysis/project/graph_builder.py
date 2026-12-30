"""Graph Builder（P2）：为 ArchitectureGraph 补充依赖 / 调用边（§12.3）。

L2 八表只落库 nodes/symbols，**不落库文件内容与依赖/调用边**，因此依赖关系需
按需重扫工作区（``ctx.workspace_root``）重建：

- 文件级依赖（``build_dependency_graph``）→ 模块间 ``DEPENDS_ON`` 边；
- 符号级调用（``build_call_graph``）→ 符号间 ``CALLS`` 边。

只读、best-effort：工作区缺失、扫描失败或符号无法对应时静默跳过；不产生
``IMPACTS`` / ``RISK_LINK`` 边（P3/P6），也**不**让 LLM 生成依赖/调用边（§12.3）。
"""

from __future__ import annotations

from typing import Any

from ies.modules.project_understanding import (
    build_call_graph,
    build_dependency_graph,
    scan_directory,
)
from tr.l3.builders import _common
from tr.l3.models.architecture import ArchitectureGraph, GraphEdge


class GraphBuilder:
    """把文件依赖 / 符号调用映射为 ArchitectureGraph 的跨层边。"""

    def build(self, ctx: Any, graph: ArchitectureGraph) -> ArchitectureGraph:
        if not graph.nodes:
            return graph  # 结构图为空（快照缺失），无节点可挂边。

        workspace = ctx.workspace_root
        if not workspace:
            return graph

        # 重扫工作区（文件内容只在磁盘上，L2 不持久化）。
        snapshot = scan_directory(workspace).snapshot
        root = _common.root_name(ctx.nodes, ctx.project.name)

        module_node_by_label = {
            n.label: n.id for n in graph.nodes if n.node_type == "MODULE"
        }
        qname_to_node = {s.qualified_name: s.symbol_id for s in ctx.symbols}

        new_edges: list[GraphEdge] = []

        for src_file, dst_file in build_dependency_graph(snapshot).edges:
            src = module_node_by_label.get(_common.module_label(src_file, root))
            dst = module_node_by_label.get(_common.module_label(dst_file, root))
            if src is not None and dst is not None and src != dst:
                new_edges.append(GraphEdge(
                    id=f"DEPENDS_ON:{src}->{dst}", source=src, target=dst,
                    relation="DEPENDS_ON", evidence_type="AST",
                ))

        for caller, callee in build_call_graph(snapshot).edges:
            src = qname_to_node.get(caller)
            dst = qname_to_node.get(callee)
            if src is not None and dst is not None and src != dst:
                new_edges.append(GraphEdge(
                    id=f"CALLS:{src}->{dst}", source=src, target=dst,
                    relation="CALLS", evidence_type="AST",
                ))

        seen = {(e.source, e.target, e.relation) for e in graph.edges}
        deduped = [
            e for e in new_edges
            if (e.source, e.target, e.relation) not in seen
        ]
        return ArchitectureGraph(
            nodes=graph.nodes,
            edges=graph.edges + deduped,
            layout=graph.layout,
            data_status=graph.data_status,
        )
