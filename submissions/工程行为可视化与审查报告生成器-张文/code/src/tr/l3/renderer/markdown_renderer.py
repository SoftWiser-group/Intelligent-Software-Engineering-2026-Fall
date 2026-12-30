"""Markdown Renderer：ReviewReport → Markdown 七段报告（开发文档 §5.1 / §8 / P8）。

七段：01 Overview / 02 Architecture / 03 Change Analysis / 04 Static Analysis /
05 Agent Behavior / 06 Verification / 07 Evidence & AI。模块结构图以 Mermaid 代码块嵌入；
findings / test_results / finding 解释由 v3 检测产物（P3–P7）承载。
"""

from __future__ import annotations

from tr.l3.analysis.aggregation import EvidenceLinker
from tr.l3.builders import _common
from tr.l3.models.report_model import ReviewReport
from tr.l3.renderer.graph_renderer import render_mermaid

_OPERATION_LABELS = ("CREATE", "MODIFY", "DELETE", "UNKNOWN")
_SEVERITY_ORDER = {"CRITICAL": 5, "HIGH": 4, "MEDIUM": 3, "LOW": 2, "INFO": 1}


def _node_label(report: ReviewReport, node_id: str) -> str:
    """把结构图 node_id 解析为可读 label（用于注释列表）。"""
    for n in report.project_graph.nodes:
        if n["id"] == node_id:
            return n.get("label") or node_id
    return node_id


def _findings_table(report: ReviewReport, domain: str, empty_text: str) -> list[str]:
    """渲染某领域 Finding 的 Markdown 表格（§8/§9/§10）。"""
    findings = sorted(
        (f for f in report.findings if f.domain == domain),
        key=lambda f: (-_SEVERITY_ORDER.get(f.severity, 0), f.rule_id),
    )
    if not findings:
        return [empty_text, ""]
    lines = [
        "| 规则 | 严重度 | 置信度 | 状态 | 位置 | 说明 | 证据 |",
        "|---|---|---|---|---|---|---|",
    ]
    for f in findings:
        loc = f.file_path or f.symbol_id or f.event_id or "—"
        ev = "、".join(r.record_id for r in f.evidence_refs) or "—"
        lines.append(
            f"| {f.rule_id} | {f.severity} | {f.confidence:.0%} | {f.status} | {loc} | {f.title} | {ev} |"
        )
    lines.append("")
    return lines


def _architecture_overview_lines(report: ReviewReport) -> list[str]:
    """渲染 LLM 整理后的模块总览（Markdown 版，五态标签）。

    ``report.architecture_organization`` 存在且含有效模块时，输出模块列表（名称 /
    职责 / 五态状态 / 成员 / 关键关系）；否则返回空列表，只保留程序原始完整结构图
    （§6.3 详细结构保留）。
    """
    org = report.architecture_organization
    if org is None or not org.groups:
        return []

    nodes = report.project_graph.nodes
    id_to_label = {n["id"]: (n.get("label") or n["id"]) for n in nodes}
    id_to_file = {n["id"]: n.get("file") for n in nodes if n.get("file")}

    file_ops: dict[str, set[str]] = {}
    for ec in report.changes.entity_changes:
        file_ops.setdefault(ec.file, set()).add(ec.operation)

    group_name = {g.id: (g.name or g.id) for g in org.groups}
    status_labels = {
        "added": "新增", "modified": "修改", "deleted": "删除",
        "related": "相关", "unchanged": "未改动",
    }

    lines = ["### 模块总览（LLM 整理）", ""]
    if org.overview:
        lines += [org.overview, ""]
    for g in org.groups:
        status = _common.semantic_module_status(g.members, nodes, file_ops)
        lines.append(
            f"- **{g.name or g.id}**（{g.importance} · {status_labels[status]}）：{g.description}"
        )
        for m in g.members:
            label = id_to_label.get(m, m)
            file_ = id_to_file.get(m)
            loc = f"（`{file_}`）" if file_ else ""
            lines.append(f"  - `{label}`{loc}")
        rels = [
            r for r in org.key_relationships
            if r.source == g.id and r.target in group_name
        ]
        for r in rels:
            lines.append(f"  - → **{group_name[r.target]}**：{r.reason}")
    lines.append("")
    return lines


_AST_MD_MAX_DEPTH = 6
_AST_MD_STATUS = {
    "added": "新增", "modified": "修改", "deleted": "删除",
    "related": "相关", "unchanged": "未改动", "source_unavailable": "不可用",
}


def _ast_md_label(node: dict) -> str:
    """AST 节点的可读名称（名称 + 参数签名），供 Markdown 树用。"""
    name = node.get("name")
    params = node.get("params") or []
    sig = f"({' '.join(params)})" if params else ""
    if name and sig:
        return f"{name}{sig}"
    if name:
        return str(name)
    return sig


