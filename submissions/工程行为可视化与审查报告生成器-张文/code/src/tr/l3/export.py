"""Report Exporter（P6 联调验收）：把一份 ReviewReport 落盘为完整报告集。

导出物（开发文档 §13.2「报告可导出 HTML 和 JSON」）：

- ``report.html``   交互式单文件报告（内联 CSS / JS / SVG）
- ``report.md``     人类可读六段 Markdown（含 Mermaid 结构图）
- ``report.json``   完整 ``ReviewReport``（可 ``model_validate_json`` 回读）
- ``trace.html``    Trace Explorer（只读原始证据浏览，报告「原始」链接的跳转目标）
- ``graph.svg``     模块结构图 SVG
- ``graph.mmd``     模块结构图 Mermaid 源码

全部离线自包含，无外部 CDN / 运行时依赖。
"""

from __future__ import annotations

import json
from pathlib import Path

from ies.l2 import L2Repository
from tr.l3.models.analysis import AnalysisContext
from tr.l3.models.report_model import ReviewReport
from tr.l3.renderer import (
    render_html,
    render_markdown,
    render_mermaid,
    render_svg,
    render_trace_html,
)


def export_bundle(
    report: ReviewReport,
    *,
    repo: L2Repository,
    out_dir: str | Path,
    analysis: AnalysisContext | None = None,
) -> dict[str, Path]:
    """导出完整报告集，返回 ``{产物名: 路径}``。

    LLM Enrichment 的派生文件（§16.6）：当传入 ``analysis``（AnalysisContext）时
    追加 ``analysis.json``；当报告携带 LLM 产出时追加 ``annotations.json`` 与
    ``metadata.json``（LLM 状态元数据）；结构图始终导出 ``architecture.json``。
    """
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    files: dict[str, Path] = {}

    def _write(name: str, content: str) -> None:
        path = out / name
        path.write_text(content, encoding="utf-8")
        files[name] = path

    _write("report.html", render_html(report))
    _write("report.md", render_markdown(report))
    _write("report.json", report.model_dump_json(indent=2))
    _write(
        "trace.html",
        render_trace_html(repo, run_id=report.run_id, project_id=report.project_id),
    )
    _write("graph.svg", render_svg(report.project_graph))
    _write("graph.mmd", render_mermaid(report.project_graph))

    # AnalysisContext 事实层（§16.6 analysis.json）。
    if analysis is not None:
        _write("analysis.json", analysis.model_dump_json(indent=2))

    # LLM 产出派生文件（§16.6）。
    if report.annotations or report.llm_report is not None:
        _write(
            "annotations.json",
            json.dumps(
                {"annotations": [a.model_dump(mode="json") for a in report.annotations]},
                ensure_ascii=False,
                indent=2,
            ),
        )
        _write(
            "metadata.json",
            json.dumps(
                {
                    "report": report.llm_status.model_dump(mode="json"),
                    "annotations": report.annotation_status.model_dump(mode="json"),
                },
                ensure_ascii=False,
                indent=2,
            ),
        )

    return files
