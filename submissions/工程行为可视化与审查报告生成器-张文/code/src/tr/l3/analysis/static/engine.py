"""静态检测引擎（开发文档 §8，★ P3）：把一批 S-* 检测器编排成一次分析。

编排（§8.3 / §8.5）：
1. ``mode="diff"`` 检测器（S-ARC-003）直接跨 Base/Final 比较，产出自带状态的发现；
2. ``mode="scan"`` 检测器先在 Final 上扫描（status=OPEN），若 Base 内容可用且规则
   ``base_capable``，再在 Base 上扫描；
3. :func:`compare_findings` 合并 Base/Final 的 scan 发现，判定六态。

可用性（§8.4）：检测器抛异常时标该规则 ``FAILED``，不影响其余规则；外部工具
（ToolAdapter）不可用时标 ``UNAVAILABLE``。引擎只做确定性检测，**不**调用 LLM
（冻结边界 B1）。
"""

from __future__ import annotations

from dataclasses import replace

from tr.l3.analysis.static.base import (
    StaticAnalysisContext,
    StaticAnalysisResult,
    StaticDetector,
)
from tr.l3.analysis.static.comparator import compare_findings
from tr.l3.analysis.static.registry import StaticRuleRegistry


class StaticAnalysisEngine:
    def __init__(
        self,
        registry: StaticRuleRegistry,
        enabled_rules: set[str] | None = None,
    ) -> None:
        self.registry = registry
        # 未显式指定启用清单 → 启用全部已登记规则。
        self.enabled_rules = set(enabled_rules) if enabled_rules else set(registry.rule_ids())

    def _base_context(self, ctx: StaticAnalysisContext) -> StaticAnalysisContext:
        """scan 检测器的 Base 侧视图：final 内容替换为 Base 内容。"""
        return replace(
            ctx,
            final_files=ctx.base_files or {},
            final_symbols=list(ctx.base_symbols),
        )

    def _run_detector(
        self,
        detector: StaticDetector,
        ctx: StaticAnalysisContext,
        data_status: dict[str, str],
    ) -> list:
        try:
            findings = detector.detect(ctx)
            data_status.setdefault(detector.rule_id, "AVAILABLE")
            return findings
        except Exception:
            data_status[detector.rule_id] = "FAILED"
            return []

    def run(self, context: StaticAnalysisContext) -> StaticAnalysisResult:
        data_status: dict[str, str] = {}
        final_findings: list = []
        base_findings: list = []
        diff_findings: list = []

        base_available = context.base_files is not None

        for detector in self.registry.enabled(self.enabled_rules):
            mode = getattr(detector, "mode", "scan")
            if mode == "diff":
                diff_findings += self._run_detector(detector, context, data_status)
                continue

            final_findings += self._run_detector(detector, context, data_status)
            if base_available and getattr(detector, "base_capable", True):
                base_findings += self._run_detector(
                    detector, self._base_context(context), data_status)

        compared = compare_findings(
            base_findings,
            final_findings,
            added_files=context.added_files,
            changed_files=context.changed_files,
            base_available=base_available,
        )
        return StaticAnalysisResult(findings=compared + diff_findings, data_status=data_status)
