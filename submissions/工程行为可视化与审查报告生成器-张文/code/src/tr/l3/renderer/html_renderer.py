"""HTML Renderer：ReviewReport → 自包含、可交互的单文件报告（开发文档 §8 / §10.1 / P4）。

无外部依赖：内联 CSS + 原生 JS。交互包括：

- 左侧章节目录 + 平滑滚动（§8.1 连续可滚动文档）；
- Architecture Explorer（P9）：完整结构图 + 点击节点局部展开/折叠 + 风险联动高亮 +
  节点详情面板 + 缩放（放大/缩小/适应窗口/Ctrl 滚轮）（§8.3）；
- 修改表：点击表头排序，文件链接跳转到对应 Diff（§8.4）；
- Diff 详情：逐文件彩色 unified diff（来自 change_records.metadata.unified_diff）；
- 统计图：CSS 柱状图（操作分布、测试通过率）。

图数据复用 :class:`~tr.l3.models.project_model.ProjectGraph`，由 ``graph_renderer``
的 :func:`render_interactive_svg` 渲染为带 ``data-*`` 标记的完整 SVG，前端 JS 据
``data-id`` / ``data-kind`` / ``data-haskids`` 做局部展开，据嵌入的风险联动映射
（``RISK_NODES``）高亮命中节点。
"""

from __future__ import annotations

import html as _html
import json
import re

from tr.l3.analysis.aggregation import EvidenceLinker
from tr.l3.builders import _common
from tr.l3.models.report_model import ReviewReport
from tr.l3.renderer.graph_renderer import render_ast_svg, render_interactive_svg

_OP_COLORS = {
    "CREATE": "#16a34a",
    "MODIFY": "#2563eb",
    "DELETE": "#dc2626",
    "UNKNOWN": "#9ca3af",
}

_STATUS_LABELS = {
    "added": "新增", "modified": "修改", "deleted": "删除",
    "related": "相关", "unchanged": "未改动", "source_unavailable": "不可用",
}


def _esc(value) -> str:
    return _html.escape(str(value), quote=True)


def _anchor(s: str) -> str:
    return re.sub(r"[^0-9A-Za-z_-]", "-", s)


def _ring_chart(pct: int, size: int = 44, center: str | None = None) -> str:
    """测试通过率环形图（§25.4.1 / §25.4.6）：纯内联 SVG，无外部依赖。可选中心文字。"""
    pct = max(0, min(100, int(pct)))
    r = (size - 8) / 2
    cx = cy = size / 2
    c = 2 * 3.141592653589793 * r
    off = c * (1 - pct / 100)
    color = "#169B72" if pct >= 80 else ("#E9A23B" if pct >= 50 else "#E05252")
    sw = max(5, round(size / 9))
    center_html = (
        f'<text x="{cx}" y="{cy}" text-anchor="middle" dominant-baseline="central" '
        f'font-size="{round(size / 4)}" fill="#334155" font-weight="700">{_esc(center)}</text>'
        if center
        else ""
    )
    return (
        f'<svg class="ring" width="{size}" height="{size}" viewBox="0 0 {size} {size}" aria-hidden="true">'
        f'<circle cx="{cx}" cy="{cy}" r="{r:.1f}" fill="none" stroke="#E4E9F1" stroke-width="{sw}"/>'
        f'<circle cx="{cx}" cy="{cy}" r="{r:.1f}" fill="none" stroke="{color}" stroke-width="{sw}" '
        f'stroke-linecap="round" stroke-dasharray="{c:.1f}" stroke-dashoffset="{off:.1f}" '
        f'transform="rotate(-90 {cx} {cy})"/>'
        f'{center_html}'
        "</svg>"
    )


def _stat_card(cls: str, label: str, value: str, svg: str | None = None) -> str:
    """主题化指标卡（§25.4.1）：大号主数字 + 可选环形图。"""
    main = (
        f'<div class="stat-main">{svg}<span class="num">{_esc(value)}</span></div>'
        if svg
        else f'<span class="num">{_esc(value)}</span>'
    )
    return f'<div class="card stat-card {cls}">{main}<div class="lbl">{_esc(label)}</div></div>'


def _focus_items(report: ReviewReport) -> str:
    """Overview 右栏「需人工重点关注」：最高严重度风险（§25.4.1 第三层，仅展示已有数据）。"""
    risk_sev = {"R4": 4, "R3": 3, "R2": 2, "R1": 1}
    risks = sorted(report.risks, key=lambda r: -risk_sev.get(r.severity, 0))[:3]
    items = "".join(
        f'<li><span class="rsev rsev-{_esc(r.severity.lower())}">{_esc(r.severity)}</span>'
        f' {_esc(r.summary)}</li>'
        for r in risks
    ) or '<li class="muted">无风险记录</li>'
    return f'<ul class="focus-list">{items}</ul>'


def _colorize_diff(diff: str) -> str:
    out: list[str] = []
    for line in diff.splitlines():
        if line.startswith("+") and not line.startswith("+++"):
            cls = "add"
        elif line.startswith("-") and not line.startswith("---"):
            cls = "del"
        elif line.startswith("@@"):
            cls = "hunk"
        else:
            cls = "ctx"
        out.append(f'<span class="{cls}">{_esc(line)}</span>')
    return "\n".join(out)


_ANNOTATION_TYPE_LABELS = {
    "PROJECT_CONTEXT": "语境",
    "CHANGE_EXPLANATION": "修改说明",
    "RELATIONSHIP_INFERENCE": "关系推断",
}


def _node_label(report: ReviewReport, node_id: str) -> str:
    """把结构图 node_id 解析为可读 label（用于注释面板）。"""
    for n in report.project_graph.nodes:
        if n["id"] == node_id:
            return n.get("label") or node_id
    return node_id


def _risk_node_map(report: ReviewReport) -> dict[str, list[str]]:
    """风险 → 结构图节点联动映射（P9 风险联动）。

    每条风险可能带 L2 定位字段（``node_id`` / ``symbol_id`` / ``change_id``），据此
    把风险挂到结构图节点上：``symbol_id`` 命中 feature 节点（其 id 即 symbol id）；
    ``node_id`` 命中 module 节点；``change_id`` 经变更记录 → 文件 → ``module:<stem>``。
    三者都不命中的风险不进入映射（无法在结构图上定位）。
    """
    nodes = report.project_graph.nodes
    node_ids = {n["id"] for n in nodes}
    module_by_label = {
        n.get("label"): n["id"]
        for n in nodes
        if n["kind"] == "module"
    }
    # 文件 → 模块节点 id（从结构图节点反推，正确处理子目录文件的模块归属）。
    file_to_module = {
        n["file"]: module_by_label.get(n["module"])
        for n in nodes
        if n.get("file") and n.get("module") in module_by_label
    }
    change_to_file = {ec.change_id: ec.file for ec in report.changes.entity_changes}
    result: dict[str, list[str]] = {}
    for r in report.risks:
        linked: set[str] = set()
        if r.symbol_id and r.symbol_id in node_ids:
            linked.add(r.symbol_id)
        if r.node_id and r.node_id in node_ids:
            linked.add(r.node_id)
        if r.change_id and r.change_id in change_to_file:
            mid = file_to_module.get(change_to_file[r.change_id])
            if mid:
                linked.add(mid)
        if linked:
            result[r.risk_id] = sorted(linked)
    return result


def _evidence_badges(report: ReviewReport, refs: list[str]) -> str:
    """把 evidence_refs 渲染为可点击的证据徽章，跳转 trace.html 对应表。"""
    risk_ids = {r.risk_id for r in report.risks}
    change_ids = {ec.change_id for ec in report.changes.entity_changes}
    out: list[str] = []
    for ref in refs:
        if ref in risk_ids:
            href = f"trace.html#risks/{_esc(ref)}"
        elif ref in change_ids:
            href = f"trace.html#changes/{_esc(ref)}"
        else:
            href = f"trace.html#events/{_esc(ref)}"
        out.append(f'<a class="ev-chip" href="{href}">{_esc(ref)}</a>')
    return "".join(out)


def _evidence_text_items(report: ReviewReport, blocks) -> str:
    """渲染一组 EvidenceLinkedText 为带证据徽章的列表。"""
    if not blocks:
        return '<p class="muted">（无）</p>'
    items = "".join(
        f"<li>{_esc(b.content)} {_evidence_badges(report, b.evidence_refs)}</li>"
        for b in blocks
    )
    return f"<ul>{items}</ul>"


def _render_llm_section(report: ReviewReport) -> str:
    """渲染「07 · AI 解读」段：LLM 解释文字，明确标注非事实、可回溯。"""
    narrative = report.llm_report
    st = report.llm_status
    if narrative is None:
        err = f"：{_esc(st.error)}" if st.error else ""
        return (
            f'<p class="muted">LLM 增强未生成报告文字（状态 {_esc(st.status)}{err}）。'
            "报告与结构图仍为程序确定性结果。</p>"
        )

    status_line = (
        f"状态：{_esc(st.status)}"
        + (f" · 模型：{_esc(st.model)}" if st.model else "")
        + (f" · 生成于：{_esc((st.generated_at or '')[:19])}" if st.generated_at else "")
    )
    blocks = [
        ("执行摘要", f"<p>{_esc(narrative.executive_summary) or '<span class=&quot;muted&quot;>（无）</span>'}</p>"),
        ("修改解读", _evidence_text_items(report, narrative.change_overview)),
        ("模块摘要", _evidence_text_items(report, narrative.module_summaries)),
        ("风险解读", _evidence_text_items(report, narrative.risk_explanations)),
        ("测试说明", f"<p>{_esc(narrative.test_summary) or '<span class=&quot;muted&quot;>（无）</span>'}</p>"),
        ("审查要点", _evidence_text_items(report, narrative.review_points)),
        ("局限性", "<ul>" + "".join(f"<li>{_esc(x)}</li>" for x in narrative.limitations) + "</ul>"
         if narrative.limitations else '<p class="muted">（无）</p>'),
    ]
    body = "".join(
        f'<div class="llm-block"><h3>{_esc(title)}'
        '<span class="ai-chip">LLM Generated</span></h3>'
        f'{content}</div>'
        for title, content in blocks
    )
    return (
        f'<div class="llm-status">{status_line}</div>{body}'
        '<p class="muted">以上为 LLM 生成的自然语言解释，非程序事实；'
        '带证据徽章的文字可点击回溯到 trace.html 原始记录。</p>'
    )


