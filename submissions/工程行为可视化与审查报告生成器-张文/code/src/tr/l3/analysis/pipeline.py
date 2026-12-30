"""检测编排（开发文档 §16，★ P8 接线）：把 P3/P4/P5 三个引擎跑起来并 P6 聚合。

§16 流水线：
``normalizer.merge(static_result, behavior_result, verification_result, risks)``
→ ``deduplicator.process(findings)``。本模块落地为 :class:`DetectionRunner`：

- 输入：v3 ``input.RunContext``（§6.2）+ 可选 ``InputAdapter``（按需读 base 快照）；
- 装配三个检测上下文（§8.3 / §9 / §10）并运行引擎；
- 用 :class:`FindingMerger`（P6）去重 + 关联，产出统一 findings；
- L2 风险原样保留（§11.1 规则 3），不转成 Finding。

引擎失败隔离（§16）：单个引擎异常记入 ``data_status``，不阻断其余引擎与报告生成。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from tr.l3.analysis.aggregation import FindingMerger, combine_data_status
from tr.l3.analysis.behavior import (
    BehaviorAnalysisEngine,
    build_behavior_context,
    default_registry as behavior_registry,
)
from tr.l3.analysis.static import (
    StaticAnalysisEngine,
    build_static_context,
    default_registry as static_registry,
)
from tr.l3.analysis.verification import (
    VerificationAnalyzer,
    build_verification_context,
)
from tr.l3.models.finding import Finding
from tr.l3.models.verification import TestResult


@dataclass
class DetectionResult:
    """三引擎 + P6 聚合的产物（§16）。"""

    findings: list[Finding] = field(default_factory=list)     # 去重 + 关联后的统一发现
    test_results: list[TestResult] = field(default_factory=list)
    data_status: dict[str, str] = field(default_factory=dict)  # 检测可用性状态
    static: Any = None
    behavior: Any = None
    verification: Any = None


class DetectionRunner:
    """编排静态 / 行为 / 验证三引擎，聚合产出 DetectionResult（§16）。"""

    def __init__(self, *, adapter: Any | None = None) -> None:
        # adapter（InputAdapter）用于按需加载 base 快照结构（§5.2 snapshot_loader）。
        self.adapter = adapter

    def run(self, ctx: Any) -> DetectionResult:
        base_nodes, base_symbols = [], []
        if self.adapter is not None and getattr(ctx, "base_snapshot_id", None):
            base_nodes, base_symbols = self.adapter.load_snapshot(
                ctx.project_id, ctx.base_snapshot_id)

        static = StaticAnalysisEngine(static_registry()).run(
            build_static_context(
                ctx, base_nodes=base_nodes, base_symbols=base_symbols, base_files=None,
            )
        )
        behavior = BehaviorAnalysisEngine(behavior_registry()).run(
            build_behavior_context(ctx, base_nodes=base_nodes)
        )
        verification = VerificationAnalyzer().run(build_verification_context(ctx))

        merged = FindingMerger().merge(
            static.findings,
            behavior.findings,
            verification.findings,
            risks=ctx.risks,
            data_status=combine_data_status(
                static.data_status, behavior.data_status, verification.data_status,
            ),
        )

        return DetectionResult(
            findings=merged.findings,
            test_results=verification.test_results,
            data_status=merged.data_status,
            static=static,
            behavior=behavior,
            verification=verification,
        )
