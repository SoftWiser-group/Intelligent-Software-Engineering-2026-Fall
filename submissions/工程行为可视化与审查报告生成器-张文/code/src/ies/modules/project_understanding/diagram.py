"""M1 工程图生成：把统一代码关系数据渲染为 Mermaid 文本。

渲染只做「关系数据 -> 图文本」的确定性转换，保证图表反映真实代码，而非
LLM 想象出来的关系；LLM 仅生成辅助说明。
"""

import re

from ies.modules.project_understanding.dependency_graph import DependencyGraph
from ies.modules.project_understanding.structure import ProjectStructure


def _node(path: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]", "_", path)


def render_dependency_graph(graph: DependencyGraph) -> str:
    """把依赖图渲染为 Mermaid flowchart（LR）。"""
    lines = ["flowchart LR"]
    for src, dst in graph.edges:
        lines.append(f"    {_node(src)} --> {_node(dst)}")
    return "\n".join(lines)


def render_project_structure(structure: ProjectStructure) -> str:
    """把项目结构渲染为 Mermaid 模块清单（用于人类快速浏览）。"""
    lines = ["flowchart LR"]
    for m in structure.modules:
        lines.append(f'    {_node(m.path)}["{m.path}"]')
    return "\n".join(lines)
