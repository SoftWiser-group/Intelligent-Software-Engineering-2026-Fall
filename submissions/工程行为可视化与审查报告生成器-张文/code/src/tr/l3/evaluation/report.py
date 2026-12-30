"""P10 评估报告数据模型与渲染（开发文档 §21.2 / §22.4 交付物「测试报告」）。

:class:`EvaluationReport` 承载可复现的评估结果，序列化为 JSON；Markdown / HTML
渲染器生成人类可读报告。LLM 解释证据引用有效率在未启用 LLM 时恒为 N/A（离线）。
"""

from __future__ import annotations

import html as _html
from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, Field

from tr.l3.evaluation.dataset import RULE_TITLES
from tr.l3.evaluation.metrics import DetailRow, MetricSet, RuleResult

DOMAIN_LABELS = {
    "STATIC_DEFECT": "静态缺陷",
    "AGENT_BEHAVIOR": "Agent 行为",
    "VERIFICATION_GAP": "验证缺口",
}

_KIND_LABELS = {
    "FP": "误报（FP）",
    "FN": "漏报（FN）",
    "EVIDENCE_MISSING": "证据缺失",
}


class EndToEndResult(BaseModel):
    """一次端到端检测的结果（正常对照 / 注入风险）。"""

    model_config = ConfigDict(extra="forbid")

    project: str
    kind: str                          # "normal" | "seeded"
    expected: list[str] = Field(default_factory=list)   # 期望命中的规则
    detected_behavior: list[str] = Field(default_factory=list)
    detected_static: list[str] = Field(default_factory=list)
    detected_verification: list[str] = Field(default_factory=list)
    tp: list[str] = Field(default_factory=list)
    fn: list[str] = Field(default_factory=list)
    fp: list[str] = Field(default_factory=list)
    latency_ms: float = 0.0


class EvaluationReport(BaseModel):
    """P10 评估报告（§21.2 / §22.4）。"""

    model_config = ConfigDict(extra="forbid")

    generated_at: str
    enabled_rules: list[str] = Field(default_factory=list)

    overall: MetricSet
    by_domain: dict[str, MetricSet] = Field(default_factory=dict)
    rule_results: list[RuleResult] = Field(default_factory=list)

    false_positives: list[DetailRow] = Field(default_factory=list)
    false_negatives: list[DetailRow] = Field(default_factory=list)
    evidence_missing: list[DetailRow] = Field(default_factory=list)

    end_to_end: list[EndToEndResult] = Field(default_factory=list)

    llm_note: str = "N/A（未启用 LLM）"


def _pct(x: float | None) -> str:
    return "—" if x is None else f"{x * 100:.2f}%"


def _num(x: float) -> str:
    return f"{x:.4f}"


def _title(rule_id: str) -> str:
    return RULE_TITLES.get(rule_id, rule_id)


# --- Markdown ---

