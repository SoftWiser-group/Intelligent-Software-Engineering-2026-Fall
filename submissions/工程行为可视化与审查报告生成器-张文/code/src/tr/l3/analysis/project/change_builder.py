"""Change Builder（P2）：change_records + mapping_records → ChangeEntry 列表（§15 changes）。

只读、确定性。操作类型映射（§6.2）：ADDED→CREATE、MODIFIED→MODIFY、DELETED→DELETE、
RENAMED→UNKNOWN；无法定位到符号的修改保留文件级记录（``entity=None``，不伪造方法级
定位）。证据引用统一为 :class:`EvidenceRef`（§7.2）。
"""

from __future__ import annotations

from typing import Any

from ies.l2.enums import MappingType
from tr.l3.builders import _common
from tr.l3.models.change_model import ChangeEntry
from tr.l3.models.finding import EvidenceRef


class ChangeBuilder:
    """把修改事实整理为 ChangeEntry 列表。"""

    def build(self, ctx: Any) -> list[ChangeEntry]:
        nodes = ctx.nodes
        node_by_id = {n.node_id: n for n in nodes}
        symbols_by_id = {s.symbol_id: s for s in ctx.symbols}

        # change_id → 目标符号 id 列表（PHYSICAL 修改→符号 关联）。
        symbol_ids_by_change: dict[str, list[str]] = {}
        for m in ctx.mappings:
            if (m.mapping_type == MappingType.PHYSICAL
                    and m.source_change_id is not None
                    and m.target_symbol_id is not None):
                symbol_ids_by_change.setdefault(m.source_change_id, []).append(m.target_symbol_id)

        entries: list[ChangeEntry] = []
        for c in ctx.changes:
            op = _common.operation_of(c.change_type)
            path = node_by_id[c.node_id].relative_path if c.node_id in node_by_id else ""

            ref = [EvidenceRef(
                source_type="L2_CHANGE", record_id=c.change_id,
                table_name="change_records",
            )]

            target_ids = symbol_ids_by_change.get(c.change_id, [])
            if target_ids:
                for sid in target_ids:
                    sym = symbols_by_id.get(sid)
                    entries.append(ChangeEntry(
                        change_id=c.change_id, file=path,
                        entity=sym.qualified_name if sym else None,
                        operation=op,
                        lines_added=c.lines_added, lines_deleted=c.lines_deleted,
                        evidence_refs=ref,
                    ))
            else:
                entries.append(ChangeEntry(
                    change_id=c.change_id, file=path, entity=None, operation=op,
                    lines_added=c.lines_added, lines_deleted=c.lines_deleted,
                    evidence_refs=ref,
                ))

        return entries
