"""RunContext → StaticAnalysisContext 的装配（§8.3）。

L2 只落库 nodes/symbols，不落库文件内容与依赖/调用边，因此这里按需：
- 重扫工作区得 Final 文件内容（``scan_directory``）；
- 从 Final 内容重建文件级依赖与符号级调用边；
- 从 ``changes`` 派生 changed_files / added_files（相对路径）；
- 合并 Final + Base 节点的 node_id → relative_path（供符号定位文件）。

Base 文件内容 L2 无存储，由调用方显式传入（``base_files``，默认 None = 不可扫描）；
Base 节点/符号由调用方经 ``InputAdapter.load_snapshot`` 取回后传入。
"""

from __future__ import annotations

from typing import Any

from ies.l2.enums import ChangeType
from ies.modules.project_understanding import (
    build_call_graph,
    build_dependency_graph,
    scan_directory,
)
from ies.modules.project_understanding.snapshot import WorkspaceSnapshot
from tr.l3.analysis.static.base import DEFAULT_THRESHOLDS, StaticAnalysisContext


def _scan_files(workspace_root: str) -> dict[str, str]:
    if not workspace_root:
        return {}
    try:
        return scan_directory(workspace_root).snapshot.files
    except Exception:
        return {}


def build_static_context(
    ctx: Any,
    *,
    base_nodes: list[Any] | None = None,
    base_symbols: list[Any] | None = None,
    base_files: dict[str, str] | None = None,
    thresholds: dict[str, int] | None = None,
) -> StaticAnalysisContext:
    """装配静态检测上下文（§8.3）。

    - ``base_nodes`` / ``base_symbols``：Base 快照的节点/符号（可空）。
    - ``base_files``：Base 文件内容；None 表示 Base 不可扫描（L2 不存储）。
    - ``thresholds``：覆盖默认阈值（§17.1）。
    """
    final_files = _scan_files(ctx.workspace_root)

    dependency_edges: list[tuple[str, str]] = []
    call_edges: list[tuple[str, str]] = []
    if final_files:
        snapshot = WorkspaceSnapshot(root=ctx.workspace_root, files=final_files)
        try:
            dependency_edges = list(build_dependency_graph(snapshot).edges)
            call_edges = list(build_call_graph(snapshot).edges)
        except Exception:
            dependency_edges, call_edges = [], []

    node_path = {n.node_id: n.relative_path for n in ctx.nodes}
    for n in (base_nodes or []):
        node_path.setdefault(n.node_id, n.relative_path)

    change_type_by_node = {c.node_id: c.change_type for c in ctx.changes}
    changed_files = {node_path[nid] for nid in change_type_by_node if nid in node_path}
    added_files = {
        node_path[nid] for nid, ct in change_type_by_node.items()
        if ct == ChangeType.ADDED and nid in node_path
    }

    return StaticAnalysisContext(
        workspace_root=ctx.workspace_root,
        scope=ctx.run_id or ctx.final_snapshot_id or ctx.project_id,
        final_files=final_files,
        base_files=base_files,
        final_symbols=list(ctx.symbols),
        base_symbols=list(base_symbols or []),
        node_path=node_path,
        changed_files=changed_files,
        added_files=added_files,
        dependency_edges=dependency_edges,
        call_edges=call_edges,
        thresholds=dict(DEFAULT_THRESHOLDS, **(thresholds or {})),
    )
