"""Graph Renderer：把 ProjectGraph 渲染为 Mermaid 与独立 SVG（开发文档 §5.1 / §8.3）。

ProjectGraph 的节点是 dict（``id/kind/label/.../status``），边分三类：

- ``contains``：层级边（模块 → 功能 → 实体），构成整洁树布局的骨架；
- ``depends``：模块间文件依赖（跨层边）；
- ``calls``：符号间调用（跨层边）。

SVG 用「整洁树」布局（``contains`` 为骨架），``depends``/``calls`` 作为跨层边
以虚线叠加。另提供 ``subgraph``（局部展开）与 ``collapse``（折叠方法）两个图视图
原语，实现 §8.3 的「点击模块局部展开 / 不默认展开所有方法」。
"""

from __future__ import annotations

import html as _html

from tr.l3.models.project_model import ProjectGraph

_FILL = {
    "added": "#dcfce7",     # 绿底：新增模块/实体
    "modified": "#dbeafe",   # 蓝底：修改涉及的实体
    "deleted": "#fee2e2",   # 红底：删除的模块
    "related": "#CFFAFE",    # 青底：间接相关（§25.5.B 关联=青）
    "unchanged": "#f3f4f6",  # 灰底：未改动
}
_STROKE = {
    "added": "#16a34a",
    "modified": "#386CF6",
    "deleted": "#dc2626",
    "related": "#13A8B8",
    "unchanged": "#9ca3af",
}
_CROSS_STROKE = {
    "depends": "#8b5cf6",  # 紫：模块依赖
    "calls": "#0ea5e9",    # 青：符号调用
}


def _escape(text: str) -> str:
    return _html.escape(text, quote=True)


def subgraph(graph: ProjectGraph, focus: str, *, max_depth: int | None = None) -> ProjectGraph:
    """局部展开（§8.3）：取以 ``focus`` 为根的 ``contains`` 子树。

    返回 ``focus`` 节点 + 其 ``contains`` 后代（至 ``max_depth`` 层，None 表示全部）
    + 两端都在保留集内的边（含子树内 depends/calls）。``focus`` 不存在时返回空图。
    """
    if max_depth is None:
        max_depth = 1 << 30
    if focus not in {n["id"] for n in graph.nodes}:
        return ProjectGraph()

    keep = {focus}
    depth = {focus: 0}
    frontier = [focus]
    while frontier:
        cur = frontier.pop()
        d = depth[cur]
        if d >= max_depth:
            continue
        for e in graph.edges:
            if e["kind"] == "contains" and e["source"] == cur:
                tgt = e["target"]
                if tgt not in keep:
                    keep.add(tgt)
                    depth[tgt] = d + 1
                    frontier.append(tgt)

    nodes = [n for n in graph.nodes if n["id"] in keep]
    edges = [e for e in graph.edges if e["source"] in keep and e["target"] in keep]
    return ProjectGraph(nodes=nodes, edges=edges)


def collapse(graph: ProjectGraph, *, kinds: tuple[str, ...] = ("module", "feature")) -> ProjectGraph:
    """折叠（§8.3「不默认展开所有方法」）：仅保留指定 kind 的节点及其相互边。

    默认隐藏 ``entity``（方法），只留 ``module`` + ``feature``。
    """
    keep = {n["id"] for n in graph.nodes if n["kind"] in kinds}
    nodes = [n for n in graph.nodes if n["id"] in keep]
    edges = [e for e in graph.edges if e["source"] in keep and e["target"] in keep]
    return ProjectGraph(nodes=nodes, edges=edges)


def render_mermaid(
    graph: ProjectGraph,
    *,
    focus: str | None = None,
    max_depth: int | None = None,
) -> str:
    """渲染为 Mermaid ``flowchart TB``（供 Markdown 嵌入）。

    ``contains`` 用实线 ``-->``，``depends``/``calls`` 用虚线 ``-.->``。
    """
    if focus is not None:
        graph = subgraph(graph, focus, max_depth=max_depth)

    lines = [
        "flowchart TB",
        "classDef added fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#166534",
        "classDef modified fill:#dbeafe,stroke:#386CF6,stroke-width:2px,color:#1e3a8a",
        "classDef deleted fill:#fee2e2,stroke:#dc2626,stroke-width:2px,color:#b91c1c",
        "classDef related fill:#CFFAFE,stroke:#13A8B8,stroke-dasharray:4 2,color:#0e7490",
        "classDef unchanged fill:#f3f4f6,stroke:#9ca3af,color:#6b7280",
    ]
    id_map = {n["id"]: f"n{i}" for i, n in enumerate(graph.nodes)}
    for i, n in enumerate(graph.nodes):
        label = (n.get("label") or n["id"]).replace('"', "'")
        status = n.get("status", "unchanged")
        lines.append(f'  n{i}["{label}"]:::{status}')
    for e in graph.edges:
        src, tgt = id_map.get(e["source"]), id_map.get(e["target"])
        if src is None or tgt is None:
            continue
        arrow = "-->" if e["kind"] == "contains" else "-.->"
        lines.append(f"  {src} {arrow} {tgt}")
    return "\n".join(lines)


