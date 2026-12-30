"""Project Builder：把 RunContext 的结构快照整理成 ProjectGraph（开发文档 §5.1 / §6.1）。

只读、确定性：模块 / 功能 / 实体从 ``project_nodes`` + ``project_symbols`` 派生，
修改状态从 ``change_records`` + ``mapping_records`` 派生，不含 LLM 推断。

模块划分（第一版，§6.1 放宽策略）：
- 模块 = 文件的顶层目录；根目录文件归入根模块（ROOT 节点名 / 项目名）。
- 功能 = CLASS 符号（一个类即一个 Feature）。
- 实体 = METHOD / FUNCTION 符号（方法挂在所属类下，顶层函数直接挂在模块下）。

修改状态（§8.3）：
- ``modified``：PHYSICAL 修改→符号 关联直接命中；
- ``related``：IMPACT 关联命中，或文件已改但未精确映射到符号；
- ``unchanged``：其余。
"""

from __future__ import annotations

from typing import Any

from ies.l2.enums import MappingType, SymbolType
from ies.l2.models import ProjectSymbol
from tr.l3.builders import _common
from tr.l3.models.project_model import ProjectGraph

_STATUS_MODIFIED = "modified"
_STATUS_RELATED = "related"
_STATUS_UNCHANGED = "unchanged"
_STATUS_ADDED = "added"
_STATUS_DELETED = "deleted"


class ProjectBuilder:
    """构建 ProjectGraph（模块结构 + 修改状态）。"""

    def build(self, ctx) -> ProjectGraph:
        nodes = ctx.final.nodes if ctx.final is not None else []
        symbols = ctx.final.symbols if ctx.final is not None else []

        root = _common.root_name(nodes, ctx.project.name)
        node_by_id = {n.node_id: n for n in nodes}
        symbol_by_id = {s.symbol_id: s for s in symbols}

        modified_syms, related_syms = self._symbol_status(ctx)
        changed_node_ids = {c.node_id for c in ctx.changes}

        def symbol_status(s: ProjectSymbol) -> str:
            if s.symbol_id in modified_syms:
                return _STATUS_MODIFIED
            if s.symbol_id in related_syms or s.file_node_id in changed_node_ids:
                return _STATUS_RELATED
            return _STATUS_UNCHANGED

        classes = [s for s in symbols if s.symbol_type == SymbolType.CLASS]
        methods = [s for s in symbols
                   if s.symbol_type in (SymbolType.METHOD, SymbolType.FUNCTION)]

        # 方法按所属类分组（parent_symbol_id → 类 symbol_id）；无类归属者为顶层函数。
        methods_by_class: dict[str, list[ProjectSymbol]] = {}
        top_functions: list[ProjectSymbol] = []
        for s in methods:
            if s.parent_symbol_id is not None and s.parent_symbol_id in symbol_by_id:
                methods_by_class.setdefault(s.parent_symbol_id, []).append(s)
            else:
                top_functions.append(s)

        # 符号 → 模块归属（由所在文件顶层目录决定）。
        def module_of(s: ProjectSymbol) -> str:
            n = node_by_id.get(s.file_node_id)
            return _common.module_label(n.relative_path if n else "", root)

        graph_nodes: list[dict[str, Any]] = []
        graph_edges: list[dict[str, Any]] = []
        module_ids: dict[str, str] = {}  # 模块名 → 模块节点 id

        def module_node_id(label: str) -> str:
            return f"module:{label}"

        def ensure_module(label: str) -> str:
            mid = module_ids.get(label)
            if mid is None:
                mid = module_node_id(label)
                module_ids[label] = mid
                graph_nodes.append({
                    "id": mid, "kind": "module", "label": label,
                    "qualified_name": None, "module": label,
                    "file": None, "line": None, "status": _STATUS_UNCHANGED,
                })
            return mid

        def file_of(s: ProjectSymbol) -> str | None:
            n = node_by_id.get(s.file_node_id)
            return n.relative_path if n else None

        def emit_feature(s: ProjectSymbol) -> None:
            module = module_of(s)
            mid = ensure_module(module)
            graph_nodes.append({
                "id": s.symbol_id, "kind": "feature", "label": s.name,
                "qualified_name": s.qualified_name, "module": module,
                "file": file_of(s), "line": s.start_line, "status": symbol_status(s),
            })
            graph_edges.append({"source": mid, "target": s.symbol_id, "kind": "contains"})
            for m in methods_by_class.get(s.symbol_id, []):
                graph_nodes.append({
                    "id": m.symbol_id, "kind": "entity", "label": m.name,
                    "qualified_name": m.qualified_name, "module": module,
                    "file": file_of(m), "line": m.start_line, "status": symbol_status(m),
                })
                graph_edges.append({
                    "source": s.symbol_id, "target": m.symbol_id, "kind": "contains",
                })

        for s in classes:
            emit_feature(s)

        # 顶层函数直接挂在模块下（§6.1 无类模块的处理）。
        for s in top_functions:
            module = module_of(s)
            mid = ensure_module(module)
            graph_nodes.append({
                "id": s.symbol_id, "kind": "entity", "label": s.name,
                "qualified_name": s.qualified_name, "module": module,
                "file": file_of(s), "line": s.start_line, "status": symbol_status(s),
            })
            graph_edges.append({"source": mid, "target": s.symbol_id, "kind": "contains"})

        # 模块状态（§8.3 五态）：文件级 added/deleted 优先；否则子节点 modified >
        # related > unchanged。
        file_status: dict[str, str] = {}
        if ctx.final is not None:
            base_nodes = ctx.base.nodes if ctx.base is not None else []
            file_status = _common.compute_module_status(
                base_nodes, nodes, ctx.changes, root,
            )
        for label, mid in module_ids.items():
            module_node = next(n for n in graph_nodes if n["id"] == mid)
            fs = file_status.get(label)
            if fs in (_STATUS_ADDED, _STATUS_DELETED):
                module_node["status"] = fs
                continue
            children = [n for n in graph_nodes if n.get("module") == label and n["kind"] != "module"]
            if any(c["status"] == _STATUS_MODIFIED for c in children):
                module_node["status"] = _STATUS_MODIFIED
            elif any(c["status"] == _STATUS_RELATED for c in children):
                module_node["status"] = _STATUS_RELATED

        # 补发删除模块节点：final 无符号（不在 module_ids），但 base 有该目录，本轮删红展示。
        for label, fs in file_status.items():
            if fs == _STATUS_DELETED and label not in module_ids:
                ensure_module(label)
                module_node = next(n for n in graph_nodes if n["id"] == module_ids[label])
                module_node["status"] = _STATUS_DELETED

        return ProjectGraph(nodes=graph_nodes, edges=graph_edges)

    # --- 内部辅助 ---

    @staticmethod
    def _symbol_status(ctx) -> tuple[set[str], set[str]]:
        """从 mapping_records 提取（modified 符号集, related 符号集）。"""
        modified: set[str] = set()
        related: set[str] = set()
        for m in ctx.mappings:
            if m.target_symbol_id is None:
                continue
            if m.source_change_id is None and m.source_event_id is None:
                continue  # 非「修改/事件 → 符号」关联，不计修改状态
            if m.mapping_type == MappingType.PHYSICAL:
                modified.add(m.target_symbol_id)
            elif m.mapping_type == MappingType.IMPACT:
                related.add(m.target_symbol_id)
        return modified, related
