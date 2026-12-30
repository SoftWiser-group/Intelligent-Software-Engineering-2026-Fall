"""RunContext → BehaviorAnalysisContext 的装配（§9）。

行为检测输入几乎全部来自 L2（events / changes），只需补：
- Base 节点（判断「Base 已存在」），由调用方经 ``InputAdapter.load_snapshot`` 取回；
- node_id → relative_path 映射（把 change.node_id 解析为路径）。
"""

from __future__ import annotations

from typing import Any

from tr.l3.analysis.behavior.base import DEFAULT_THRESHOLDS, BehaviorAnalysisContext


def merge_thresholds(
    defaults: dict[str, Any],
    override: dict[str, Any] | None,
) -> dict[str, Any]:
    """深合并阈值：override 只覆盖给出的键，其余沿用默认值。"""
    merged: dict[str, Any] = {}
    for k, v in defaults.items():
        merged[k] = dict(v) if isinstance(v, dict) else v
    for k, v in (override or {}).items():
        if isinstance(v, dict) and isinstance(merged.get(k), dict):
            merged[k] = {**merged[k], **v}
        else:
            merged[k] = v
    return merged


def build_behavior_context(
    ctx: Any,
    *,
    base_nodes: list[Any] | None = None,
    thresholds: dict[str, Any] | None = None,
) -> BehaviorAnalysisContext:
    """装配行为检测上下文（§9）。"""
    node_path = {n.node_id: n.relative_path for n in ctx.nodes}
    for n in (base_nodes or []):
        node_path.setdefault(n.node_id, n.relative_path)

    return BehaviorAnalysisContext(
        scope=ctx.run_id or ctx.project_id,
        workspace_root=ctx.workspace_root,
        events=list(ctx.events),
        changes=list(ctx.changes),
        task_context=ctx.task_context,
        base_nodes=list(base_nodes or []),
        node_path=node_path,
        thresholds=merge_thresholds(DEFAULT_THRESHOLDS, thresholds),
    )
