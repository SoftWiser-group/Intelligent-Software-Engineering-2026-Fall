"""三领域发现合并 + L2 风险保留（开发文档 §11.1 / §16，★ P6）。

§16 流水线：``normalizer.merge(static_result, behavior_result, verification_result,
context.risks)`` → ``deduplicator.process(findings)``。本模块实现前者：

- 三个领域的 Finding **拼接**后去重 + 关联（§11.1 规则 1/2）；
- L2 风险**原样保留**（§11.1 规则 3）：不转成 Finding、不参与去重、不覆盖；
- ``data_status`` 汇总各引擎可用性状态（供报告「数据可用性」段）。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from tr.l3.analysis.aggregation.normalizer import FindingNormalizer
from tr.l3.models.finding import Finding


@dataclass
class MergedFindings:
    """聚合产物：归一化后的 L3 发现 + 原样保留的 L2 风险。"""

    findings: list[Finding] = field(default_factory=list)
    risks: list[Any] = field(default_factory=list)       # L2 RiskRecord，原样
    data_status: dict[str, str] = field(default_factory=dict)


def combine_data_status(*statuses: dict[str, str]) -> dict[str, str]:
    """汇总各引擎 data_status（后续键覆盖同名键，不同键取并集）。"""
    out: dict[str, str] = {}
    for s in statuses:
        out.update(s or {})
    return out


class FindingMerger:
    """合并静态/行为/验证三类发现，保留 L2 风险（§11.1 / §16）。"""

    def merge(
        self,
        static: list[Finding],
        behavior: list[Finding],
        verification: list[Finding],
        *,
        risks: list[Any] | None = None,
        data_status: dict[str, str] | None = None,
    ) -> MergedFindings:
        combined = list(static) + list(behavior) + list(verification)
        findings = FindingNormalizer.normalize(combined)
        return MergedFindings(
            findings=findings,
            risks=list(risks or []),
            data_status=dict(data_status or {}),
        )