def _render_annotations(report: ReviewReport) -> str:
    """渲染节点注释面板（P6 注释面板）：DiagramAnnotation → 可读表格。"""
    if not report.annotations:
        return '<p class="muted">无节点注释（LLM 未启用）。</p>'
    rows = ""
    for a in report.annotations:
        label = _node_label(report, a.node_id)
        type_label = _ANNOTATION_TYPE_LABELS.get(a.annotation_type, a.annotation_type)
        text = " / ".join(
            t for t in (a.responsibility, a.change_explanation, a.relationship_inference) if t
        ) or "（无描述）"
        rows += (
            f'<tr><td>{_esc(label)}</td>'
            f'<td><span class="badge">{_esc(type_label)}</span></td>'
            f"<td>{_esc(text)}</td><td>{a.confidence:.0%}</td>"
            f"<td>{_evidence_badges(report, a.evidence_refs)}</td></tr>"
        )
    return (
        '<h3 style="font-size:14px;margin-top:24px;">节点注释 '
        '<span class="llm-badge">LLM 解释</span></h3>'
        '<table><thead><tr><th>节点</th><th>类型</th><th>注释</th><th>置信度</th><th>证据</th></tr></thead>'
        f"<tbody>{rows}</tbody></table>"
    )


def _render_architecture_overview(report: ReviewReport) -> str:
    """渲染 LLM 整理后的 Architecture 模块总览（语义模块方块，五态配色）。

    每个模块以一个可点击方块（``<details>``）展示，按五态（增/改/删/相关/未改动）
    着色，点击展开该模块下的具体方法；LLM 未启用 / 失败时返回空字符串，前端回退到
    程序原始文件模块结构图。方块状态由成员实体推导（见
    :func:`tr.l3.builders._common.semantic_module_status`）。
    """
    org = report.architecture_organization
    if org is None or not org.groups:
        return ""

    nodes = report.project_graph.nodes
    id_to_label = {n["id"]: (n.get("label") or n["id"]) for n in nodes}
    id_to_file = {n["id"]: n.get("file") for n in nodes if n.get("file")}

    # 文件 → 本轮操作集合（语义模块「增」态判定）。
    file_ops: dict[str, set[str]] = {}
    for ec in report.changes.entity_changes:
        file_ops.setdefault(ec.file, set()).add(ec.operation)

    group_name = {g.id: (g.name or g.id) for g in org.groups}
    status_labels = {
        "added": "新增", "modified": "修改", "deleted": "删除",
        "related": "相关", "unchanged": "未改动",
    }

    cards = []
    for g in org.groups:
        status = _common.semantic_module_status(g.members, nodes, file_ops)
        members_html = "".join(
            f'<li><span>{_esc(id_to_label.get(m, m))}</span>'
            f'<span class="org-file">{_esc(id_to_file.get(m, "") or "")}</span></li>'
            for m in g.members
        )
        rels = [
            r for r in org.key_relationships
            if r.source == g.id and r.target in group_name
        ]
        rels_html = "".join(
            f'<div class="org-rel">→ <span class="org-rel-target">{_esc(group_name[r.target])}</span>'
            f'<span class="org-rel-reason">{_esc(r.reason)}</span></div>'
            for r in rels
        )
        cards.append(
            f'<details class="org-module st-{status}"><summary>'
            '<div class="org-summary">'
            f'<span class="org-name">{_esc(g.name or g.id)}</span>'
            f'<span class="org-imp">{_esc(g.importance)}</span>'
            f'<span class="org-status st-{status}">{status_labels[status]}</span>'
            f'<span class="org-count">{len(g.members)} 个实体</span>'
            '</div>'
            f'<span class="org-desc">{_esc(g.description)}</span>'
            '</summary>'
            f'<ul class="org-members">{members_html}</ul>'
            + (f'<div class="org-rels">{rels_html}</div>' if rels_html else '')
            + '</details>'
        )

    legend = "".join(
        f'<span class="org-status st-{s}">{label}</span>'
        for s, label in status_labels.items()
    )
    overview = f'<p class="org-overview-text">{_esc(org.overview)}</p>' if org.overview else ""
    return (
        '<div class="org-overview">'
        '<div class="org-overview-head">'
        '<span class="llm-badge">LLM Organized</span>'
        f'<span class="org-legend-line">{legend}</span>'
        '<button class="view-btn" id="org-raw-toggle" type="button">查看完整结构图</button>'
        '</div>'
        f'{overview}'
        f'<div class="org-grid">{"".join(cards)}</div>'
        '</div>'
    )


_SEVERITY_ORDER = {"CRITICAL": 5, "HIGH": 4, "MEDIUM": 3, "LOW": 2, "INFO": 1}


def _render_file_ast(report: ReviewReport) -> str:
    """渲染「文件级 AST 详情」（开发文档 §26）：点击文件名展开该文件的结构 AST **图**。

    每个源文件一个可折叠 ``<details>``，内含该文件的整洁树 SVG 图（以「文件」框为根，
    类 / 方法 / 函数 / 箭头为节点，边表父子关系）。节点按五态着色（新增绿 / 修改蓝 /
    相关青 / 未改动灰），与结构图同一套色板；LLM 不参与 AST 构建，此区块始终由程序
    确定性解析生成；``file_asts`` 为空时返回空字符串。
    """
    if not report.file_asts:
        return ""

    blocks: list[str] = []
    for f in report.file_asts:
        status = f.status
        status_label = _STATUS_LABELS.get(status, status)
        lang_badge = f'<span class="ast-lang">{_esc(f.language or "")}</span>' if f.language else ""
        count = f'<span class="ast-count">{f.node_count} 节点</span>'
        if f.root is None:
            body = f'<p class="muted ast-error">{_esc(f.error or "解析不可用")}</p>'
        else:
            body = (
                '<div class="ast-graph-wrap">'
                f'{render_ast_svg(f.root, file_label=f.relative_path)}'
                "</div>"
            )
        blocks.append(
            f'<details class="file-ast st-{status}"><summary>'
            f'<span class="ast-file">{_esc(f.relative_path)}</span>'
            f'{lang_badge}'
            f'<span class="org-status st-{status}">{status_label}</span>'
            f'{count}'
            "</summary>"
            f'{body}'
            "</details>"
        )

    legend = "".join(
        f'<span class="org-status st-{s}">{label}</span>'
        for s, label in _STATUS_LABELS.items()
    )
    return (
        '<div class="file-ast-section">'
        '<div class="file-ast-head">'
        '<h3>文件级 AST 详情 <span class="llm-badge">程序解析</span></h3>'
        f'<span class="org-legend-line">{legend}</span>'
        "</div>"
        '<p class="muted">点击文件名展开该文件的结构 AST 图（类 / 方法 / 函数，按新增 / 修改 / 相关 / 未改动着色）。</p>'
        f'<div class="file-ast-list">{"".join(blocks)}</div>'
        "</div>"
    )


_DOMAIN_TITLES = {
    "STATIC_DEFECT": "静态缺陷",
    "AGENT_BEHAVIOR": "行为风险",
    "VERIFICATION_GAP": "验证缺口",
}
_TRACE_SECTION = {
    "L2_EVENT": "events",
    "L2_CHANGE": "changes",
    "L2_MAPPING": "mappings",
    "L2_RISK": "risks",
    "TEST_RESULT": "events",
}


def _finding_evidence_badges(refs) -> str:
    """把 Finding 的 EvidenceRef 渲染为证据徽章（可跳转 trace.html 对应表）。"""
    out: list[str] = []
    for r in refs:
        section = _TRACE_SECTION.get(r.source_type)
        if section:
            out.append(
                f'<a class="ev-chip" href="trace.html#{section}/{_esc(r.record_id)}">'
                f'{_esc(r.record_id)}</a>'
            )
        else:
            label = r.record_id or r.file_path or "?"
            if r.file_path and r.start_line is not None:
                label = f"{r.file_path}:{r.start_line}"
            out.append(f'<span class="ev-chip loc">{_esc(label)}</span>')
    return "".join(out)


def _render_findings_table(report: ReviewReport, domain: str, empty_text: str) -> str:
    """渲染某领域（静态缺陷 / 行为风险 / 验证缺口）的 Finding 表（§8/§9/§10）。"""
    findings = [f for f in report.findings if f.domain == domain]
    if not findings:
        return f'<p class="muted">{_esc(empty_text)}</p>'
    findings = sorted(
        findings,
        key=lambda f: (-_SEVERITY_ORDER.get(f.severity, 0), f.rule_id),
    )
    rows = ""
    for f in findings:
        loc = f.file_path or f.symbol_id or f.event_id or "—"
        rows += (
            f'<tr><td><code>{_esc(f.rule_id)}</code></td>'
            f'<td><span class="sev sev-{_esc(f.severity.lower())}">{_esc(f.severity)}</span></td>'
            f'<td>{f.confidence:.0%}</td>'
            f'<td>{_esc(f.status)}</td>'
            f'<td>{_esc(loc)}</td>'
            f'<td>{_esc(f.title)}</td>'
            f'<td>{_finding_evidence_badges(f.evidence_refs)}</td></tr>'
        )
    return (
        '<table class="finding-table"><thead><tr>'
        '<th>规则</th><th>严重度</th><th>置信度</th><th>状态</th><th>位置</th><th>说明</th><th>证据</th>'
        '</tr></thead><tbody>' + rows + '</tbody></table>'
    )