def render_evaluation_markdown(report: EvaluationReport) -> str:
    """把评估报告渲染为 Markdown 测试报告。"""
    lines: list[str] = []
    o = report.overall

    lines.append("# 评估测试报告（P10 数据集与端到端实验）")
    lines.append("")
    lines.append(f"> 生成时间：{report.generated_at}　|　启用规则：{len(report.enabled_rules)} 条")
    lines.append("")

    lines.append("## 总体指标")
    lines.append("")
    lines.append("| 指标 | 值 |")
    lines.append("|---|---|")
    lines.append(f"| TP / FP / FN / TN | {o.tp} / {o.fp} / {o.fn} / {o.tn} |")
    lines.append(f"| Precision | {_num(o.precision)} |")
    lines.append(f"| Recall | {_num(o.recall)} |")
    lines.append(f"| F1 | {_num(o.f1)} |")
    lines.append(f"| 误报率 FPR | {_num(o.fpr)} |")
    lines.append(f"| 定位准确率 | {_pct(o.localization_accuracy)} |")
    lines.append(f"| 证据完整率 | {_pct(o.evidence_completeness)} |")
    lines.append(f"| 规则覆盖率 | {_pct(o.rule_coverage)} |")
    lines.append(f"| 检测延迟 | {o.latency_ms:.1f} ms |")
    lines.append("")

    lines.append("## 分域指标（静态缺陷 / Agent 行为 / 验证缺口 分别统计）")
    lines.append("")
    lines.append("| 域 | TP | FP | FN | TN | Precision | Recall | F1 | FPR | 定位 | 证据 | 覆盖 | 延迟(ms) |")
    lines.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for domain, m in report.by_domain.items():
        lines.append(
            f"| {DOMAIN_LABELS.get(domain, domain)} | {m.tp} | {m.fp} | {m.fn} | {m.tn} | "
            f"{_num(m.precision)} | {_num(m.recall)} | {_num(m.f1)} | {_num(m.fpr)} | "
            f"{_pct(m.localization_accuracy)} | {_pct(m.evidence_completeness)} | "
            f"{_pct(m.rule_coverage)} | {m.latency_ms:.1f} |")
    lines.append("")

    lines.append("## 逐规则结果")
    lines.append("")
    lines.append("| 规则 | 标题 | 域 | 正例 | 负例 | TP | FP | FN | 定位 | 证据缺失 |")
    lines.append("|---|---|---|---|---|---|---|---|---|---|---|")
    for r in report.rule_results:
        loc = "—" if r.localized is None else ("✓" if r.localized else "✗")
        lines.append(
            f"| {r.rule_id} | {_title(r.rule_id)} | {DOMAIN_LABELS.get(r.domain, r.domain)} | "
            f"{'✓' if r.has_positive else '—'} | {'✓' if r.has_negative else '—'} | "
            f"{r.tp} | {r.fp} | {r.fn} | {loc} | {r.evidence_missing} |")
    lines.append("")

    lines.append("## 误报（FP）明细")
    lines.append("")
    _render_details_md(lines, report.false_positives)
    lines.append("")

    lines.append("## 漏报（FN）明细")
    lines.append("")
    _render_details_md(lines, report.false_negatives)
    lines.append("")

    lines.append("## 证据缺失明细")
    lines.append("")
    _render_details_md(lines, report.evidence_missing)
    lines.append("")

    lines.append("## 端到端验证（正常对照误报可统计 + 注入风险可命中）")
    lines.append("")
    for e in report.end_to_end:
        kind = "正常对照" if e.kind == "normal" else "注入风险"
        lines.append(f"### {e.project}（{kind}）")
        lines.append("")
        lines.append(
            f"- 行为发现：{_fmt_rules(e.detected_behavior)}；静态发现：{_fmt_rules(e.detected_static)}；"
            f"验证发现：{_fmt_rules(e.detected_verification)}")
        if e.expected:
            lines.append(f"- 期望命中：{_fmt_rules(e.expected)}")
            lines.append(f"- 命中 TP：{_fmt_rules(e.tp)}；漏报 FN：{_fmt_rules(e.fn)}；误报 FP：{_fmt_rules(e.fp)}")
        else:
            lines.append(f"- 误报（行为/验证）FP：{_fmt_rules(e.fp)}（正常对照应为空）")
        lines.append(f"- 检测延迟：{e.latency_ms:.1f} ms")
        lines.append("")

    lines.append("## 说明")
    lines.append("")
    lines.append(f"- LLM 解释证据引用有效率：{report.llm_note}")
    lines.append("- 指标由 `src/tr/l3/evaluation/` 可复现生成；重复运行 `demo_eval.py` 指标字段一致（`generated_at` 除外）。")
    lines.append("")
    return "\n".join(lines)


def _fmt_rules(rules: list[str]) -> str:
    return "、".join(rules) if rules else "无"


def _render_details_md(lines: list[str], rows: list[DetailRow]) -> None:
    if not rows:
        lines.append("（无）")
        return
    for r in rows:
        target = f"（target={r.target}）" if r.target else ""
        fid = f"（finding={r.finding_id[:12]}…）" if r.finding_id else ""
        lines.append(f"- [{r.scenario_id}] {r.rule_id} {target}{fid}")


# --- HTML ---

