"""Risk Organizer：整理 L2 risk_records → RiskItems（§5.1 / §6.4）。

**只读整理，不重新计算**：L2 已实现 RiskAnalyzer / map_impacts 并落库
``risk_records``，L3 只按等级分组呈现，保留 evidence_refs 可回溯。
"""

from __future__ import annotations

from tr.l3.models.evidence import EvidenceReference
from tr.l3.models.report_model import RiskItem


class RiskOrganizer:
    """把 L2 风险记录整理为报告关注事项列表。"""

    def build(self, ctx) -> list[RiskItem]:
        return [
            RiskItem(
                risk_id=r.risk_id,
                category=r.risk_category.value,
                severity=r.severity.value,
                status=r.status.value,
                summary=r.title,
                evidence_refs=[EvidenceReference(
                    source_type="risk", record_id=r.risk_id,
                    table_name="risk_records", run_id=r.run_id or ctx.run_id,
                )],
                # 风险 → 结构图联动（P9）：直接带出 L2 定位字段。
                change_id=r.change_id,
                node_id=r.node_id,
                symbol_id=r.symbol_id,
            )
            for r in ctx.risks
        ]
