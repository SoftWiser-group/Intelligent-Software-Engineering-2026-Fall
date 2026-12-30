"""静态缺陷检测器集合（P3 第一批规则）。"""

from __future__ import annotations

from tr.l3.analysis.static.detectors.architecture import (
    CircularDependencyDetector,
    PublicInterfaceChangeDetector,
)
from tr.l3.analysis.static.detectors.maintainability import LongFunctionDetector
from tr.l3.analysis.static.detectors.security import (
    CommandExecutionDetector,
    DynamicExecutionDetector,
)
from tr.l3.analysis.static.detectors.syntax import SyntaxErrorDetector
from tr.l3.analysis.static.registry import StaticRuleRegistry

__all__ = [
    "SyntaxErrorDetector",
    "LongFunctionDetector",
    "CircularDependencyDetector",
    "PublicInterfaceChangeDetector",
    "CommandExecutionDetector",
    "DynamicExecutionDetector",
    "default_registry",
]


def default_registry() -> StaticRuleRegistry:
    """返回登记了 P3 全部六条规则的注册表（引擎入口）。"""
    registry = StaticRuleRegistry()
    for detector in (
        SyntaxErrorDetector(),
        LongFunctionDetector(),
        CircularDependencyDetector(),
        PublicInterfaceChangeDetector(),
        CommandExecutionDetector(),
        DynamicExecutionDetector(),
    ):
        registry.register(detector)
    return registry
