"""Report Renderer：ReviewReport → HTML / Markdown / SVG（开发文档 §5.1 / §8）。"""

from tr.l3.renderer.graph_renderer import (
    collapse,
    render_mermaid,
    render_svg,
    subgraph,
)
from tr.l3.renderer.html_renderer import render as render_html
from tr.l3.renderer.markdown_renderer import render as render_markdown
from tr.l3.renderer.trace_html import render_trace_html

__all__ = [
    "render_html",
    "render_markdown",
    "render_trace_html",
    "render_svg",
    "render_mermaid",
    "subgraph",
    "collapse",
]
