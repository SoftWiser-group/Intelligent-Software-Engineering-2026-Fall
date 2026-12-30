"""修改 → 符号 / 文件 的变更状态分类（只读、确定性）。

供 ProjectBuilder / ChangeBuilder 共用：从 ``change_records`` + ``mapping_records``
派生每个符号与每个文件节点的 ``change_status``（§12.4）：

- PHYSICAL 修改→符号 关联：按 ChangeType 映射为 ADDED / MODIFIED / DELETED / RENAMED；
- IMPACT 关联 → 符号：RELATED；
- 文件已改但未精确映射到符号：文件级 RELATED；
- 其余：UNCHANGED。
"""

from __future__ import annotations

from typing import Any

from ies.l2.enums import ChangeType, MappingType

_CHANGE_TYPE_TO_STATUS = {
    ChangeType.ADDED: "ADDED",
    ChangeType.MODIFIED: "MODIFIED",
    ChangeType.DELETED: "DELETED",
    ChangeType.RENAMED: "RENAMED",
}


def classify_changes(ctx: Any) -> tuple[dict[str, str], dict[str, str]]:
    """返回 ``(symbol_status, node_status)``。

    - ``symbol_status``：symbol_id → change_status（PHYSICAL 精确命中 + IMPACT→RELATED）；
    - ``node_status``：node_id（文件节点）→ change_status（含未被符号精确命中的文件）。
    """
    change_type_by_id = {c.change_id: c.change_type for c in ctx.changes}
    changed_nodes = {c.node_id for c in ctx.changes}

    symbol_status: dict[str, str] = {}
    node_status: dict[str, str] = {}
    related_symbols: set[str] = set()

    for m in ctx.mappings:
        if m.source_change_id is None or m.source_change_id not in change_type_by_id:
            continue  # 非「修改 → 目标」关联，不计修改状态
        change_status = _CHANGE_TYPE_TO_STATUS.get(
            change_type_by_id[m.source_change_id], "MODIFIED")

        if m.mapping_type == MappingType.PHYSICAL:
            if m.target_symbol_id is not None:
                symbol_status[m.target_symbol_id] = change_status
            if m.target_node_id is not None:
                node_status[m.target_node_id] = change_status
        elif m.mapping_type == MappingType.IMPACT:
            if m.target_symbol_id is not None:
                related_symbols.add(m.target_symbol_id)

    # 文件已改但未精确映射到符号 → 文件级 RELATED
    for nid in changed_nodes:
        node_status.setdefault(nid, "RELATED")
    for sid in related_symbols:
        symbol_status.setdefault(sid, "RELATED")

    return symbol_status, node_status


_DIRECT = ("ADDED", "MODIFIED", "DELETED", "RENAMED")


def rollup_status(statuses: list[str]) -> str:
    """把子节点状态汇总为父节点状态（确定性优先级）。

    任一子节点直接修改 → 取首个直接修改类型；否则任一 RELATED → RELATED；否则
    UNCHANGED。
    """
    for direct in _DIRECT:
        if direct in statuses:
            return direct
    if "RELATED" in statuses:
        return "RELATED"
    return "UNCHANGED"
