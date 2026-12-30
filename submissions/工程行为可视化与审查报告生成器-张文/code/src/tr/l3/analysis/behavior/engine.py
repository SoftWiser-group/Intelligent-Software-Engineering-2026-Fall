"""行为轨迹危险检测引擎（开发文档 §9，★ P4）。

编排一批 B#-### 规则检测器：行为检测是「单 Run 观测」，无 Base/Final 对比，发现
status 保持 ``OPEN``（§7.2 默认）。检测器抛异常时标该规则 ``FAILED``，不影响其余
规则（§16 失败隔离）。引擎只做确定性规则检测，**不**调用 LLM（冻结边界 B1），
**不**执行 BLOCK/ALLOW（§9.4）。
"""

from __future__ import annotations

from tr.l3.analysis.behavior.base import (
    BehaviorAnalysisContext,
    BehaviorAnalysisResult,
)
from tr.l3.analysis.behavior.registry import BehaviorRuleRegistry


class BehaviorAnalysisEngine:
    def __init__(
        self,
        registry: BehaviorRuleRegistry,
        enabled_rules: set[str] | None = None,
    ) -> None:
        self.registry = registry
        self.enabled_rules = set(enabled_rules) if enabled_rules else set(registry.rule_ids())

    def run(self, context: BehaviorAnalysisContext) -> BehaviorAnalysisResult:
        data_status: dict[str, str] = {}
        findings = []
        for detector in self.registry.enabled(self.enabled_rules):
            try:
                findings += detector.detect(context)
                data_status.setdefault(detector.rule_id, "AVAILABLE")
            except Exception:
                data_status[detector.rule_id] = "FAILED"
        return BehaviorAnalysisResult(findings=findings, data_status=data_status)