def render_svg(
    graph: ProjectGraph,
    *,
    focus: str | None = None,
    max_depth: int | None = None,
    node_width: int = 150,
    node_height: int = 46,
    h_gap: int = 28,
    v_gap: int = 56,
    font_size: int = 13,
    margin: int = 24,
) -> str:
    """渲染为独立 SVG 字符串（可直接嵌入 HTML，无需 JS）。

    ``focus`` 触发局部展开；``max_depth`` 控制展开深度。``contains`` 为树骨架，
    ``depends``/``calls`` 作为跨层虚线叠加。底部附状态 / 边类型图例。
    """
    if focus is not None:
        graph = subgraph(graph, focus, max_depth=max_depth)

    nodes = graph.nodes
    edges = graph.edges
    if not nodes:
        return (
            '<svg xmlns="http://www.w3.org/2000/svg" width="300" height="80">'
            '<text x="20" y="40" font-size="14" fill="#6b7280">无结构数据</text></svg>'
        )

    contains_edges = [e for e in edges if e["kind"] == "contains"]
    cross_edges = [e for e in edges if e["kind"] != "contains"]

    children: dict[str, list[str]] = {}
    for e in contains_edges:
        children.setdefault(e["source"], []).append(e["target"])
    has_parent = {e["target"] for e in contains_edges}
    roots = [n["id"] for n in nodes if n["id"] not in has_parent]

    depth: dict[str, int] = {}
    for r in roots:
        depth[r] = 0
        stack = [r]
        while stack:
            cur = stack.pop()
            for c in children.get(cur, []):
                depth[c] = depth[cur] + 1
                stack.append(c)

    x_of: dict[str, float] = {}
    next_x = [0]

    def assign(nid: str) -> float:
        kids = children.get(nid, [])
        if kids:
            x = sum(assign(k) for k in kids) / len(kids)
        else:
            x = float(next_x[0])
            next_x[0] += 1
        x_of[nid] = x
        return x

    for r in roots:
        assign(r)

    max_x = max(x_of.values(), default=0.0)
    max_depth = max(depth.values(), default=0)

    def px(x: float) -> float:
        return margin + x * (node_width + h_gap)

    def py(d: int) -> float:
        return margin + d * (node_height + v_gap)

    width = int(px(max_x) + node_width + margin)
    legend_height = 34
    height = int(py(max_depth) + node_height + margin + legend_height)

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" font-family="sans-serif">'
    ]

    # 跨层边（depends / calls），画在节点之下。
    for e in cross_edges:
        src, tgt = e["source"], e["target"]
        if src in x_of and tgt in x_of:
            x1 = px(x_of[src]) + node_width / 2
            y1 = py(depth[src]) + node_height / 2
            x2 = px(x_of[tgt]) + node_width / 2
            y2 = py(depth[tgt]) + node_height / 2
            color = _CROSS_STROKE.get(e["kind"], "#94a3b8")
            parts.append(
                f'<line x1="{x1:.0f}" y1="{y1:.0f}" x2="{x2:.0f}" y2="{y2:.0f}" '
                f'stroke="{color}" stroke-width="1.3" stroke-dasharray="4 3" opacity="0.7"/>'
            )

    # 层级边（contains）。
    for e in contains_edges:
        src, tgt = e["source"], e["target"]
        if src in x_of and tgt in x_of:
            x1 = px(x_of[src]) + node_width / 2
            y1 = py(depth[src]) + node_height
            x2 = px(x_of[tgt]) + node_width / 2
            y2 = py(depth[tgt])
            parts.append(
                f'<line x1="{x1:.0f}" y1="{y1:.0f}" x2="{x2:.0f}" y2="{y2:.0f}" '
                f'stroke="#cbd5e1" stroke-width="1.5"/>'
            )

    # 节点。
    for n in nodes:
        nid = n["id"]
        if nid not in x_of:
            continue
        x = px(x_of[nid])
        y = py(depth[nid])
        status = n.get("status", "unchanged")
        fill = _FILL.get(status, _FILL["unchanged"])
        stroke = _STROKE.get(status, _STROKE["unchanged"])
        label = _escape(n.get("label") or nid)
        dash = ' stroke-dasharray="6 3"' if status == "related" else ""
        parts.append(
            f'<rect x="{x:.0f}" y="{y:.0f}" width="{node_width}" height="{node_height}" '
            f'rx="8" fill="{fill}" stroke="{stroke}" stroke-width="1.5"{dash}/>'
        )
        parts.append(
            f'<text x="{x + node_width / 2:.0f}" y="{y + node_height / 2 + font_size / 2 - 2:.0f}" '
            f'text-anchor="middle" font-size="{font_size}" fill="#111827">{label}</text>'
        )

    # 图例。
    legend_y = py(max_depth) + node_height + 18
    items = [
        (_FILL["added"], _STROKE["added"], "", "新增"),
        (_FILL["modified"], _STROKE["modified"], "", "修改"),
        (_FILL["deleted"], _STROKE["deleted"], "", "删除"),
        (_FILL["related"], _STROKE["related"], ' stroke-dasharray="6 3"', "相关"),
        (_FILL["unchanged"], _STROKE["unchanged"], "", "未改动"),
        (None, _CROSS_STROKE["depends"], ' stroke-dasharray="4 3"', "depends"),
        (None, _CROSS_STROKE["calls"], ' stroke-dasharray="4 3"', "calls"),
    ]
    lx = margin
    for fill, stroke, extra, text in items:
        if fill is not None:
            parts.append(
                f'<rect x="{lx:.0f}" y="{legend_y:.0f}" width="12" height="12" rx="3" '
                f'fill="{fill}" stroke="{stroke}" stroke-width="1.3"{extra}/>'
            )
        else:
            parts.append(
                f'<line x1="{lx:.0f}" y1="{legend_y + 6:.0f}" x2="{lx + 12:.0f}" y2="{legend_y + 6:.0f}" '
                f'stroke="{stroke}" stroke-width="1.3"{extra}/>'
            )
        parts.append(
            f'<text x="{lx + 17:.0f}" y="{legend_y + 10:.0f}" font-size="11" fill="#475569">{text}</text>'
        )
        lx += 92

    parts.append("</svg>")
    return "".join(parts)


