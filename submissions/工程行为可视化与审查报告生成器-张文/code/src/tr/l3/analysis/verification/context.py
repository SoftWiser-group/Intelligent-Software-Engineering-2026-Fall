"""验证分析的上下文与结果（开发文档 §10，★ P5）。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from tr.l3.models.finding import Finding
from tr.l3.models.verification import TestResult


@dataclass
class VerificationContext:
    """验证分析输入：测试事件 + 修改记录 + node_id→path 映射。"""

    scope: str = ""                       # run_id
    events: list[Any] = field(default_factory=list)
    changes: list[Any] = field(default_factory=list)
    node_path: dict[str, str] = field(default_factory=dict)
    snapshot_binding: str | None = None   # final_snapshot_id


@dataclass
class VerificationResult:
    """验证分析输出：测试结果（含适用性）+ VERIFICATION_GAP 发现 + 可用性状态。"""

    test_results: list[TestResult] = field(default_factory=list)
    findings: list[Finding] = field(default_factory=list)
    data_status: dict[str, str] = field(default_factory=dict)


def build_verification_context(ctx: Any) -> VerificationContext:
    """RunContext → VerificationContext（§10）。"""
    node_path = {n.node_id: n.relative_path for n in ctx.nodes}
    return VerificationContext(
        scope=ctx.run_id or ctx.project_id,
        events=list(ctx.events),
        changes=list(ctx.changes),
        node_path=node_path,
        snapshot_binding=ctx.final_snapshot_id,
    )
