"""验证证据适用性分析器（开发文档 §10，★ P5）。

入口：:class:`VerificationAnalyzer`；装配：:func:`build_verification_context`。
产出 TestResult（VALID/STALE/UNCERTAIN/UNAVAILABLE）+ VERIFICATION_GAP 发现
（S-VER-001 / S-VER-002）。与静态缺陷、行为检测独立（冻结边界 B2）。
"""

from __future__ import annotations

from tr.l3.analysis.verification.analyzer import VerificationAnalyzer
from tr.l3.analysis.verification.catalog import V_RULE_CATALOG, catalog_meta, make_finding
from tr.l3.analysis.verification.context import (
    VerificationContext,
    VerificationResult,
    build_verification_context,
)

__all__ = [
    "VerificationAnalyzer",
    "VerificationContext",
    "VerificationResult",
    "build_verification_context",
    "V_RULE_CATALOG",
    "catalog_meta",
    "make_finding",
]