def render_evaluation_html(report: EvaluationReport) -> str:
    """把评估报告渲染为自包含 HTML（内联 CSS）。"""
    o = report.overall
    parts: list[str] = []
    parts.append("<!DOCTYPE html>")
    parts.append('<html lang="zh-CN"><head><meta charset="utf-8">')
    parts.append("<title>评估测试报告（P10）</title>")
    parts.append(_CSS)
    parts.append("</head><body>")
    parts.append('<div class="wrap">')
    parts.append("<h1>评估测试报告（P10 数据集与端到端实验）</h1>")
    parts.append(f'<p class="meta">生成时间：{_html.escape(report.generated_at)}　|　'
                 f"启用规则：{len(report.enabled_rules)} 条</p>")

    parts.append("<h2>总体指标</h2>")
    parts.append('<table><tr><th>TP</th><th>FP</th><th>FN</th><th>TN</th>'
                 "<th>Precision</th><th>Recall</th><th>F1</th><th>FPR</th>"
                 "<th>定位</th><th>证据</th><th>覆盖</th><th>延迟(ms)</th></tr>")
    parts.append(f"<tr><td>{o.tp}</td><td>{o.fp}</td><td>{o.fn}</td><td>{o.tn}</td>"
                 f"<td>{_num(o.precision)}</td><td>{_num(o.recall)}</td><td>{_num(o.f1)}</td>"
                 f"<td>{_num(o.fpr)}</td><td>{_pct(o.localization_accuracy)}</td>"
                 f"<td>{_pct(o.evidence_completeness)}</td><td>{_pct(o.rule_coverage)}</td>"
                 f"<td>{o.latency_ms:.1f}</td></tr></table>")

    parts.append("<h2>分域指标</h2>")
    parts.append('<table><tr><th>域</th><th>TP</th><th>FP</th><th>FN</th><th>TN</th>'
                 "<th>Precision</th><th>Recall</th><th>F1</th><th>FPR</th></tr>")
    for domain, m in report.by_domain.items():
        parts.append(f"<tr><td>{DOMAIN_LABELS.get(domain, domain)}</td><td>{m.tp}</td><td>{m.fp}</td>"
                     f"<td>{m.fn}</td><td>{m.tn}</td><td>{_num(m.precision)}</td>"
                     f"<td>{_num(m.recall)}</td><td>{_num(m.f1)}</td><td>{_num(m.fpr)}</td></tr>")
    parts.append("</table>")

    parts.append("<h2>逐规则结果</h2>")
    parts.append('<table><tr><th>规则</th><th>标题</th><th>域</th><th>正例</th><th>负例</th>'
                 "<th>TP</th><th>FP</th><th>FN</th><th>定位</th><th>证据缺失</th></tr>")
    for r in report.rule_results:
        loc = "—" if r.localized is None else ("✓" if r.localized else "✗")
        parts.append(f"<tr><td>{r.rule_id}</td><td>{_html.escape(_title(r.rule_id))}</td>"
                     f"<td>{DOMAIN_LABELS.get(r.domain, r.domain)}</td>"
                     f"<td>{'✓' if r.has_positive else '—'}</td><td>{'✓' if r.has_negative else '—'}</td>"
                     f"<td>{r.tp}</td><td>{r.fp}</td><td>{r.fn}</td><td>{loc}</td>"
                     f"<td>{r.evidence_missing}</td></tr>")
    parts.append("</table>")

    parts.append("<h2>误报 / 漏报 / 证据缺失明细</h2>")
    _render_details_html(parts, "误报（FP）", report.false_positives)
    _render_details_html(parts, "漏报（FN）", report.false_negatives)
    _render_details_html(parts, "证据缺失", report.evidence_missing)

    parts.append("<h2>端到端验证</h2>")
    for e in report.end_to_end:
        kind = "正常对照" if e.kind == "normal" else "注入风险"
        parts.append(f"<h3>{_html.escape(e.project)}（{kind}）</h3>")
        parts.append('<table><tr><th>行为</th><th>静态</th><th>验证</th><th>期望</th>'
                     "<th>TP</th><th>FN</th><th>FP</th><th>延迟(ms)</th></tr>")
        parts.append(f"<tr><td>{_html.escape(_fmt_rules(e.detected_behavior))}</td>"
                     f"<td>{_html.escape(_fmt_rules(e.detected_static))}</td>"
                     f"<td>{_html.escape(_fmt_rules(e.detected_verification))}</td>"
                     f"<td>{_html.escape(_fmt_rules(e.expected))}</td>"
                     f"<td>{_html.escape(_fmt_rules(e.tp))}</td>"
                     f"<td>{_html.escape(_fmt_rules(e.fn))}</td>"
                     f"<td>{_html.escape(_fmt_rules(e.fp))}</td>"
                     f"<td>{e.latency_ms:.1f}</td></tr></table>")

    parts.append("<h2>说明</h2>")
    parts.append(f"<p>LLM 解释证据引用有效率：{_html.escape(report.llm_note)}</p>")
    parts.append("</div></body></html>")
    return "\n".join(parts)


def _render_details_html(parts: list[str], label: str, rows: list[DetailRow]) -> None:
    parts.append(f"<h3>{label}</h3>")
    if not rows:
        parts.append("<p class=\"muted\">（无）</p>")
        return
    parts.append("<ul>")
    for r in rows:
        target = f"（target={_html.escape(r.target)}）" if r.target else ""
        fid = f"（finding={r.finding_id[:12]}…）" if r.finding_id else ""
        parts.append(f"<li>[{r.scenario_id}] {r.rule_id} {target}{fid}</li>")
    parts.append("</ul>")


_CSS = """
<style>
body { font-family: -apple-system, "Segoe UI", "Microsoft YaHei", sans-serif;
       margin: 0; background: #f7f8fa; color: #1f2933; }
.wrap { max-width: 960px; margin: 0 auto; padding: 24px 32px 48px; }
h1 { font-size: 22px; border-bottom: 2px solid #2563eb; padding-bottom: 8px; }
h2 { font-size: 17px; margin-top: 28px; color: #1d4ed8; }
h3 { font-size: 14px; margin-top: 16px; }
.meta { color: #6b7280; font-size: 13px; }
table { border-collapse: collapse; width: 100%; margin: 8px 0 16px; font-size: 13px;
        background: #fff; }
th, td { border: 1px solid #e5e7eb; padding: 6px 8px; text-align: left; }
th { background: #eff6ff; }
.muted { color: #9ca3af; }
ul { font-size: 13px; }
li { margin: 2px 0; }
</style>
"""


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()
