"""Dependency Builder：为 ProjectGraph 补充依赖 / 调用边（§5.1 / §6.1 / §8.2）。

L2 八表只落库 nodes/symbols，**不落库文件内容与依赖/调用边**。因此依赖关系需
**按需重扫工作区**（``ctx.project.workspace_root``）重建：

- 文件级依赖（``build_dependency_graph``）→ 模块间 ``depends`` 边；
- 符号级调用（``build_call_graph``）→ 符号间 ``calls`` 边。

只读、best-effort：工作区缺失、扫描失败或符号无法对应时静默跳过，由 Pipeline
统一记 ``analysis_errors``，不阻断结构图本身。
"""

from __future__ import annotations

from typing import Any

from ies.modules.project_understanding import (
    build_call_graph,
    build_dependency_graph,
    scan_directory,
)
from tr.l3.builders import _common
from tr.l3.models.project_model import ProjectGraph


class DependencyBuilder:
    """把文件依赖 / 符号调用映射为 ProjectGraph 的跨层边。"""

    def build(self, ctx, graph: ProjectGraph) -> ProjectGraph:
        if not graph.nodes or not graph.edges:
            return graph  # 结构图为空（如 final 快照缺失），无节点可挂边。

        workspace = ctx.project.workspace_root
        if not workspace:
            return graph

        # 重扫工作区（文件内容只在磁盘上，L2 不持久化）。
        snapshot = scan_directory(workspace).snapshot
        root = _common.root_name(ctx.final.nodes, ctx.project.name)

        module_node_by_label = {
            n["label"]: n["id"] for n in graph.nodes if n["kind"] == "module"
        }
        qname_to_node = {
            n["qualified_name"]: n["id"]
            for n in graph.nodes
            if n["kind"] in ("feature", "entity") and n.get("qualified_name")
        }

        new_edges: list[dict[str, Any]] = []

        # 文件依赖 → 模块 depends 边（仅跨模块）。
        for src_file, dst_file in build_dependency_graph(snapshot).edges:
            src = module_node_by_label.get(_common.module_label(src_file, root))
            dst = module_node_by_label.get(_common.module_label(dst_file, root))
            if src is not None and dst is not None and src != dst:
                new_edges.append({"source": src, "target": dst, "kind": "depends"})

        # 符号调用 → calls 边（仅命中本项目符号）。
        for caller, callee in build_call_graph(snapshot).edges:
            src = qname_to_node.get(caller)
            dst = qname_to_node.get(callee)
            if src is not None and dst is not None and src != dst:
                new_edges.append({"source": src, "target": dst, "kind": "calls"})

        seen = {(e["source"], e["target"], e["kind"]) for e in graph.edges}
        deduped = [
            e for e in new_edges
            if (e["source"], e["target"], e["kind"]) not in seen
        ]
        return ProjectGraph(nodes=graph.nodes, edges=graph.edges + deduped)
