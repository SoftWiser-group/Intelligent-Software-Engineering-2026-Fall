"""发现聚合：去重、根因关联、证据关联（开发文档 §11，★ P6）。

入口：
- :class:`FindingNormalizer`：精确去重 + 根因关联（§11.1）；
- :class:`FindingMerger`：合并三类领域发现 + 保留 L2 风险（§11.1 / §16）；
- :class:`EvidenceLinker`：EvidenceRef → 可跳转 EvidenceReference（§11.2）。

L2 风险原样保留，不转成 Finding、不参与去重（§11.1 规则 3）。
"""

from __future__ import annotations

from tr.l3.analysis.aggregation.evidence import EvidenceLinker
from tr.l3.analysis.aggregation.merger import (
    FindingMerger,
    MergedFindings,
    combine_data_status,
)
from tr.l3.analysis.aggregation.normalizer import FindingNormalizer

__all__ = [
    "FindingNormalizer",
    "FindingMerger",
    "MergedFindings",
    "EvidenceLinker",
    "combine_data_status",
]
