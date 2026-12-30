"""Project Builder（P2）：RunContext → ProjectModel + ArchitectureGraph（§12）。

只读、确定性：模块 / 类 / 方法层级从 ``nodes`` + ``symbols`` 派生，变更状态从
``changes`` + ``mappings`` 派生，不含 LLM 推断。

层级（§12.2）：
- MODULE = 文件的顶层目录（根目录文件归入根模块）；
- CLASS = CLASS 符号（Feature 先退化为类）；
- METHOD/FUNCTION = METHOD / FUNCTION 符号（方法挂类下，顶层函数挂模块下）。

产出两部分：
- :class:`ProjectModel`：模块 → 类 → 方法/函数 的层级树（§15 ``project_model``）；
- :class:`ArchitectureGraph`：含 PROJECT/MODULE/CLASS/METHOD/FUNCTION 节点 +
  CONTAINS 边（§12.1）；DEPENDS_ON / CALLS 边由 GraphBuilder 补充。
"""

from __future__ import annotations

from typing import Any

from ies.l2.enums import SymbolType
from tr.l3.analysis.project import _changes
from tr.l3.builders import _common
from tr.l3.models.architecture import (
    ArchitectureGraph,
    ClassModel,
    GraphEdge,
    GraphNode,
    ModuleModel,
    ProjectModel,
    SymbolModel,
)
from tr.l3.models.statistics_model import DataStatus

_PROJECT_NODE_ID = "project"


def _symbol_kind(symbol) -> str:
    return "METHOD" if symbol.symbol_type == SymbolType.METHOD else "FUNCTION"


class ProjectBuilder:
    """构建 ProjectModel 与 ArchitectureGraph（结构 + 变更状态）。"""

    def build(self, ctx: Any) -> tuple[ProjectModel, ArchitectureGraph]:
        nodes = ctx.nodes
        symbols = ctx.symbols
        root = _common.root_name(nodes, ctx.project.name)
        node_by_id = {n.node_id: n for n in nodes}

        symbol_status, node_status = _changes.classify_changes(ctx)
        changed_nodes = set(node_status)

        def status_of(symbol) -> str:
            if symbol.symbol_id in symbol_status:
                return symbol_status[symbol.symbol_id]
            if symbol.file_node_id in changed_nodes:
                return "RELATED"
            return "UNCHANGED"

        classes = [s for s in symbols if s.symbol_type == SymbolType.CLASS]
        methods = [s for s in symbols
                   if s.symbol_type in (SymbolType.METHOD, SymbolType.FUNCTION)]
        symbol_ids = {s.symbol_id for s in symbols}

        # 方法按所属类分组；无类归属者为顶层函数（§12.2 L3）。
        methods_by_class: dict[str, list[Any]] = {}
        top_functions: list[Any] = []
        for s in methods:
            if s.parent_symbol_id is not None and s.parent_symbol_id in symbol_ids:
                methods_by_class.setdefault(s.parent_symbol_id, []).append(s)
            else:
                top_functions.append(s)

        def module_of(symbol) -> str:
            n = node_by_id.get(symbol.file_node_id)
            return _common.module_label(n.relative_path if n else "", root)

        def file_of(symbol) -> str | None:
            n = node_by_id.get(symbol.file_node_id)
            return n.relative_path if n else None

        # --- 累积区 ---
        graph_nodes: list[GraphNode] = []
        graph_edges: list[GraphEdge] = []
        module_models: list[ModuleModel] = []
        module_ids: dict[str, str] = {}          # 模块名 → 模块节点 id
        module_index: dict[str, ModuleModel] = {}  # 模块名 → ModuleModel
        module_children_status: dict[str, list[str]] = {}

        def ensure_module(label: str) -> str:
            mid = module_ids.get(label)
            if mid is None:
                mid = f"module:{label}"
                module_ids[label] = mid
                module_models.append(ModuleModel(
                    module_id=mid, name=label, change_status="UNCHANGED",
                ))
                module_index[label] = module_models[-1]
                module_children_status[label] = []
                graph_nodes.append(GraphNode(
                    id=mid, parent_id=_PROJECT_NODE_ID, node_type="MODULE", label=label,
                    file_path=None, start_line=None, end_line=None,
                    change_status="UNCHANGED",
                ))
            return mid

        def symbol_model(symbol) -> SymbolModel:
            return SymbolModel(
                symbol_id=symbol.symbol_id,
                name=symbol.name,
                qualified_name=symbol.qualified_name,
                kind=_symbol_kind(symbol),
                file_path=file_of(symbol),
                start_line=symbol.start_line,
                change_status=status_of(symbol),
            )

        def emit_symbol_node(symbol, parent_id: str, node_type: str) -> None:
            st = status_of(symbol)
            graph_nodes.append(GraphNode(
                id=symbol.symbol_id,
                parent_id=parent_id,
                node_type=node_type,
                label=symbol.name,
                file_path=file_of(symbol),
                start_line=symbol.start_line,
                end_line=symbol.end_line,
                change_status=st,
            ))
            graph_edges.append(GraphEdge(
                id=f"CONTAINS:{parent_id}->{symbol.symbol_id}",
                source=parent_id, target=symbol.symbol_id,
                relation="CONTAINS", evidence_type="AST",
            ))
            return st

        for s in classes:
            label = module_of(s)
            mid = ensure_module(label)
            st = emit_symbol_node(s, mid, "CLASS")
            module_children_status[label].append(st)

            class_model = ClassModel(
                symbol_id=s.symbol_id, name=s.name, qualified_name=s.qualified_name,
                file_path=file_of(s), start_line=s.start_line, change_status=st,
            )
            module_index[label].classes.append(class_model)
            for m in methods_by_class.get(s.symbol_id, []):
                mst = emit_symbol_node(m, s.symbol_id, _symbol_kind(m))
                class_model.methods.append(symbol_model(m))
                module_children_status[label].append(mst)

        for s in top_functions:
            label = module_of(s)
            mid = ensure_module(label)
            st = emit_symbol_node(s, mid, _symbol_kind(s))
            module_index[label].functions.append(symbol_model(s))
            module_children_status[label].append(st)

        # 模块状态汇总（§12.4：任一子节点修改/关联 → 模块同态）。
        for label, mid in module_ids.items():
            module_model = module_index[label]
            module_model.change_status = _changes.rollup_status(module_children_status[label])
            for n in graph_nodes:
                if n.id == mid:
                    n.change_status = module_model.change_status
                    break

        # PROJECT 根节点（§12.2 L0）。
        graph_nodes.insert(0, GraphNode(
            id=_PROJECT_NODE_ID, parent_id=None, node_type="PROJECT", label=root,
            file_path=None, start_line=None, end_line=None,
            change_status="UNCHANGED",
        ))
        for mid in module_ids.values():
            graph_edges.append(GraphEdge(
                id=f"CONTAINS:project->{mid}", source=_PROJECT_NODE_ID, target=mid,
                relation="CONTAINS", evidence_type="AST",
            ))

        languages = sorted({n.language for n in nodes if n.language})
        graph_status = ctx.data_status.get("final_snapshot", DataStatus.UNAVAILABLE).value

        project_model = ProjectModel(
            name=ctx.project.name, root_path=ctx.project.workspace_root or None,
            language=languages, modules=module_models,
        )
        graph = ArchitectureGraph(
            nodes=graph_nodes, edges=graph_edges, layout="hierarchy",
            data_status=graph_status,
        )
        return project_model, graph
