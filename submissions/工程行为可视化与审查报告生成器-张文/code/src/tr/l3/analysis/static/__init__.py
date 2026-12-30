"""静态缺陷检测子系统（开发文档 §8，★ P3）。

入口：:func:`default_registry` + :class:`StaticAnalysisEngine`；
装配：:func:`build_static_context`（RunContext → StaticAnalysisContext）；
判定：:func:`compare_findings`（Base/Final 六态）。
"""

from __future__ import annotations

from tr.l3.analysis.static.base import (
    DEFAULT_THRESHOLDS,
    StaticAnalysisContext,
    StaticAnalysisResult,
    StaticDetector,
    ToolAdapter,
    ToolExecutionResult,
)
from tr.l3.analysis.static.catalog import RULE_CATALOG, catalog_meta, make_finding
from tr.l3.analysis.static.comparator import compare_findings
from tr.l3.analysis.static.context import build_static_context
from tr.l3.analysis.static.detectors import default_registry
from tr.l3.analysis.static.engine import StaticAnalysisEngine
from tr.l3.analysis.static.registry import StaticRuleRegistry

__all__ = [
    "DEFAULT_THRESHOLDS",
    "StaticAnalysisContext",
    "StaticAnalysisResult",
    "StaticDetector",
    "ToolAdapter",
    "ToolExecutionResult",
    "RULE_CATALOG",
    "catalog_meta",
    "make_finding",
    "compare_findings",
    "build_static_context",
    "default_registry",
    "StaticAnalysisEngine",
    "StaticRuleRegistry",
]
