"""ChangeMapper：把修改事实映射到受影响的结构符号（``mapping_records``）。

依据 §5.8.8：ChangeMapper 产出 PHYSICAL 关联——程序依据 Diff / AST / 文件路径
确定的「实际修改关系」。核心是「一次修改落在哪些符号的行区间内」：用 diff 定位
改动行，用 AST 符号的 ``start_line`` / ``end_line`` 判定重叠，把一个
``change_records`` 关联到一个或多个 ``project_symbols``。

一个 change 可映射到多个符号（§5.8.4 行为修改链的多对多语义）；无法定位到
具体符号时保留文件级记录、不生成符号级关联（§5.8.3 约定）。关联结果不反写
事件 / 修改 / 结构事实——即使关联判错也不影响原始事实（§5.8.4 数据链）。
"""

from __future__ import annotations

import difflib

from ies.l2.enums import ChangeType, MappingMethod, MappingStatus, MappingType
from ies.l2.models import ChangeRecord, MappingRecord, ProjectSymbol

# relation_type 受控词表（DDL 未加 CHECK，此处作参考，见 §5.8.3）。
REL_MODIFIES = "MODIFIES"        # 修改了符号
REL_INTRODUCES = "INTRODUCES"    # 新增引入了符号
REL_REMOVES = "REMOVES"          # 删除移除了符号


def _mapping_id(source_ref: str, target_ref: str) -> str:
    return f"map:{source_ref}:{target_ref}"


def _changed_after_lines(before: str, after: str) -> set[int]:
    """返回 after 内容中被新增 / 替换的行号（1-based），含纯删除的边界行。

    用 ``difflib`` opcodes 定位：insert / replace 块取 after 侧行区间；delete 块
    在 after 侧无对应行，标记删除边界（j1 与 j1+1）以覆盖包含删除点的符号。
    """
    matcher = difflib.SequenceMatcher(None, before.splitlines(), after.splitlines())
    changed: set[int] = set()
    for tag, _i1, _i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            continue
        if tag == "delete":
            for line_no in (j1, j1 + 1):
                if line_no >= 1:
                    changed.add(line_no)
        else:  # insert / replace
            for line_no in range(j1 + 1, j2 + 1):
                changed.add(line_no)
    return changed


def _overlapping_symbols(
    symbols: list[ProjectSymbol], changed_lines: set[int]
) -> list[ProjectSymbol]:
    """返回改动行区间覆盖的符号，且只保留「最内层」（排除被覆盖的祖先符号）。

    例：改动落在方法体内，会同时覆盖该方法与其所属类；但「被修改的对象」应
    精确到方法（§5.8.8），因此父符号若同时被覆盖则排除，只保留子符号。
    """
    overlapping = [
        s for s in symbols
        if s.start_line is not None and s.end_line is not None
        and any(ln in range(s.start_line, s.end_line + 1) for ln in changed_lines)
    ]
    if not overlapping:
        return []
    parent_ids = {s.parent_symbol_id for s in overlapping if s.parent_symbol_id}
    return [s for s in overlapping if s.symbol_id not in parent_ids]


class ChangeMapper:
    """把修改事实映射到受影响的结构符号。

    用法：:

        mappings = ChangeMapper().map_change(
            change, symbols, before_content=..., after_content=...,
        )

    产出 ``MappingRecord``（``source_change_id`` → ``target_symbol_id``，
    ``mapping_type=PHYSICAL``）。``project_id`` 取自 ``change.project_id``。
    """

    def map_change(
        self,
        change: ChangeRecord,
        symbols: list[ProjectSymbol],
        *,
        before_content: str | None = None,
        after_content: str | None = None,
    ) -> list[MappingRecord]:
        """把一个修改事实映射到受影响符号，返回 MappingRecord 列表（可为空）。

        - ADDED / DELETED：整文件受影响，映射到该文件全部符号（method=AST）。
        - MODIFIED：用 diff 定位改动行，映射到行区间重叠的符号（method=HYBRID）；
          缺少 before/after 内容时退化为整文件映射（method=AST）。
        - 无符号重叠（如只改了模块级 import）：返回空，保留文件级记录。
        """
        if not symbols:
            return []

        if change.change_type in (ChangeType.ADDED, ChangeType.DELETED):
            relation = (
                REL_INTRODUCES if change.change_type is ChangeType.ADDED else REL_REMOVES
            )
            return self._make_mappings(change, symbols, relation, MappingMethod.AST)

        # MODIFIED：优先行精确归属
        if before_content is not None and after_content is not None:
            changed = _changed_after_lines(before_content, after_content)
            affected = _overlapping_symbols(symbols, changed)
            if affected:
                return self._make_mappings(
                    change, affected, REL_MODIFIES, MappingMethod.HYBRID,
                )
            return []

        # 无内容可做行级归属 → 整文件兜底
        return self._make_mappings(change, symbols, REL_MODIFIES, MappingMethod.AST)

    def _make_mappings(
        self,
        change: ChangeRecord,
        symbols: list[ProjectSymbol],
        relation_type: str,
        method: MappingMethod,
    ) -> list[MappingRecord]:
        return [
            MappingRecord(
                mapping_id=_mapping_id(change.change_id, sym.symbol_id),
                project_id=change.project_id,
                source_change_id=change.change_id,
                target_symbol_id=sym.symbol_id,
                mapping_type=MappingType.PHYSICAL,
                relation_type=relation_type,
                mapping_status=MappingStatus.CONFIRMED,
                confidence=1.0,
                method=method,
                rationale=(
                    f"{change.change_type.value} {change.node_id} "
                    f"-> {sym.qualified_name}"
                ),
            )
            for sym in symbols
        ]