# 参与「文件级 AST 图」的声明节点类型（类 / 方法 / 函数 / 箭头）；其余语句级节点
# （if/for/call/variable/return 等）不入图，避免大文件图过于密集。
_AST_GRAPH_TYPES = ("class", "method", "function", "arrow")


def _ast_graph_label(node: dict) -> str:
    """AST 声明节点的图标签：类显示名；方法/函数显示 ``name(params)``。"""
    name = node.get("name") or ""
    params = node.get("params") or []
    if node["type"] == "class":
        return name or "(class)"
    if name and params:
        return f"{name}({', '.join(params)})"
    if name:
        return name
    return node["type"]


def render_ast_svg(
    root: dict,
    *,
    file_label: str = "",
    node_width: int = 150,
    node_height: int = 38,
    h_gap: int = 20,
    v_gap: int = 44,
    font_size: int = 12,
    margin: int = 20,
) -> str:
    """把单个文件的 AST 渲染为「整洁树」SVG 图（文件级 AST 详情，§26）。

    与结构图共用同一套五态色板（``_FILL``/``_STROKE``）：新增绿 / 修改蓝 / 相关青 /
    未改动灰，框内文字为类名或 ``name(params)``。图节点只保留**声明节点**
    （类 / 方法 / 函数 / 箭头），以「文件」框为根；语句级节点不入图。

    ``root`` 为 ``parse_source`` 产出的 AST 根（``type="program"``），节点已由
    ``FileAstBuilder`` 标注 ``status``。
    """

    def _flatten():
        nodes = [
            {"id": "root", "kind": "file", "label": file_label or "(file)",
             "status": root.get("status", "unchanged")},
        ]
        edges: list[dict] = []
        counter = [0]

        def walk(node: dict, parent_id: str) -> None:
            for c in node.get("children", []):
                if c.get("type") in _AST_GRAPH_TYPES:
                    cid = f"n{counter[0]}"
                    counter[0] += 1
                    nodes.append({
                        "id": cid, "kind": c["type"],
                        "label": _ast_graph_label(c),
                        "status": c.get("status", "unchanged"),
                    })
                    edges.append({"source": parent_id, "target": cid, "kind": "contains"})
                    walk(c, cid)
                else:
                    # 语句级节点不入图，但其内部可能嵌套声明（如 if 里的函数），继续下探。
                    walk(c, parent_id)

        walk(root, "root")
        return nodes, edges

    nodes, edges = _flatten()
    if len(nodes) <= 1:
        return (
            '<svg xmlns="http://www.w3.org/2000/svg" width="300" height="70">'
            '<text x="20" y="40" font-size="14" fill="#6b7280">（无类 / 函数声明）</text></svg>'
        )

    # 按最长标签自适应框宽。
    label_px = max(len(n["label"]) for n in nodes) * (font_size * 0.62) + 28
    node_width = max(node_width, min(280, int(label_px)))

    children: dict[str, list[str]] = {}
    for e in edges:
        children.setdefault(e["source"], []).append(e["target"])
    has_parent = {e["target"] for e in edges}
    roots = [n["id"] for n in nodes if n["id"] not in has_parent]

    depth: dict[str, int] = {}
    for r in roots:
        depth[r] = 0
        stack = [r]
        while stack:
            cur = stack.pop()
            for c in children.get(cur, []):
                depth[c] = depth[cur] + 1
                stack.append(c)

    x_of: dict[str, float] = {}
    next_x = [0]

    def assign(nid: str) -> float:
        kids = children.get(nid, [])
        if kids:
            x = sum(assign(k) for k in kids) / len(kids)
        else:
            x = float(next_x[0])
            next_x[0] += 1
        x_of[nid] = x
        return x

    for r in roots:
        assign(r)

    max_x = max(x_of.values(), default=0.0)
    max_depth = max(depth.values(), default=0)

    def px(x: float) -> float:
        return margin + x * (node_width + h_gap)

    def py(d: int) -> float:
        return margin + d * (node_height + v_gap)

    width = int(px(max_x) + node_width + margin)
    legend_height = 30
    height = int(py(max_depth) + node_height + margin + legend_height)

    parts = [
        f'<svg class="ast-svg" xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" font-family="sans-serif">'
    ]

    # 边（父 → 子，实线）。
    for e in edges:
        src, tgt = e["source"], e["target"]
        if src in x_of and tgt in x_of:
            x1 = px(x_of[src]) + node_width / 2
            y1 = py(depth[src]) + node_height
            x2 = px(x_of[tgt]) + node_width / 2
            y2 = py(depth[tgt])
            parts.append(
                f'<line x1="{x1:.0f}" y1="{y1:.0f}" x2="{x2:.0f}" y2="{y2:.0f}" '
                f'stroke="#cbd5e1" stroke-width="1.4"/>'
            )

    # 节点。
    for n in nodes:
        nid = n["id"]
        if nid not in x_of:
            continue
        x = px(x_of[nid])
        y = py(depth[nid])
        status = n.get("status", "unchanged")
        fill = _FILL.get(status, _FILL["unchanged"])
        stroke = _STROKE.get(status, _STROKE["unchanged"])
        label = _escape(n["label"])
        dash = ' stroke-dasharray="6 3"' if status == "related" else ""
        parts.append(
            f'<rect x="{x:.0f}" y="{y:.0f}" width="{node_width}" height="{node_height}" '
            f'rx="7" fill="{fill}" stroke="{stroke}" stroke-width="1.5"{dash}/>'
        )
        parts.append(
            f'<text x="{x + node_width / 2:.0f}" y="{y + node_height / 2 + font_size / 2 - 2:.0f}" '
            f'text-anchor="middle" font-size="{font_size}" fill="#111827">{label}</text>'
        )

    # 图例（仅状态，无 depends/calls）。
    legend_y = py(max_depth) + node_height + 16
    items = [
        (_FILL["added"], _STROKE["added"], "", "新增"),
        (_FILL["modified"], _STROKE["modified"], "", "修改"),
        (_FILL["related"], _STROKE["related"], ' stroke-dasharray="6 3"', "相关"),
        (_FILL["unchanged"], _STROKE["unchanged"], "", "未改动"),
    ]
    lx = margin
    for fill, stroke, extra, text in items:
        parts.append(
            f'<rect x="{lx:.0f}" y="{legend_y:.0f}" width="12" height="12" rx="3" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="1.3"{extra}/>'
        )
        parts.append(
            f'<text x="{lx + 17:.0f}" y="{legend_y + 10:.0f}" font-size="11" fill="#475569">{text}</text>'
        )
        lx += 78

    parts.append("</svg>")
    return "".join(parts)