def _render_findings_cards(report: ReviewReport, domain: str, empty_text: str) -> str:
    """渲染某领域 Finding 的风险审查卡片 + 严重度统计条（§25.4.4 / §25.4.5）。

    与 :func:`_render_findings_table` 数据完全一致，仅呈现形式由表格改为卡片；
    规则判定与严重度沿用 §8/§9，静态缺陷与行为风险永不合并（B2）。
    """
    findings = [f for f in report.findings if f.domain == domain]
    if not findings:
        return f'<p class="muted">{_esc(empty_text)}</p>'
    findings = sorted(findings, key=lambda f: (-_SEVERITY_ORDER.get(f.severity, 0), f.rule_id))

    counts: dict[str, int] = {}
    for f in findings:
        counts[f.severity] = counts.get(f.severity, 0) + 1
    strip = "".join(
        f'<span class="sev-count sev-{_esc(sev.lower())}">{_esc(sev)} · {counts[sev]}</span>'
        for sev in ("CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO")
        if sev in counts
    )
    cards = "".join(
        f'<div class="finding-card fcb-{_esc(f.severity.lower())}">'
        f'<div class="finding-card-head">'
        f'<code class="rule-id">{_esc(f.rule_id)}</code>'
        f'<span class="sev sev-{_esc(f.severity.lower())}">{_esc(f.severity)}</span>'
        f'<span class="fconf">{f.confidence:.0%}</span>'
        f'<span class="fstatus">{_esc(f.status)}</span>'
        f'</div>'
        f'<p class="finding-title">{_esc(f.title)}</p>'
        f'<div class="finding-meta">位置：<code>{_esc(f.file_path or f.symbol_id or f.event_id or "—")}</code></div>'
        f'<div class="finding-evi">{_finding_evidence_badges(f.evidence_refs)}</div>'
        f'</div>'
        for f in findings
    )
    return f'<div class="sev-strip">{strip}</div>{cards}'


def _render_test_results(report: ReviewReport) -> str:
    """渲染 P5 验证证据适用性结果表（§10）：outcome 与 applicability 分离。"""
    if not report.test_results:
        return '<p class="muted">无 P5 测试结果记录。</p>'
    rows = ""
    for r in report.test_results:
        cmd = r.command or "—"
        rows += (
            f'<tr><td>{_esc(r.test_id)}</td>'
            f'<td>{_esc(r.outcome)}</td>'
            f'<td><span class="appl appl-{_esc(r.applicability.lower())}">{_esc(r.applicability)}</span></td>'
            f'<td>{_esc(cmd)}</td>'
            f'<td class="muted">{_esc(r.applicability_reason)}</td></tr>'
        )
    return (
        '<table><thead><tr><th>测试</th><th>结果</th><th>适用性</th><th>命令</th><th>说明</th></tr></thead>'
        f'<tbody>{rows}</tbody></table>'
    )


def _render_finding_explanations(report: ReviewReport) -> str:
    """渲染 P7 finding 解释（LLM，非事实，证据白名单回溯）。"""
    if not report.finding_explanations:
        return '<p class="muted">无 finding 解释（LLM 未启用或无 finding）。</p>'
    blocks = ""
    for e in report.finding_explanations:
        qs = "".join(f"<li>{_esc(q)}</li>" for q in e.review_questions) or "<li>（无）</li>"
        unc = f'<p class="muted">不确定性：{_esc(e.uncertainty)}</p>' if e.uncertainty else ""
        blocks += (
            '<div class="expl-block">'
            f'<div class="expl-head"><code>{_esc(e.finding_id[:12])}…</code> {_esc(e.summary)}</div>'
            f'<p>{_esc(e.interpretation)}</p>'
            f'<div class="muted">复核问题：<ul class="expl-qs">{qs}</ul></div>'
            f'{unc}'
            f'<div>{_evidence_badges(report, e.evidence_refs)}</div>'
            '</div>'
        )
    return blocks


def _render_evidence_index(report: ReviewReport) -> str:
    """渲染 P6 证据索引（EvidenceLinker → 可跳转 EvidenceReference）。"""
    if not report.findings:
        return '<p class="muted">无 Finding，无证据索引。</p>'
    refs = EvidenceLinker.index(report.findings, report.run_id)
    rows = "".join(
        f"<tr><td>{_esc(r.source_type)}</td><td>{_esc(r.table_name)}</td>"
        f"<td>{_esc(r.record_id)}</td><td>{_esc(r.run_id)}</td></tr>"
        for r in refs
    )
    return (
        '<table><thead><tr><th>来源</th><th>表</th><th>记录</th><th>run</th></tr></thead>'
        f'<tbody>{rows}</tbody></table>'
    )


_ARCH_JS = """
(function () {
  const svg = document.querySelector('#arch-explorer svg');
  if (!svg) return;
  const NODES = Array.from(svg.querySelectorAll('g.node'));
  const nodeById = new Map(NODES.map(g => [g.dataset.id, g]));
  const children = new Map();
  const parent = new Map();
  svg.querySelectorAll('line.edge.contains').forEach(l => {
    const s = l.dataset.source, t = l.dataset.target;
    if (!children.has(s)) children.set(s, []);
    children.get(s).push(t);
    parent.set(t, s);
  });
  const allEdges = Array.from(svg.querySelectorAll('line.edge'));
  const expanded = new Set();
  // 初始展开所有根节点（module），显示到 feature，隐藏 entity。
  NODES.forEach(g => { if (!parent.has(g.dataset.id)) expanded.add(g.dataset.id); });

  function isVisible(id) {
    if (!parent.has(id)) return true;
    return expanded.has(parent.get(id)) && isVisible(parent.get(id));
  }
  function render() {
    NODES.forEach(g => {
      g.style.display = isVisible(g.dataset.id) ? '' : 'none';
      const m = g.querySelector('.exp-marker');
      if (m) m.textContent = expanded.has(g.dataset.id) ? '\\u25BE' : '\\u25B8';
    });
    allEdges.forEach(e => {
      const s = e.dataset.source, t = e.dataset.target;
      e.style.display = (isVisible(s) && isVisible(t)) ? '' : 'none';
    });
  }

  // 给有子节点的节点加展开标记，并设置指针。
  NODES.forEach(g => {
    if (g.dataset.haskids !== '1') return;
    const rect = g.querySelector('rect');
    const ns = 'http://www.w3.org/2000/svg';
    const t = document.createElementNS(ns, 'text');
    t.setAttribute('class', 'exp-marker');
    t.setAttribute('x', +rect.getAttribute('x') + +rect.getAttribute('width') - 15);
    t.setAttribute('y', +rect.getAttribute('y') + 17);
    t.setAttribute('font-size', '11');
    t.setAttribute('fill', '#A9B8D6');
    t.setAttribute('text-anchor', 'middle');
    t.textContent = '\\u25BE';
    g.appendChild(t);
    g.style.cursor = 'pointer';
  });

  // 节点详情面板。
  const detail = document.getElementById('arch-detail');
  const detailTitle = document.getElementById('arch-detail-title');
  const detailBody = document.getElementById('arch-detail-body');
  const closeBtn = document.getElementById('arch-detail-close');
  if (closeBtn) closeBtn.addEventListener('click', () => { detail.hidden = true; });
  function showDetail(g) {
    const d = g.dataset;
    detailTitle.textContent = d.label || d.id;
    const rows = [
      ['类型', d.kind], ['状态', d.status], ['模块', d.module || '—'],
      ['文件', d.file || '—'], ['行号', d.line || '—']
    ];
    let links = '';
    if (d.file && FILE_ANCHORS[d.file]) links += '<a class="ev" href="#diff-' + FILE_ANCHORS[d.file] + '">Diff 入口</a>';
    links += '<a class="ev" href="trace.html">Trace Explorer</a>';
    detailBody.innerHTML = rows.map(function (kv) { return '<dt>' + kv[0] + '</dt><dd>' + kv[1] + '</dd>'; }).join('') +
      '<div class="arch-detail-links">' + links + '</div>';
    detail.hidden = false;
  }

  // 节点点击：展开/折叠 + 显示详情。
  NODES.forEach(g => {
    g.addEventListener('click', () => {
      const id = g.dataset.id;
      if (children.has(id)) {
        if (expanded.has(id)) expanded.delete(id); else expanded.add(id);
        render();
      }
      showDetail(g);
    });
  });

  // 全部展开 / 折叠到模块。
  document.querySelectorAll('.arch-controls .view-btn[data-expand]').forEach(btn => {
    btn.addEventListener('click', () => {
      expanded.clear();
      if (btn.dataset.expand === 'all') {
        Array.from(children.keys()).forEach(k => expanded.add(k));
      }
      NODES.forEach(g => { if (g.dataset.kind === 'module') expanded.add(g.dataset.id); });
      render();
    });
  });

  // 风险联动：点击风险 chip 高亮命中节点并展开到可见。
  const RISK_NODES = __RISK_NODES__;
  const RISK_SEV = __RISK_SEV__;
  const FILE_ANCHORS = __FILE_ANCHORS__;
  const chips = document.querySelectorAll('.risk-chip');
  let activeRisk = null;
  function clearRisk() {
    NODES.forEach(g => g.classList.remove('risk-hit', 'risk-hit-high'));
    chips.forEach(c => c.classList.remove('active'));
  }
  chips.forEach(c => {
    c.addEventListener('click', () => {
      if (activeRisk === c.dataset.risk) { activeRisk = null; clearRisk(); render(); return; }
      activeRisk = c.dataset.risk;
      clearRisk();
      c.classList.add('active');
      const sev = RISK_SEV[c.dataset.risk] || '';
      const hit = sev === 'R4' ? 'risk-hit-high' : 'risk-hit';
      const ids = RISK_NODES[c.dataset.risk] || [];
      ids.forEach(id => {
        const g = nodeById.get(id);
        if (g) g.classList.add(hit);
        let p = parent.get(id);
        while (p) { expanded.add(p); p = parent.get(p); }
      });
      render();
    });
  });

  // 缩放：放大 / 缩小 / 适应窗口 + Ctrl 滚轮缩放（结构图无论收缩到何种程度都可看清）。
  const viewport = document.getElementById('arch-explorer');
  const baseW = +(svg.getAttribute('width') || 0) || (svg.viewBox && svg.viewBox.baseVal.width) || 0;
  const baseH = +(svg.getAttribute('height') || 0) || (svg.viewBox && svg.viewBox.baseVal.height) || 0;
  let zoom = 1;
  const zoomLabel = document.getElementById('zoom-label');
  function applyZoom() {
    if (baseW && baseH) {
      svg.style.width = (baseW * zoom) + 'px';
      svg.style.height = (baseH * zoom) + 'px';
    }
    if (zoomLabel) zoomLabel.textContent = Math.round(zoom * 100) + '%';
  }
  function fitZoom() {
    const avail = (viewport ? viewport.clientWidth : 0) - 24;
    zoom = (baseW && avail > 0) ? Math.min(1, avail / baseW) : 1;
    zoom = Math.max(0.2, zoom);
    applyZoom();
  }
  document.querySelectorAll('.arch-controls .view-btn[data-zoom]').forEach(btn => {
    btn.addEventListener('click', () => {
      if (btn.dataset.zoom === 'in') zoom = Math.min(4, zoom * 1.25);
      else if (btn.dataset.zoom === 'out') zoom = Math.max(0.2, zoom / 1.25);
      else if (btn.dataset.zoom === 'fit') { fitZoom(); return; }
      applyZoom();
    });
  });
  if (viewport) {
    viewport.addEventListener('wheel', (e) => {
      if (!e.ctrlKey && !e.metaKey) return;
      e.preventDefault();
      zoom = e.deltaY < 0 ? Math.min(4, zoom * 1.1) : Math.max(0.2, zoom / 1.1);
      applyZoom();
    }, { passive: false });
  }

  // 「仅显示修改」过滤器（§25.5.D）：淡化非 modified 节点（纯展示层）。
  const filterBtn = document.querySelector('.arch-controls .view-btn[data-filter]');
  let filterModified = false;
  if (filterBtn) {
    filterBtn.addEventListener('click', () => {
      filterModified = !filterModified;
      filterBtn.classList.toggle('active', filterModified);
      NODES.forEach(g => {
        g.style.opacity = (filterModified && g.dataset.status !== 'modified') ? '0.18' : '';
      });
    });
  }

  render();
  fitZoom();
})();
"""