def _ast_md_bullets(node: dict, indent: int) -> list[str]:
    """递归渲染 AST 节点为缩进列表；超过深度上限时折叠为下级计数。"""
    label = _ast_md_label(node)
    line = node.get("line")
    end_line = node.get("end_line")
    loc = f"@L{line}" if (end_line is None or end_line == line) else f"@L{line}-{end_line}"
    head = f"`{node.get('type')}`"
    if label:
        head += f" {label}"
    if line is not None:
        head += f" {loc}"
    out = [f"{'  ' * indent}- {head}"]
    children = node.get("children") or []
    if indent >= _AST_MD_MAX_DEPTH and children:
        out.append(f"{'  ' * (indent + 1)}- …（{len(children)} 个下级节点）")
        return out
    for c in children:
        out.extend(_ast_md_bullets(c, indent + 1))
    return out


def _file_ast_lines(report: ReviewReport) -> list[str]:
    """渲染「文件级 AST 详情」（Markdown 版）：每个源文件一棵结构 AST。

    与 HTML 版一致：LLM 不参与 AST 构建，此段始终由程序确定性解析生成；
    ``file_asts`` 为空时返回空列表。
    """
    if not report.file_asts:
        return []
    lines = [
        "### 文件级 AST 详情",
        "",
        "> 每个源文件的结构 AST（程序确定性解析，不含 LLM 推断）。",
        "",
    ]
    for f in report.file_asts:
        meta = f"{f.language or '—'} · {_AST_MD_STATUS.get(f.status, f.status)} · {f.node_count} 节点"
        lines.append(f"- **{f.relative_path}**（{meta}）")
        if f.root is None:
            lines.append(f"  - ⚠️ 解析不可用：{f.error or '—'}")
            continue
        children = f.root.get("children") or []
        if not children:
            lines.append("  - （空文件）")
        for c in children:
            lines.extend(_ast_md_bullets(c, 2))
    lines.append("")
    return lines


