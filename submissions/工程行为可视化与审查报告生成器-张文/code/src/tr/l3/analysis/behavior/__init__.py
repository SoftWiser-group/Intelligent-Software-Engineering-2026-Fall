"""Agent 行为轨迹危险检测子系统（开发文档 §9，★ P4）。

入口：:func:`default_registry` + :class:`BehaviorAnalysisEngine`；
装配：:func:`build_behavior_context`（RunContext → BehaviorAnalysisContext）。

与静态缺陷检测（§8）独立（冻结边界 B2），domain=AGENT_BEHAVIOR。
"""

from __future__ import annotations

from tr.l3.analysis.behavior.base import (
    DEFAULT_THRESHOLDS,
    BehaviorAnalysisContext,
    BehaviorAnalysisResult,
    BehaviorDetector,
)
from tr.l3.analysis.behavior.catalog import B_RULE_CATALOG, catalog_meta, make_finding
from tr.l3.analysis.behavior.context import build_behavior_context
from tr.l3.analysis.behavior.detectors import default_registry
from tr.l3.analysis.behavior.engine import BehaviorAnalysisEngine
from tr.l3.analysis.behavior.registry import BehaviorRuleRegistry

__all__ = [
    "DEFAULT_THRESHOLDS",
    "BehaviorAnalysisContext",
    "BehaviorAnalysisResult",
    "BehaviorDetector",
    "B_RULE_CATALOG",
    "catalog_meta",
    "make_finding",
    "build_behavior_context",
    "default_registry",
    "BehaviorAnalysisEngine",
    "BehaviorRuleRegistry",
]