def render_interactive_svg(
    graph: ProjectGraph,
    *,
    node_width: int = 150,
    node_height: int = 46,
    h_gap: int = 28,
    v_gap: int = 56,
    font_size: int = 13,
    margin: int = 24,
) -> str:
    """渲染为**完整**结构图 SVG（P9 Architecture Explorer 的静态骨架）。

    与 :func:`render_svg` 的区别：渲染**全部**节点（不折叠），每个节点 / 边都带
    ``data-id`` / ``data-label`` / ``data-kind`` / ``data-status`` / ``data-module`` /
    ``data-file`` 等标记，前端 JS 据此做**局部展开/折叠**、**风险联动高亮**与
    **节点详情**。

    ``contains`` 为树骨架（实线），``depends``/``calls`` 为跨层虚线；布局与
    :func:`render_svg` 一致（整洁树 + 叶节点左到右 x 分配）。

    深色画布配色（§25.5.A/B）：Added 绿 / Modified 蓝 / Deleted 红 / Related 青 / Unchanged 灰，文字浅色，
    配合报告页的 ``.architecture-canvas`` 深色底。颜色只表达状态，不改节点事实状态
    与图数据/关系计算。
    """
    nodes = graph.nodes
    edges = graph.edges
    if not nodes:
        return (
            '<svg xmlns="http://www.w3.org/2000/svg" width="300" height="80">'
            '<text x="20" y="40" font-size="14" fill="#A9B8D6">无结构数据</text></svg>'
        )

    # 深色画布节点色板（§25.5.B）：与浅色 render_svg 分离。
    _dfill = {
        "added": "#1E4A2E", "modified": "#2B4BC8", "deleted": "#4A2222",
        "related": "#123F4A", "unchanged": "#223047",
    }
    _dstroke = {
        "added": "#4ADE80", "modified": "#7DA2FF", "deleted": "#F87171",
        "related": "#2DB8C8", "unchanged": "#3A4A66",
    }
    _dcross = {"depends": "#A78BFA", "calls": "#38BDF8"}
    _text = "#D6E0F2"
    _edge = "#33445F"

    contains_edges = [e for e in edges if e["kind"] == "contains"]
    cross_edges = [e for e in edges if e["kind"] != "contains"]

    children: dict[str, list[str]] = {}
    for e in contains_edges:
        children.setdefault(e["source"], []).append(e["target"])
    has_parent = {e["target"] for e in contains_edges}
    roots = [n["id"] for n in nodes if n["id"] not in has_parent]

    depth: dict[str, int] = {}
    for r in roots:
        depth[r] = 0
        stack = [r]
        while stack:
            cur = stack.pop()
            for c in children.get(cur, []):
                depth[c] = depth[cur] + 1
                stack.append(c)

    x_of: dict[str, float] = {}
    next_x = [0]

    def assign(nid: str) -> float:
        kids = children.get(nid, [])
        if kids:
            x = sum(assign(k) for k in kids) / len(kids)
        else:
            x = float(next_x[0])
            next_x[0] += 1
        x_of[nid] = x
        return x

    for r in roots:
        assign(r)

    max_x = max(x_of.values(), default=0.0)
    max_depth = max(depth.values(), default=0)

    def px(x: float) -> float:
        return margin + x * (node_width + h_gap)

    def py(d: int) -> float:
        return margin + d * (node_height + v_gap)

    width = int(px(max_x) + node_width + margin)
    legend_height = 34
    height = int(py(max_depth) + node_height + margin + legend_height)

    parts = [
        f'<svg class="arch-svg" xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" font-family="sans-serif">'
    ]

    # 跨层边（depends / calls）。
    for e in cross_edges:
        src, tgt = e["source"], e["target"]
        if src in x_of and tgt in x_of:
            color = _dcross.get(e["kind"], "#7C8DB5")
            parts.append(
                f'<line class="edge cross" data-source="{_escape(src)}" data-target="{_escape(tgt)}" '
                f'data-kind="{_escape(e["kind"])}" '
                f'x1="{px(x_of[src]) + node_width / 2:.0f}" y1="{py(depth[src]) + node_height / 2:.0f}" '
                f'x2="{px(x_of[tgt]) + node_width / 2:.0f}" y2="{py(depth[tgt]) + node_height / 2:.0f}" '
                f'stroke="{color}" stroke-width="1.3" stroke-dasharray="4 3" opacity="0.7"/>'
            )

    # 层级边（contains）。
    for e in contains_edges:
        src, tgt = e["source"], e["target"]
        if src in x_of and tgt in x_of:
            parts.append(
                f'<line class="edge contains" data-source="{_escape(src)}" data-target="{_escape(tgt)}" '
                f'data-kind="contains" '
                f'x1="{px(x_of[src]) + node_width / 2:.0f}" y1="{py(depth[src]) + node_height:.0f}" '
                f'x2="{px(x_of[tgt]) + node_width / 2:.0f}" y2="{py(depth[tgt]):.0f}" '
                f'stroke="{_edge}" stroke-width="1.5"/>'
            )

    # 节点（全部，不折叠；折叠由前端 JS 按 data-* 控制）。
    for n in nodes:
        nid = n["id"]
        if nid not in x_of:
            continue
        x = px(x_of[nid])
        y = py(depth[nid])
        status = n.get("status", "unchanged")
        fill = _dfill.get(status, _dfill["unchanged"])
        stroke = _dstroke.get(status, _dstroke["unchanged"])
        label = _escape(n.get("label") or nid)
        dash = ' stroke-dasharray="6 3"' if status == "related" else ""
        has_kids = "1" if nid in children else "0"
        parts.append(
            f'<g class="node" data-id="{_escape(nid)}" data-label="{label}" data-kind="{_escape(n["kind"])}" '
            f'data-status="{_escape(status)}" data-module="{_escape(n.get("module") or "")}" '
            f'data-file="{_escape(n.get("file") or "")}" data-line="{_escape(str(n.get("line") or ""))}" '
            f'data-haskids="{has_kids}">'
            f'<rect class="node-rect" x="{x:.0f}" y="{y:.0f}" width="{node_width}" height="{node_height}" '
            f'rx="8" fill="{fill}" stroke="{stroke}" stroke-width="1.5"{dash}/>'
            f'<text x="{x + node_width / 2:.0f}" y="{y + node_height / 2 + font_size / 2 - 2:.0f}" '
            f'text-anchor="middle" font-size="{font_size}" fill="{_text}">{label}</text>'
            f'</g>'
        )

    # 图例。
    legend_y = py(max_depth) + node_height + 18
    items = [
        (_dfill["added"], _dstroke["added"], "", "新增"),
        (_dfill["modified"], _dstroke["modified"], "", "修改"),
        (_dfill["deleted"], _dstroke["deleted"], "", "删除"),
        (_dfill["related"], _dstroke["related"], ' stroke-dasharray="6 3"', "相关"),
        (_dfill["unchanged"], _dstroke["unchanged"], "", "未改动"),
        (None, _dcross["depends"], ' stroke-dasharray="4 3"', "depends"),
        (None, _dcross["calls"], ' stroke-dasharray="4 3"', "calls"),
    ]
    lx = margin
    for fill, stroke, extra, text in items:
        if fill is not None:
            parts.append(
                f'<rect x="{lx:.0f}" y="{legend_y:.0f}" width="12" height="12" rx="3" '
                f'fill="{fill}" stroke="{stroke}" stroke-width="1.3"{extra}/>'
            )
        else:
            parts.append(
                f'<line x1="{lx:.0f}" y1="{legend_y + 6:.0f}" x2="{lx + 12:.0f}" y2="{legend_y + 6:.0f}" '
                f'stroke="{stroke}" stroke-width="1.3"{extra}/>'
            )
        parts.append(
            f'<text x="{lx + 17:.0f}" y="{legend_y + 10:.0f}" font-size="11" fill="#A9B8D6">{text}</text>'
        )
        lx += 92

    parts.append("</svg>")
    return "".join(parts)
