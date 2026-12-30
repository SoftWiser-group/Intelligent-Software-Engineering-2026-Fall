"""行为危险检测器集合（P4 第一批 B1–B9 规则）。"""

from __future__ import annotations

from tr.l3.analysis.behavior.detectors.abnormal import (
    AbnormalToolBurstDetector,
    UnexpectedProcessExitDetector,
    UnusualFileBurstDetector,
)
from tr.l3.analysis.behavior.detectors.destructive import (
    BulkDeleteDetector,
    UserFileOverwriteDetector,
)
from tr.l3.analysis.behavior.detectors.environment import DependencyInstallationDetector
from tr.l3.analysis.behavior.detectors.failure import (
    NoopModificationLoopDetector,
    RepeatedCommandFailureDetector,
)
from tr.l3.analysis.behavior.detectors.permission import (
    RestrictedPathWriteDetector,
    UnauthorizedOperationDetector,
)
from tr.l3.analysis.behavior.detectors.scope import (
    OutOfScopeChangeDetector,
    WrongWorkspaceDetector,
)
from tr.l3.analysis.behavior.registry import BehaviorRuleRegistry

__all__ = [
    "RestrictedPathWriteDetector",
    "UnauthorizedOperationDetector",
    "BulkDeleteDetector",
    "UserFileOverwriteDetector",
    "OutOfScopeChangeDetector",
    "WrongWorkspaceDetector",
    "RepeatedCommandFailureDetector",
    "NoopModificationLoopDetector",
    "AbnormalToolBurstDetector",
    "UnexpectedProcessExitDetector",
    "UnusualFileBurstDetector",
    "DependencyInstallationDetector",
    "default_registry",
]


def default_registry() -> BehaviorRuleRegistry:
    """返回登记了 P4 第一批 12 条规则的注册表（引擎入口）。"""
    registry = BehaviorRuleRegistry()
    for detector in (
        RestrictedPathWriteDetector(),
        UnauthorizedOperationDetector(),
        BulkDeleteDetector(),
        UserFileOverwriteDetector(),
        OutOfScopeChangeDetector(),
        WrongWorkspaceDetector(),
        RepeatedCommandFailureDetector(),
        NoopModificationLoopDetector(),
        AbnormalToolBurstDetector(),
        UnexpectedProcessExitDetector(),
        UnusualFileBurstDetector(),
        DependencyInstallationDetector(),
    ):
        registry.register(detector)
    return registry