def render(report: ReviewReport) -> str:
    o = report.overview
    t = report.tests
    total_files = o.added_files + o.modified_files + o.deleted_files
    lines: list[str] = []

    # 结构图节点注释（P6 注释面板，LLM 解释）。
    annotation_lines: list[str] = []
    if report.annotations:
        annotation_lines = [
            "",
            "**节点注释（LLM 解释）**",
            "",
            "| 节点 | 类型 | 注释 | 置信度 |",
            "|---|---|---|---|",
        ]
        for a in report.annotations:
            label = _node_label(report, a.node_id)
            text = " / ".join(
                t for t in (a.responsibility, a.change_explanation, a.relationship_inference) if t
            ) or "（无描述）"
            annotation_lines.append(f"| {label} | {a.annotation_type} | {text} | {a.confidence:.0%} |")

    lines += [
        "# Engineering Review Report",
        "",
        f"> **PROJECT** · {o.project_name}",
        f"> **Review** · {report.run_id} · {report.generated_at[:10]}",
        "",
        "---",
        "",
        "## 01 · Overview",
        "",
        "| 指标 | 值 |",
        "|---|---|",
        f"| 修改文件 | {total_files} |",
        f"| 修改实体 | {o.modified_entities} |",
        f"| 行为事件 | {o.total_events} |",
        f"| 风险记录 | {o.risk_count} |",
        f"| 检测发现 | {len(report.findings)} |",
        "",
        "## 02 · Project Architecture",
        "",
        *_architecture_overview_lines(report),
        *_file_ast_lines(report),
        "```mermaid",
        render_mermaid(report.project_graph),
        "```",
        *annotation_lines,
        "",
        "## 03 · Change Analysis",
        "",
        "| 操作 | 数量 |",
        "|---|---|",
    ]
    ops = report.changes.by_operation
    for op in _OPERATION_LABELS:
        lines.append(f"| {op} | {ops.get(op, 0)} |")
    lines += [
        "",
        "| 文件 | 代码实体 | 操作 | 行数变化 |",
        "|---|---|---|---|",
    ]
    for ec in report.changes.entity_changes:
        entity = ec.entity or "（文件级，未定位到符号）"
        lines.append(f"| {ec.file} | {entity} | {ec.operation} | +{ec.lines_added}/-{ec.lines_deleted} |")
    for fc in report.changes.by_file:
        if fc.diff:
            lines += [
                "",
                f"**{fc.file}** · +{fc.lines_added}/-{fc.lines_deleted}",
                "",
                "```diff",
                fc.diff,
                "```",
            ]

    # 04 · Static Analysis / 05 · Agent Behavior。
    lines += [
        "",
        "## 04 · Static Analysis",
        "",
    ]
    lines += _findings_table(report, "STATIC_DEFECT", "无静态缺陷 Finding。")
    lines += [
        "## 05 · Agent Behavior",
        "",
    ]
    lines += _findings_table(report, "AGENT_BEHAVIOR", "无 Agent 行为风险 Finding。")

    # 06 · Verification：测试统计 + P5 适用性 + 验证缺口。
    lines += [
        "## 06 · Verification",
        "",
    ]
    if t.data_status == "UNAVAILABLE":
        lines.append("测试数据未采集。")
    else:
        lines.append(f"- 通过率：{t.passed}/{t.total}")
        lines.append(f"- 通过 {t.passed} · 失败 {t.failed} · 跳过 {t.skipped} · 未知 {t.unknown}")
    lines += [
        "",
        "**P5 · 验证证据适用性**",
        "",
    ]
    if not report.test_results:
        lines.append("无 P5 测试结果记录。")
    else:
        lines += [
            "| 测试 | 结果 | 适用性 | 命令 | 说明 |",
            "|---|---|---|---|---|",
        ]
        for r in report.test_results:
            cmd = r.command or "—"
            lines.append(
                f"| {r.test_id} | {r.outcome} | {r.applicability} | {cmd} | {r.applicability_reason} |"
            )
    lines += [
        "",
        "**验证缺口 Finding**",
        "",
    ]
    lines += _findings_table(report, "VERIFICATION_GAP", "无验证缺口 Finding。")

    # 07 · Evidence & AI：风险 + 数据段状态 + 证据索引 + finding 解释 + AI 解读。
    lines += [
        "## 07 · Evidence & AI",
        "",
        "### Risks & Attention",
        "",
    ]
    if not report.risks:
        lines.append("无风险记录。")
    else:
        lines += [
            "| 等级 | 类别 | 状态 | 说明 |",
            "|---|---|---|---|",
        ]
        for r in report.risks:
            lines.append(f"| {r.severity} | {r.category} | {r.status} | {r.summary} |")
    lines += [
        "",
        "### 数据段状态",
        "",
        "| 数据段 | 状态 |",
        "|---|---|",
    ]
    for k, v in report.data_status.items():
        lines.append(f"| {k} | {v} |")
    lines.append("")
    if report.analysis_errors:
        lines.append("**分析错误**：")
        for err in report.analysis_errors:
            lines.append(f"- {err}")
        lines.append("")

    lines += [
        "### 证据索引（P6）",
        "",
    ]
    if not report.findings:
        lines.append("无 Finding，无证据索引。")
    else:
        refs = EvidenceLinker.index(report.findings, report.run_id)
        lines += [
            "| 来源 | 表 | 记录 | run |",
            "|---|---|---|---|",
        ]
        for r in refs:
            lines.append(f"| {r.source_type} | {r.table_name} | {r.record_id} | {r.run_id} |")
    lines.append("")

    lines += [
        "### Finding 解释（LLM 解释，非事实）",
        "",
    ]
    if not report.finding_explanations:
        lines.append("无 finding 解释（LLM 未启用或无 finding）。")
    else:
        for e in report.finding_explanations:
            lines.append(f"- **{e.finding_id[:12]}…** {e.summary}")
            if e.interpretation:
                lines.append(f"  - {e.interpretation}")
            if e.review_questions:
                lines.append(f"  - 复核问题：{'；'.join(e.review_questions)}")
            if e.evidence_refs:
                lines.append(f"  - 证据：{'、'.join(e.evidence_refs)}")
            if e.uncertainty:
                lines.append(f"  - 不确定性：{e.uncertainty}")
    lines.append("")

    # AI 解读（LLM 解释，非事实）。
    lines += [
        "### AI 解读（LLM 解释）",
        "",
    ]
    narrative = report.llm_report
    if narrative is None:
        err = f"：{report.llm_status.error}" if report.llm_status.error else ""
        lines.append(f"LLM 增强未生成报告文字（状态 {report.llm_status.status}{err}）。")
    else:
        status = report.llm_status.status
        model = f" · 模型：{report.llm_status.model}" if report.llm_status.model else ""
        lines.append(f"- 状态：{status}{model}")
        lines += [
            "",
            f"**执行摘要**：{narrative.executive_summary}",
            "",
        ]

        def _items(blocks) -> list[str]:
            out: list[str] = []
            for b in blocks:
                refs = f"（证据：{'、'.join(b.evidence_refs)}）" if b.evidence_refs else ""
                out.append(f"- {b.content}{refs}")
            return out or ["- （无）"]

        for title, blocks in (
            ("修改解读", narrative.change_overview),
            ("模块摘要", narrative.module_summaries),
            ("风险解读", narrative.risk_explanations),
            ("审查要点", narrative.review_points),
        ):
            lines.append(f"**{title}**：")
            lines.extend(_items(blocks))
            lines.append("")
        lines += [
            f"**测试说明**：{narrative.test_summary}",
            "",
        ]
        if narrative.limitations:
            lines.append("**局限性**：")
            lines.extend(f"- {x}" for x in narrative.limitations)
            lines.append("")

    lines.append("> 事实由程序确定性得出；「LLM 解释」段为模型生成的自然语言表达，与程序事实严格区分。")
    lines.append("> 证据引用可回溯到原始数据库记录（Trace Explorer，只读）。")

    return "\n".join(lines) + "\n"
