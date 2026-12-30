"""Change Builder：把 change_records + mapping_records 整理成 ChangeStatistics（§5.1 / §6.2）。

只读、确定性。操作类型映射（§6.2）：
- ADDED→CREATE、MODIFIED→MODIFY、DELETED→DELETE、RENAMED→UNKNOWN。
- 无法定位到符号的修改保留文件级记录，``entity=None``（不伪造方法级定位）。
"""

from __future__ import annotations

from ies.l2.enums import ChangeType, MappingType
from tr.l3.builders import _common
from tr.l3.models.change_model import (
    ChangeStatistics,
    EntityChange,
    FileChange,
    OPERATIONS,
)
from tr.l3.models.evidence import EvidenceReference


class ChangeBuilder:
    """构建 ChangeStatistics（修改统计 + 明细）。"""

    def build(self, ctx) -> ChangeStatistics:
        nodes = ctx.final.nodes if ctx.final is not None else []
        node_by_id = {n.node_id: n for n in nodes}
        root = _common.root_name(nodes, ctx.project.name)

        symbols_by_id = {s.symbol_id: s
                         for s in (ctx.final.symbols if ctx.final is not None else [])}

        # change_id → 目标符号 id 列表（PHYSICAL 修改→符号 关联）。
        symbol_ids_by_change: dict[str, list[str]] = {}
        for m in ctx.mappings:
            if (m.mapping_type == MappingType.PHYSICAL
                    and m.source_change_id is not None
                    and m.target_symbol_id is not None):
                symbol_ids_by_change.setdefault(m.source_change_id, []).append(m.target_symbol_id)

        by_operation: dict[str, int] = {op: 0 for op in OPERATIONS}
        by_module: dict[str, int] = {}
        by_file: dict[str, FileChange] = {}
        entity_changes: list[EntityChange] = []

        for c in ctx.changes:
            op = _common.operation_of(c.change_type)
            by_operation[op] = by_operation.get(op, 0) + 1

            path = node_by_id[c.node_id].relative_path if c.node_id in node_by_id else ""
            module = _common.module_label(path, root)
            by_module[module] = by_module.get(module, 0) + 1

            f = by_file.setdefault(path, FileChange(file=path))
            if c.change_type == ChangeType.ADDED:
                f.added += 1
            elif c.change_type == ChangeType.MODIFIED:
                f.modified += 1
            elif c.change_type == ChangeType.DELETED:
                f.deleted += 1
            elif c.change_type == ChangeType.RENAMED:
                f.renamed += 1
            f.lines_added += c.lines_added
            f.lines_deleted += c.lines_deleted
            f.diff = (c.metadata or {}).get("unified_diff")

            ref = [EvidenceReference(
                source_type="change", record_id=c.change_id,
                table_name="change_records", run_id=ctx.run_id,
            )]

            target_ids = symbol_ids_by_change.get(c.change_id, [])
            if target_ids:
                for sid in target_ids:
                    sym = symbols_by_id.get(sid)
                    entity_changes.append(EntityChange(
                        change_id=c.change_id, file=path,
                        entity=sym.qualified_name if sym else None,
                        operation=op,
                        lines_added=c.lines_added, lines_deleted=c.lines_deleted,
                        evidence_refs=ref,
                    ))
            else:
                entity_changes.append(EntityChange(
                    change_id=c.change_id, file=path, entity=None, operation=op,
                    lines_added=c.lines_added, lines_deleted=c.lines_deleted,
                    evidence_refs=ref,
                ))

        return ChangeStatistics(
            by_operation=by_operation,
            by_module=by_module,
            by_file=sorted(by_file.values(), key=lambda x: x.file),
            entity_changes=entity_changes,
        )