_ORG_TOGGLE_JS = """
(function () {
  const t = document.getElementById('org-raw-toggle');
  const ex = document.getElementById('arch-explorer');
  if (!t || !ex) return;
  t.addEventListener('click', () => {
    const hidden = ex.hidden;
    ex.hidden = !hidden;
    t.textContent = hidden ? '隐藏完整结构图' : '查看完整结构图';
  });
})();
"""


def render(report: ReviewReport) -> str:
    o = report.overview
    t = report.tests
    total_files = o.added_files + o.modified_files + o.deleted_files
    pass_pct = round(t.passed / t.total * 100) if t.total else 0

    # --- 02 Architecture Explorer（P9）：完整结构图 + 局部展开 + 风险联动 ---
    graph = report.project_graph
    arch_svg = render_interactive_svg(graph)
    risk_node_map = _risk_node_map(report)
    linked_risks = [r for r in report.risks if r.risk_id in risk_node_map]
    if linked_risks:
        risk_chips = (
            '<div class="risk-chips" id="risk-chips">'
            + "".join(
                f'<button class="risk-chip" data-risk="{_esc(r.risk_id)}" data-sev="{_esc(r.severity)}">'
                f'{_esc(r.severity)} · {_esc(r.summary)}</button>'
                for r in linked_risks
            )
            + "</div>"
        )
    else:
        risk_chips = '<p class="muted">（无风险联动）</p>'
    risk_sev_map = {r.risk_id: r.severity for r in report.risks if r.risk_id in risk_node_map}
    file_anchor_map = {fc.file: _anchor(fc.file) for fc in report.changes.by_file}
    arch_js = (
        _ARCH_JS.replace("__RISK_NODES__", json.dumps(risk_node_map, ensure_ascii=False))
        .replace("__RISK_SEV__", json.dumps(risk_sev_map, ensure_ascii=False))
        .replace("__FILE_ANCHORS__", json.dumps(file_anchor_map, ensure_ascii=False))
    )

    # --- Overview 摘要 ---
    if t.total:
        summary = (
            f"本次 Agent 工作新增 {o.added_files} 个文件、修改 {o.modified_files}、"
            f"删除 {o.deleted_files}，涉及 {o.modified_entities} 个代码实体；"
            f"测试 {t.passed}/{t.total} 通过；风险记录 {o.risk_count} 条。"
        )
    else:
        summary = (
            f"本次 Agent 工作新增 {o.added_files} 个文件、修改 {o.modified_files}、"
            f"删除 {o.deleted_files}，涉及 {o.modified_entities} 个代码实体；"
            f"未采集到测试事件；风险记录 {o.risk_count} 条。"
        )

    stat_cards = [
        ("stat-blue", "修改文件", str(total_files), None),
        ("stat-cyan", "修改实体", str(o.modified_entities), None),
        ("stat-green", "测试通过率", f"{pass_pct}%" if t.total else "未采集",
         _ring_chart(pass_pct) if t.total else None),
        ("stat-warn", "风险发现", str(o.risk_count), None),
        ("stat-dark", "检测发现", str(len(report.findings)), None),
    ]
    cards_html = "".join(
        _stat_card(cls, label, value, svg) for cls, label, value, svg in stat_cards
    )
    hero_ai = (
        '<p class="hero-ai">' + _esc(report.llm_report.executive_summary) + "</p>"
        if report.llm_report and report.llm_report.executive_summary
        else ""
    )
    focus_items = _focus_items(report)

    # --- 03 Changes：操作分布柱状图 ---
    ops = report.changes.by_operation
    max_op = max(ops.values()) if ops else 1
    bars = "".join(
        f'<div class="bar-row"><span class="bar-label">{op}</span>'
        f'<div class="bar-track"><div class="bar-fill" style="width:{v / max_op * 100:.0f}%;'
        f'background:{_OP_COLORS.get(op, "#9ca3af")}"></div></div>'
        f'<span class="bar-val">{v}</span></div>'
        for op, v in ops.items()
    )

    # --- 03 Changes：实体明细表（可排序）---
    change_rows = ""
    for ec in report.changes.entity_changes:
        entity = ec.entity or "（文件级）"
        anchor = _anchor(ec.file)
        op_badge = f'<span class="op op-{_esc(ec.operation.lower())}">{_esc(ec.operation)}</span>'
        change_rows += (
            f'<tr><td><a class="filepath" href="#diff-{anchor}">{_esc(ec.file)}</a></td>'
            f"<td>{_esc(entity)}</td><td>{op_badge}</td>"
            f'<td class="add">+{ec.lines_added}</td><td class="del">-{ec.lines_deleted}</td>'
            f'<td><a class="ev" href="trace.html#changes/{_esc(ec.change_id)}">原始</a></td></tr>'
        )

    # --- 03 Changes：Diff 详情 ---
    diff_blocks = ""
    for fc in report.changes.by_file:
        if not fc.diff:
            continue
        anchor = _anchor(fc.file)
        diff_blocks += (
            f'<details id="diff-{anchor}" class="diff-block">'
            f'<summary>{_esc(fc.file)} · +{fc.lines_added}/-{fc.lines_deleted}</summary>'
            f'<pre class="diff">{_colorize_diff(fc.diff)}</pre></details>'
        )
    if not diff_blocks:
        diff_blocks = '<p class="muted">无可用 Diff。</p>'

    # --- 05 Risks ---
    risk_rows = "".join(
        f"<tr><td>{_esc(r.severity)}</td><td>{_esc(r.category)}</td>"
        f"<td>{_esc(r.status)}</td><td>{_esc(r.summary)}</td>"
        f'<td><a class="ev" href="trace.html#risks/{_esc(r.risk_id)}">原始</a></td></tr>'
        for r in report.risks
    ) or '<tr><td colspan="5">无风险记录</td></tr>'

    # --- 06 Evidence ---
    status_rows = "".join(
        f"<tr><td>{_esc(k)}</td><td>{_esc(v)}</td></tr>"
        for k, v in report.data_status.items()
    )
    errors_html = (
        "<ul>" + "".join(f"<li>{_esc(e)}</li>" for e in report.analysis_errors) + "</ul>"
        if report.analysis_errors
        else '<p class="muted">无分析错误。</p>'
    )

    # --- 07 AI 解读（LLM 解释）与 02 节点注释面板 ---
    llm_section = _render_llm_section(report)
    annotations_html = _render_annotations(report)
    org_overview = _render_architecture_overview(report)
    file_ast_section = _render_file_ast(report)
    arch_hidden = " hidden" if org_overview else ""
    org_toggle_js = _ORG_TOGGLE_JS if org_overview else ""

    # --- v3 检测结果（§8/§9/§10 + P6 聚合 + P7 解释） ---
    static_count = sum(1 for f in report.findings if f.domain == "STATIC_DEFECT")
    behavior_count = sum(1 for f in report.findings if f.domain == "AGENT_BEHAVIOR")
    verification_count = sum(1 for f in report.findings if f.domain == "VERIFICATION_GAP")
    static_table = _render_findings_cards(report, "STATIC_DEFECT", "无静态缺陷 Finding。")
    behavior_table = _render_findings_cards(report, "AGENT_BEHAVIOR", "无 Agent 行为风险 Finding。")
    verification_table = _render_findings_cards(report, "VERIFICATION_GAP", "无验证缺口 Finding。")
    test_results_table = _render_test_results(report)
    if t.total:
        verify_panel = (
            '<div class="verify-panel">'
            f'<div class="verify-ring">{_ring_chart(pass_pct, size=120, center=f"{pass_pct}%")}</div>'
            '<div class="verify-counts">'
            f'<div class="vcount vc-pass"><span class="vcount-num">{t.passed}</span><span class="vcount-lbl">通过</span></div>'
            f'<div class="vcount vc-fail"><span class="vcount-num">{t.failed}</span><span class="vcount-lbl">失败</span></div>'
            f'<div class="vcount vc-skip"><span class="vcount-num">{t.skipped}</span><span class="vcount-lbl">跳过</span></div>'
            f'<div class="vcount vc-unk"><span class="vcount-num">{t.unknown}</span><span class="vcount-lbl">未知</span></div>'
            '</div></div>'
        )
    else:
        status = t.data_status
        if status == "UNAVAILABLE":
            title, hint = "测试数据未采集（UNAVAILABLE）", "空列表 ≠ 0：未采集到测试执行事件，不展示「测试通过 0 项」这类误导性统计。"
        elif status == "PARTIAL":
            title, hint = "测试数据部分采集（PARTIAL）", "存在测试相关事件，但未形成可汇总的通过/失败结果，不展示误导性的 0 项统计。"
        elif status == "FAILED":
            title, hint = "测试数据采集失败（FAILED）", "测试执行事件解析失败，不展示测试通过率。"
        else:
            title, hint = "无测试结果", "未汇总到测试执行结果。"
        verify_panel = (
            '<div class="empty-state">'
            '<svg class="empty-icon" viewBox="0 0 24 24" width="28" height="28" aria-hidden="true">'
            '<path d="M4 12h16M4 12l4-4m-4 4 4 4" stroke="#94A3B8" stroke-width="1.6" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
            '</svg>'
            f'<p class="empty-title">{_esc(title)}</p>'
            f'<p class="muted">{_esc(hint)}</p>'
            '</div>'
        )
    explanations_html = _render_finding_explanations(report)
    evidence_index = _render_evidence_index(report)

    # --- 左侧目录（§25.2）：编号 + 标题 + 数据状态徽标 ---
    ai_enabled = report.llm_report is not None
    _toc_items = [
        ("01", "Overview", None),
        ("02", "Architecture", None),
        ("03", "Changes", None),
        ("04", "Static Analysis", str(static_count) if static_count else None),
        ("05", "Agent Behavior", str(behavior_count) if behavior_count else None),
        ("06", "Verification", f"{t.passed}/{t.total}" if t.total else "—"),
        ("07", "Evidence & AI", "AI" if ai_enabled else None),
    ]
    toc_html = "".join(
        f'<a class="toc-item" href="#sec-{num}">'
        f'<span class="toc-num">{num}</span>'
        f'<span class="toc-label">{_esc(label)}</span>'
        + (f'<span class="toc-badge{" ai" if badge == "AI" else ""}">{_esc(badge)}</span>' if badge else "")
        + "</a>"
        for num, label, badge in _toc_items
    )

    return f"""<!DOCTYPE html>
<html lang="zh">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Engineering Review · {_esc(report.run_id)}</title>
<style>
  :root {{
    --bg-page: #F5F7FB; --bg-panel: #FFFFFF; --bg-sidebar: #F0F3F8;
    --bg-dark: #17243B; --bg-canvas: #101B2D;
    --primary: #386CF6; --cyan: #13A8B8; --success: #169B72;
    --warning: #E9A23B; --danger: #E05252; --ai: #9065D8;
    --border: #E4E9F1; --muted: #64748b;
    --radius-sm: 6px; --radius-md: 10px; --radius-lg: 14px;
    --shadow-card: 0 2px 10px rgba(30, 50, 80, 0.045);
  }}
  * {{ box-sizing: border-box; }}
  html {{ scroll-behavior: smooth; }}
  body {{ font-family: Inter, "Segoe UI", "Microsoft YaHei", sans-serif; margin: 0; background: var(--bg-page); color: #111827; }}
  .topbar {{ position: sticky; top: 0; z-index: 50; display: flex; align-items: center; gap: 20px; height: 62px; padding: 0 24px; background: var(--bg-dark); color: #E6ECF7; box-shadow: 0 2px 12px rgba(16, 27, 45, 0.18); }}
  .topbar-left {{ display: flex; align-items: center; gap: 10px; flex: none; }}
  .logo {{ flex: none; display: block; }}
  .product {{ font-size: 15px; font-weight: 700; letter-spacing: .01em; }}
  .product-sub {{ margin-left: 7px; font-size: 12px; font-weight: 500; color: #8EA2C8; }}
  .topbar-mid {{ flex: 1; display: flex; align-items: center; gap: 8px; font-size: 13px; color: #A9B8D6; min-width: 0; }}
  .crumb {{ white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
  .crumb-sep {{ color: #4A5B7C; flex: none; }}
  .topbar-right {{ display: flex; align-items: center; gap: 12px; flex: none; }}
  .status-badge {{ font-size: 12px; padding: 4px 10px; border-radius: 999px; background: rgba(22, 155, 114, 0.15); color: #4ADE9C; border: 1px solid rgba(22, 155, 114, 0.4); }}
  .topbar-btn {{ font-size: 12px; color: #D6E0F2; text-decoration: none; border: 1px solid #33445F; border-radius: var(--radius-sm); padding: 6px 12px; }}
  .topbar-btn:hover {{ background: #22314E; border-color: #4A5B7C; }}
  .layout {{ display: flex; min-height: calc(100vh - 62px); }}
  .toc {{ position: sticky; top: 62px; align-self: flex-start; flex: none; width: 240px; height: calc(100vh - 62px); padding: 20px 12px; background: var(--bg-sidebar); border-right: 1px solid var(--border); overflow-y: auto; }}
  .toc-head {{ font-size: 11px; text-transform: uppercase; letter-spacing: .08em; color: #8A97AC; font-weight: 600; margin: 0 10px 14px; }}
  .toc-item {{ position: relative; display: flex; align-items: center; gap: 10px; color: #334155; text-decoration: none; font-size: 13px; padding: 8px 10px; border-radius: var(--radius-sm); margin-bottom: 2px; }}
  .toc-item:hover {{ background: #E7ECF4; }}
  .toc-item.active {{ background: #E4EBFB; color: var(--primary); font-weight: 600; }}
  .toc-item.active::before {{ content: ''; position: absolute; left: -12px; top: 6px; bottom: 6px; width: 3px; border-radius: 2px; background: var(--primary); }}
  .toc-num {{ font-size: 11px; font-weight: 700; color: #9AA7BD; width: 18px; text-align: right; flex: none; font-family: "JetBrains Mono", Consolas, monospace; }}
  .toc-item.active .toc-num {{ color: var(--primary); }}
  .toc-label {{ flex: 1; }}
  .toc-badge {{ font-size: 10px; font-weight: 600; padding: 1px 7px; border-radius: 999px; background: #E2E8F2; color: #5B6B84; flex: none; }}
  .toc-badge.ai {{ background: #F0EAFB; color: var(--ai); }}
  .main {{ flex: 1; max-width: 1120px; padding: 32px 32px 96px; }}
  h1 {{ font-size: 28px; margin: 0 0 4px; }}
  .meta {{ color: var(--muted); font-size: 13px; margin-bottom: 8px; }}
  section {{ scroll-margin-top: 78px; }}
  h2 {{ font-size: 22px; border-bottom: 1px solid var(--border); padding-bottom: 8px; margin-top: 44px; }}
  .summary {{ background: var(--bg-panel); border: 1px solid var(--border); border-radius: var(--radius-md); padding: 14px 16px; color: #334155; font-size: 14px; }}
  .cards {{ display: flex; gap: 16px; flex-wrap: wrap; margin: 16px 0; }}
  .card {{ background: var(--bg-panel); border: 1px solid var(--border); border-radius: var(--radius-md); padding: 16px 20px; min-width: 120px; flex: 1; box-shadow: var(--shadow-card); }}
  .num {{ font-size: 26px; font-weight: 600; }}
  .lbl {{ font-size: 12px; color: var(--muted); }}
  .graph-toolbar {{ display: flex; gap: 6px; flex-wrap: wrap; margin: 12px 0; }}
  .view-btn {{ border: 1px solid var(--border); background: var(--bg-panel); border-radius: 999px; padding: 5px 12px; font-size: 12px; cursor: pointer; color: #334155; }}
  .view-btn:hover {{ background: #f1f5f9; }}
  .view-btn.active {{ background: var(--primary); color: #fff; border-color: var(--primary); }}
  .graph {{ background: var(--bg-panel); border: 1px solid var(--border); border-radius: var(--radius-md); padding: 8px; overflow-x: auto; }}
  .arch-controls {{ display: flex; gap: 6px; flex-wrap: wrap; align-items: center; margin: 12px 0; }}
  .arch-spacer {{ flex: 1; }}
  .zoom-label {{ font-size: 12px; color: var(--muted); min-width: 44px; text-align: center; }}
  .arch-explorer {{ overflow: auto; max-height: 74vh; padding: 12px; }}
  .arch-explorer svg {{ display: block; }}
  .node {{ cursor: pointer; }}
  .node:hover .node-rect {{ stroke-width: 2.5px; }}
  .node.risk-hit .node-rect {{ stroke: var(--warning); stroke-width: 3px; }}
  .node.risk-hit-high .node-rect {{ stroke: var(--danger); stroke-width: 3px; }}
  .risk-chips {{ margin: 8px 0; display: flex; flex-wrap: wrap; gap: 6px; }}
  .risk-chip {{ border: 1px solid var(--border); background: var(--bg-panel); border-radius: 999px; padding: 4px 12px; font-size: 12px; cursor: pointer; color: #334155; }}
  .risk-chip:hover {{ background: #fef2f2; border-color: #fca5a5; }}
  .risk-chip.active {{ background: var(--danger); color: #fff; border-color: var(--danger); }}
  .arch-detail {{ margin-top: 12px; background: var(--bg-panel); border: 1px solid var(--border); border-radius: var(--radius-sm); padding: 12px 14px; }}
  .arch-detail-head {{ display: flex; justify-content: space-between; align-items: center; }}
  .arch-detail-head strong {{ font-size: 13px; word-break: break-all; }}
  .arch-detail dl {{ display: grid; grid-template-columns: 90px 1fr; gap: 4px 12px; margin: 8px 0 0; font-size: 13px; }}
  .arch-detail dt {{ color: var(--muted); }}
  .arch-detail dd {{ margin: 0; color: #334155; }}
  .bar-row {{ display: flex; align-items: center; gap: 10px; margin: 6px 0; }}
  .bar-label {{ width: 80px; font-size: 12px; color: #475569; text-align: right; }}
  .bar-track {{ flex: 1; height: 14px; background: #f1f5f9; border-radius: 7px; overflow: hidden; }}
  .bar-fill {{ height: 100%; border-radius: 7px; }}
  .bar-val {{ width: 32px; font-size: 12px; color: #334155; }}
  table {{ width: 100%; border-collapse: collapse; background: var(--bg-panel); border: 1px solid var(--border); font-size: 13px; margin: 12px 0; }}
  th, td {{ text-align: left; padding: 8px 10px; border-bottom: 1px solid #eef2f7; }}
  th {{ background: #f1f5f9; font-weight: 600; cursor: pointer; user-select: none; }}
  th:hover {{ background: #e2e8f0; }}
  td.add {{ color: #16a34a; }}
  td.del {{ color: #dc2626; }}
  .progress {{ height: 18px; background: #f1f5f9; border-radius: 9px; overflow: hidden; margin: 10px 0; }}
  .progress-fill {{ height: 100%; background: linear-gradient(90deg,#16a34a,#22c55e); }}
  .diff-block {{ background: var(--bg-panel); border: 1px solid var(--border); border-radius: var(--radius-md); margin: 8px 0; }}
  .diff-block summary {{ cursor: pointer; padding: 10px 14px; font-size: 13px; font-weight: 600; }}
  pre.diff {{ margin: 0; padding: 12px 14px; background: #0f172a; color: #e2e8f0; font: 12px/1.5 ui-monospace, SFMono-Regular, Consolas, monospace; overflow-x: auto; border-radius: 0 0 var(--radius-md) var(--radius-md); }}
  pre.diff .add {{ color: #4ade80; }}
  pre.diff .del {{ color: #f87171; }}
  pre.diff .hunk {{ color: #60a5fa; }}
  pre.diff .ctx {{ color: #94a3b8; }}
  .muted {{ color: var(--muted); font-size: 13px; }}
  .ev {{ color: var(--primary); text-decoration: none; font-size: 12px; }}
  .ev:hover {{ text-decoration: underline; }}
  .note {{ color: var(--muted); font-size: 12px; margin-top: 40px; border-top: 1px solid var(--border); padding-top: 12px; }}
  .llm-badge {{ font-size: 11px; background: #F0EAFB; color: #6D4BB8; border: 1px solid #C4B0EE; border-radius: 999px; padding: 1px 8px; vertical-align: middle; }}
  .llm-status {{ font-size: 12px; color: var(--muted); margin-bottom: 10px; }}
  .llm-block {{ background: #FAF7FF; border: 1px solid #E5DCF8; border-left: 4px solid var(--ai); border-radius: 8px; padding: 12px 14px; margin: 10px 0; }}
  .llm-block h3 {{ font-size: 13px; margin: 0 0 8px; color: #6D4BB8; }}
  .llm-block p, .llm-block li {{ font-size: 13px; color: #4C4A57; }}
  .llm-block ul {{ margin: 0; padding-left: 18px; }}
  .ai-chip {{ font-size: 10px; font-weight: 600; letter-spacing: .02em; text-transform: uppercase; color: #6D4BB8; background: #EDE6FA; border: 1px solid #D8CCF3; border-radius: 999px; padding: 1px 7px; margin-left: 8px; vertical-align: middle; }}
  .ev-chip {{ display: inline-block; font-size: 11px; color: var(--primary); background: #eff6ff; border: 1px solid #bfdbfe; border-radius: 4px; padding: 1px 6px; margin: 0 2px 2px 0; text-decoration: none; }}
  .ev-chip:hover {{ background: #dbeafe; }}
  .badge {{ font-size: 11px; background: #f1f5f9; color: #475569; border-radius: 4px; padding: 1px 6px; }}
  .sev {{ font-size: 11px; font-weight: 600; border-radius: 4px; padding: 1px 7px; }}
  .sev-critical {{ background: #7f1d1d; color: #fff; }}
  .sev-high {{ background: #dc2626; color: #fff; }}
  .sev-medium {{ background: #f59e0b; color: #78350f; }}
  .sev-low {{ background: #fde68a; color: #78350f; }}
  .sev-info {{ background: #e2e8f0; color: #334155; }}
  .appl {{ font-size: 11px; font-weight: 600; border-radius: 4px; padding: 1px 7px; }}
  .appl-valid {{ background: #dcfce7; color: #166534; }}
  .appl-stale {{ background: #fef3c7; color: #92400e; }}
  .appl-uncertain {{ background: #fde68a; color: #78350f; }}
  .appl-unavailable {{ background: #e2e8f0; color: #475569; }}
  .ev-chip.loc {{ color: #64748b; background: #f1f5f9; border-color: #e2e8f0; }}
  .finding-table td {{ vertical-align: top; }}
  .expl-block {{ background: var(--bg-panel); border: 1px solid var(--border); border-left: 4px solid var(--primary); border-radius: 8px; padding: 12px 14px; margin: 10px 0; }}
  .expl-head {{ font-size: 13px; font-weight: 600; margin-bottom: 6px; }}
  .expl-block p {{ font-size: 13px; color: #334155; margin: 4px 0; }}
  .expl-qs {{ margin: 4px 0; padding-left: 18px; }}
  .expl-qs li {{ font-size: 12px; color: #475569; }}
  .architecture-canvas {{ background: var(--bg-canvas); border: 1px solid #263750; border-radius: var(--radius-lg); min-height: 400px; }}
  .arch-explorer .node:hover .node-rect {{ filter: brightness(1.25); }}
  .arch-toolbar-group {{ display: flex; gap: 6px; align-items: center; flex-wrap: wrap; }}
  .arch-divider {{ width: 1px; height: 18px; background: var(--border); margin: 0 4px; }}
  .arch-detail-links {{ margin-top: 8px; display: flex; gap: 12px; }}
  .org-overview {{ margin: 14px 0; }}
  .org-overview-head {{ display: flex; align-items: center; gap: 10px; margin-bottom: 10px; }}
  .org-overview-text {{ color: #334155; font-size: 14px; margin: 0 0 12px; }}
  .org-grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 12px; }}
  .org-module {{ background: var(--bg-panel); border: 1px solid var(--border); border-radius: var(--radius-md); padding: 10px 14px; box-shadow: var(--shadow-card); }}
  .org-module summary {{ cursor: pointer; list-style: none; display: flex; flex-direction: column; gap: 4px; }}
  .org-module summary::-webkit-details-marker {{ display: none; }}
  .org-summary {{ display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }}
  .org-name {{ font-size: 14px; font-weight: 700; color: #1F2937; }}
  .org-imp {{ font-size: 10px; font-weight: 700; text-transform: uppercase; letter-spacing: .03em; color: var(--primary); background: #eff6ff; border: 1px solid #bfdbfe; border-radius: 999px; padding: 1px 7px; }}
  .org-status {{ font-size: 10px; font-weight: 600; border-radius: 4px; padding: 1px 7px; }}
  .org-status.st-added {{ background: #dcfce7; color: #166534; }}
  .org-status.st-modified {{ background: #dbeafe; color: #1e40af; }}
  .org-status.st-deleted {{ background: #fee2e2; color: #b91c1c; }}
  .org-status.st-related {{ background: #CFFAFE; color: #0e7490; }}
  .org-status.st-unchanged {{ background: #e2e8f0; color: #475569; }}
  .org-legend-line {{ display: inline-flex; gap: 6px; align-items: center; flex-wrap: wrap; }}
  .org-module.st-added {{ border-left: 4px solid #16a34a; }}
  .org-module.st-modified {{ border-left: 4px solid var(--primary); }}
  .org-module.st-deleted {{ border-left: 4px solid #dc2626; }}
  .org-module.st-related {{ border-left: 4px solid var(--cyan); }}
  .org-module.st-unchanged {{ border-left: 4px solid #9ca3af; }}
  .org-count {{ font-size: 11px; color: var(--muted); margin-left: auto; }}
  .org-desc {{ font-size: 12px; color: #475569; margin: 2px 0 0; }}
  .org-members {{ margin: 8px 0 0; padding-left: 0; list-style: none; font-size: 12px; }}
  .org-members li {{ display: flex; justify-content: space-between; gap: 8px; padding: 3px 0; border-bottom: 1px solid #eef2f7; color: #334155; }}
  .org-members li:last-child {{ border-bottom: none; }}
  .org-file {{ color: var(--muted); font-family: "JetBrains Mono", Consolas, monospace; font-size: 11px; }}
  .org-rels {{ margin-top: 6px; }}
  .org-rel {{ font-size: 12px; color: #475569; padding: 2px 0; }}
  .org-rel-target {{ color: var(--primary); font-weight: 600; }}
  .org-rel-reason {{ color: var(--muted); margin-left: 6px; }}
  .file-ast-section {{ margin: 14px 0 22px; }}
  .file-ast-head {{ display: flex; align-items: center; gap: 12px; margin: 0 0 6px; }}
  .file-ast-head h3 {{ font-size: 14px; margin: 0; }}
  .file-ast-list {{ display: flex; flex-direction: column; gap: 8px; }}
  .file-ast {{ background: var(--bg-panel); border: 1px solid var(--border); border-radius: var(--radius-md); padding: 8px 12px; box-shadow: var(--shadow-card); }}
  .file-ast summary {{ cursor: pointer; list-style: none; display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }}
  .file-ast summary::-webkit-details-marker {{ display: none; }}
  .file-ast.st-added {{ border-left: 4px solid #16a34a; }}
  .file-ast.st-modified {{ border-left: 4px solid var(--primary); }}
  .file-ast.st-deleted {{ border-left: 4px solid #dc2626; }}
  .file-ast.st-related {{ border-left: 4px solid var(--cyan); }}
  .file-ast.st-unchanged {{ border-left: 4px solid #9ca3af; }}
  .file-ast.st-source_unavailable {{ border-left: 4px solid #9ca3af; opacity: .72; }}
  .ast-file {{ font-family: "JetBrains Mono", Consolas, monospace; font-size: 13px; font-weight: 600; color: #1F2937; }}
  .ast-lang {{ font-size: 10px; font-weight: 600; color: #6b7280; background: #f3f4f6; border: 1px solid #e5e7eb; border-radius: 999px; padding: 1px 7px; }}
  .ast-count {{ font-size: 11px; color: var(--muted); margin-left: auto; }}
  .ast-error {{ margin: 6px 0 2px; }}
  .ast-graph-wrap {{ overflow: auto; max-height: 70vh; padding: 8px 0; }}
  .ast-graph-wrap .ast-svg {{ display: block; max-width: 100%; height: auto; }}
  .risk-chip[data-sev="R4"] {{ border-color: #fca5a5; color: #b91c1c; }}
  .risk-chip[data-sev="R3"] {{ border-color: #fcd34d; color: #92400e; }}
  .stat-card {{ position: relative; overflow: hidden; }}
  .stat-card .num {{ font-size: 30px; font-weight: 700; }}
  .stat-main {{ display: flex; align-items: center; gap: 12px; }}
  .stat-blue {{ --dot: var(--primary); }} .stat-blue .num {{ color: var(--primary); }}
  .stat-cyan {{ --dot: var(--cyan); }} .stat-cyan .num {{ color: var(--cyan); }}
  .stat-green {{ --dot: var(--success); }} .stat-green .num {{ color: var(--success); }}
  .stat-warn {{ --dot: var(--warning); }} .stat-warn .num {{ color: var(--warning); }}
  .stat-dark {{ --dot: #33445F; }} .stat-dark .num {{ color: #1F2937; }}
  .stat-card .lbl {{ display: flex; align-items: center; margin-top: 4px; }}
  .stat-card .lbl::before {{ content: ''; width: 8px; height: 8px; border-radius: 50%; background: var(--dot, var(--primary)); display: inline-block; margin-right: 6px; }}
  .ring {{ flex: none; }}
  .hero-ai {{ background: var(--bg-panel); border: 1px solid var(--border); border-left: 4px solid var(--ai); border-radius: var(--radius-md); padding: 12px 16px; color: #334155; font-size: 14px; margin: 12px 0; }}
  .dual-col {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-top: 16px; }}
  .dual-col .col {{ background: var(--bg-panel); border: 1px solid var(--border); border-radius: var(--radius-md); padding: 16px; box-shadow: var(--shadow-card); }}
  .col-title {{ font-size: 13px; font-weight: 600; margin: 0 0 8px; color: #334155; }}
  .focus-list {{ margin: 0; padding-left: 0; list-style: none; }}
  .focus-list li {{ font-size: 13px; padding: 6px 0; border-bottom: 1px solid #eef2f7; }}
  .focus-list li:last-child {{ border-bottom: none; }}
  .rsev {{ font-size: 11px; font-weight: 700; border-radius: 4px; padding: 1px 7px; }}
  .rsev-r4 {{ background: var(--danger); color: #fff; }}
  .rsev-r3 {{ background: var(--warning); color: #78350f; }}
  .rsev-r2 {{ background: var(--primary); color: #fff; }}
  .rsev-r1 {{ background: #e2e8f0; color: #334155; }}
  .change-summary {{ display: flex; gap: 20px; flex-wrap: wrap; margin: 12px 0; }}
  .cs-item {{ display: flex; align-items: baseline; gap: 6px; }}
  .cs-num {{ font-size: 22px; font-weight: 700; }}
  .cs-add .cs-num {{ color: #16a34a; }}
  .cs-mod .cs-num {{ color: var(--primary); }}
  .cs-del .cs-num {{ color: var(--danger); }}
  .cs-lbl {{ font-size: 12px; color: var(--muted); }}
  a.filepath {{ font-family: "JetBrains Mono", Consolas, monospace; font-size: 12px; color: #1F2937; text-decoration: none; }}
  a.filepath:hover {{ color: var(--primary); text-decoration: underline; }}
  .op {{ font-size: 11px; font-weight: 600; border-radius: 4px; padding: 1px 7px; }}
  .op-create {{ background: #dcfce7; color: #166534; }}
  .op-modify {{ background: #dbeafe; color: #1e40af; }}
  .op-delete {{ background: #fee2e2; color: #b91c1c; }}
  .op-unknown {{ background: #e2e8f0; color: #475569; }}
  tbody tr:hover {{ background: #F5F8FE; }}
  .sev-strip {{ display: flex; gap: 8px; flex-wrap: wrap; margin: 12px 0 4px; }}
  .sev-count {{ font-size: 12px; font-weight: 600; border-radius: 4px; padding: 2px 10px; }}
  .finding-card {{ background: var(--bg-panel); border: 1px solid var(--border); border-left: 4px solid var(--border); border-radius: var(--radius-md); padding: 12px 14px; margin: 10px 0; box-shadow: var(--shadow-card); }}
  .fcb-critical {{ border-left-color: #7f1d1d; }}
  .fcb-high {{ border-left-color: var(--danger); }}
  .fcb-medium {{ border-left-color: var(--warning); }}
  .fcb-low {{ border-left-color: #fde68a; }}
  .fcb-info {{ border-left-color: #e2e8f0; }}
  .finding-card-head {{ display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }}
  .rule-id {{ font-family: "JetBrains Mono", Consolas, monospace; font-size: 12px; font-weight: 700; color: #1F2937; }}
  .fconf {{ font-size: 12px; color: var(--muted); }}
  .fstatus {{ font-size: 12px; color: var(--muted); }}
  .finding-title {{ margin: 6px 0 4px; font-size: 14px; color: #111827; }}
  .finding-meta {{ font-size: 12px; color: var(--muted); }}
  .finding-meta code {{ font-family: "JetBrains Mono", Consolas, monospace; font-size: 12px; }}
  .finding-evi {{ margin-top: 6px; }}
  .verify-panel {{ display: flex; align-items: center; gap: 28px; background: var(--bg-panel); border: 1px solid var(--border); border-radius: var(--radius-md); padding: 20px; margin: 12px 0; box-shadow: var(--shadow-card); }}
  .verify-ring {{ flex: none; }}
  .verify-counts {{ display: grid; grid-template-columns: repeat(4, auto); gap: 12px 24px; }}
  .vcount {{ text-align: center; }}
  .vcount-num {{ display: block; font-size: 26px; font-weight: 700; }}
  .vcount-lbl {{ font-size: 12px; color: var(--muted); }}
  .vc-pass .vcount-num {{ color: var(--success); }}
  .vc-fail .vcount-num {{ color: var(--danger); }}
  .vc-skip .vcount-num {{ color: #94a3b8; }}
  .vc-unk .vcount-num {{ color: var(--warning); }}
  .empty-state {{ background: var(--bg-panel); border: 1px dashed var(--border); border-radius: var(--radius-md); padding: 28px 20px; text-align: center; margin: 12px 0; }}
  .empty-icon {{ margin-bottom: 8px; }}
  .empty-title {{ font-size: 14px; font-weight: 600; color: #334155; margin: 4px 0; }}
  .toc-item, .view-btn, .risk-chip, .topbar-btn, .ev-chip, .ev, .filepath, button {{ transition: background-color .15s ease, border-color .15s ease, color .15s ease, box-shadow .15s ease; }}
  .stat-card, .card, .finding-card, .llm-block, .expl-block, .diff-block, .arch-detail {{ transition: box-shadow .18s ease, transform .18s ease, border-color .18s ease; }}
  .stat-card:hover, .card:hover, .finding-card:hover, .llm-block:hover, .expl-block:hover {{ box-shadow: 0 4px 16px rgba(30, 50, 80, 0.09); transform: translateY(-1px); }}
  :focus-visible {{ outline: 2px solid var(--primary); outline-offset: 2px; }}
  @media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; transition: none !important; }} html {{ scroll-behavior: auto; }} }}
  @media (max-width: 760px) {{ .toc {{ display: none; }} .main {{ padding: 20px 16px 64px; }} .topbar-mid {{ display: none; }} h1 {{ font-size: 22px; }} .dual-col {{ grid-template-columns: 1fr; }} .verify-panel {{ flex-direction: column; align-items: flex-start; }} .verify-counts {{ grid-template-columns: repeat(2, auto); }} }}
</style>
</head>
<body>
<header class="topbar">
  <div class="topbar-left">
    <svg class="logo" viewBox="0 0 24 24" width="22" height="22" aria-hidden="true">
      <circle cx="6" cy="6" r="3" fill="#386CF6"/>
      <circle cx="18" cy="6" r="3" fill="#13A8B8"/>
      <circle cx="12" cy="18" r="3" fill="#9065D8"/>
      <path d="M7.6 8.6 10.8 15.2M16.4 8.6 13.2 15.2M9 6h6" stroke="#7C8DB5" stroke-width="1.4" fill="none"/>
    </svg>
    <span class="product">Engineering Review<span class="product-sub">Workspace</span></span>
  </div>
  <div class="topbar-mid">
    <span class="crumb">{_esc(o.project_name)}</span>
    <span class="crumb-sep">/</span>
    <span class="crumb">{_esc(report.run_id)}</span>
  </div>
  <div class="topbar-right">
    <span class="status-badge">报告已生成</span>
    <span class="crumb-sep">{_esc(report.generated_at[:10])}</span>
    <a class="topbar-btn" href="trace.html">Trace Explorer</a>
  </div>
</header>
<div class="layout">
  <nav class="toc">
    <div class="toc-head">Report Contents</div>
    {toc_html}
  </nav>
  <div class="main">
    <h1>Engineering Review Report</h1>
    <div class="meta">PROJECT · {_esc(o.project_name)} &nbsp;·&nbsp; Review · {_esc(report.run_id)} &nbsp;·&nbsp; {_esc(report.generated_at[:10])}</div>

    <section id="sec-01">
      <h2>01 · Overview</h2>
      {hero_ai}
      <div class="cards">{cards_html}</div>
      <div class="dual-col">
        <div class="col">
          <h3 class="col-title">Agent 本次工作概述</h3>
          <p class="summary">{_esc(summary)}</p>
        </div>
        <div class="col">
          <h3 class="col-title">需人工重点关注</h3>
          {focus_items}
        </div>
      </div>
    </section>

    <section id="sec-02">
      <h2>02 · Project Architecture</h2>
      {org_overview}
      {file_ast_section}
      <div class="arch-controls">
        <span class="arch-toolbar-group">
          <button class="view-btn" data-expand="all">全部展开</button>
          <button class="view-btn" data-expand="modules">折叠到模块</button>
          <button class="view-btn" data-filter="modified">仅显示修改</button>
        </span>
        <span class="arch-divider"></span>
        <span class="arch-toolbar-group">
          <button class="view-btn" data-zoom="out" title="缩小（Ctrl+滚轮也可缩放）">− 缩小</button>
          <button class="view-btn" data-zoom="fit">适应窗口</button>
          <span class="zoom-label" id="zoom-label">100%</span>
          <button class="view-btn" data-zoom="in" title="放大">+ 放大</button>
        </span>
      </div>
      {risk_chips}
      <div class="architecture-canvas arch-explorer" id="arch-explorer"{arch_hidden}>{arch_svg}</div>
      <div class="arch-detail" id="arch-detail" hidden>
        <div class="arch-detail-head"><strong id="arch-detail-title"></strong>
        <button class="view-btn" id="arch-detail-close">×</button></div>
        <dl id="arch-detail-body"></dl>
      </div>
      {annotations_html}
    </section>

    <section id="sec-03">
      <h2>03 · Change Analysis</h2>
      <div class="change-summary">
        <span class="cs-item"><span class="cs-num">{total_files}</span><span class="cs-lbl">文件</span></span>
        <span class="cs-item cs-add"><span class="cs-num">+{o.added_files}</span><span class="cs-lbl">新增</span></span>
        <span class="cs-item cs-mod"><span class="cs-num">{o.modified_files}</span><span class="cs-lbl">修改</span></span>
        <span class="cs-item cs-del"><span class="cs-num">-{o.deleted_files}</span><span class="cs-lbl">删除</span></span>
      </div>
      {bars}
      <table id="changes-table">
        <thead><tr>
          <th data-sort="str">文件</th><th data-sort="str">代码实体</th>
          <th data-sort="str">操作</th><th data-sort="num">+行</th><th data-sort="num">-行</th><th>原始</th>
        </tr></thead>
        <tbody>{change_rows}</tbody>
      </table>
      <h3 style="font-size:14px;margin-top:20px;">Diff 详情</h3>
      {diff_blocks}
    </section>

    <section id="sec-04">
      <h2>04 · Static Analysis <span class="badge">{static_count}</span></h2>
      <p class="muted">静态缺陷检测（S-*，领域 STATIC_DEFECT）：程序确定性的代码级问题，与 Agent 行为风险严格区分（§7 冻结边界 B2）。</p>
      {static_table}
    </section>

    <section id="sec-05">
      <h2>05 · Agent Behavior <span class="badge">{behavior_count}</span></h2>
      <p class="muted">Agent 行为危险（B#-###，领域 AGENT_BEHAVIOR）：来自 L1 行为事件，与静态缺陷永不合并。</p>
      {behavior_table}
    </section>

    <section id="sec-06">
      <h2>06 · Verification <span class="badge">{verification_count}</span></h2>
      {verify_panel}
      <h3 style="font-size:14px;margin-top:20px;">P5 · 验证证据适用性</h3>
      {test_results_table}
      <h3 style="font-size:14px;margin-top:20px;">验证缺口 Finding</h3>
      {verification_table}
    </section>

    <section id="sec-07">
      <h2>07 · Evidence &amp; AI</h2>
      <h3 style="font-size:14px;">Risks &amp; Attention</h3>
      <table><thead><tr><th>等级</th><th>类别</th><th>状态</th><th>说明</th><th>原始</th></tr></thead>
      <tbody>{risk_rows}</tbody></table>
      <h3 style="font-size:14px;margin-top:20px;">数据段状态</h3>
      <table><thead><tr><th>数据段</th><th>状态</th></tr></thead>
      <tbody>{status_rows}</tbody></table>
      {errors_html}
      <h3 style="font-size:14px;margin-top:20px;">证据索引（P6）</h3>
      {evidence_index}
      <h3 style="font-size:14px;margin-top:20px;">Finding 解释 <span class="llm-badge">LLM 解释</span></h3>
      {explanations_html}
      <h3 style="font-size:14px;margin-top:20px;">AI 解读 <span class="llm-badge">LLM 解释</span></h3>
      {llm_section}
      <p class="muted">表格中的「原始」链接跳转到 Trace Explorer（trace.html，只读），锚定到对应 change / risk 记录。</p>
    </section>

    <div class="note">事实由程序确定性得出；推断与风险来自 L2 既有分析，非 L3 重新计算。「LLM 解释」段落为模型生成的自然语言表达，与程序事实（统计数字、结构图、Diff）严格区分，且可经证据徽章回溯。「原始」链接与 trace.html（Trace Explorer，只读）可回溯到原始数据库记录。</div>
  </div>
</div>
<script>
  document.querySelectorAll('th[data-sort]').forEach(th => {{
    th.addEventListener('click', () => {{
      const tbody = th.closest('table').querySelector('tbody');
      const idx = Array.from(th.parentNode.children).indexOf(th);
      const numeric = th.dataset.sort === 'num';
      const asc = th.dataset.dir !== 'asc';
      const rows = Array.from(tbody.querySelectorAll('tr'));
      rows.sort((a, b) => {{
        const av = a.children[idx].textContent.trim();
        const bv = b.children[idx].textContent.trim();
        const cmp = numeric ? (parseInt(av) - parseInt(bv)) : av.localeCompare(bv);
        return asc ? cmp : -cmp;
      }});
      rows.forEach(r => tbody.appendChild(r));
      th.dataset.dir = asc ? 'asc' : 'desc';
    }});
  }});
</script>
<script>{arch_js}</script>
<script>{org_toggle_js}</script>
<script>
  (function () {{
    const links = Array.from(document.querySelectorAll('.toc-item'));
    const secs = Array.from(document.querySelectorAll('section[id]'));
    if (!('IntersectionObserver' in window) || !links.length) return;
    const obs = new IntersectionObserver(function (entries) {{
      entries.forEach(function (e) {{
        if (e.isIntersecting) {{
          links.forEach(function (a) {{ a.classList.toggle('active', a.getAttribute('href') === '#' + e.target.id); }});
        }}
      }});
    }}, {{ rootMargin: '-15% 0px -70% 0px' }});
    secs.forEach(function (s) {{ obs.observe(s); }});
  }})();
</script>
</body>
</html>
"""
