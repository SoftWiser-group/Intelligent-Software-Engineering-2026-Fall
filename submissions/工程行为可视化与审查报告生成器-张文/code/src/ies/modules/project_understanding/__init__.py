"""M2 项目结构理解模块（迁移子集）。

只保留 trajectory-reporter 的 L3 报告生成所需的静态结构能力：工作区快照、
AST 符号解析、文件级依赖图、符号级调用图、结构 / 依赖图 Mermaid 渲染与目录
扫描器。原始 IES 里的 ``analyzer`` / ``change_summary`` / ``initializer`` /
``manifest`` / ``comparison`` / ``artifacts`` / ``parse_cache`` /
``static_analysis`` 属离线初始化扩展，未迁移（``scan_directory`` +
``L2Repository.persist_snapshot`` 已覆盖所需）。
"""

from ies.modules.project_understanding.call_graph import CallGraph, build_call_graph
from ies.modules.project_understanding.dependency_graph import (
    DependencyGraph,
    build_dependency_graph,
)
from ies.modules.project_understanding.diagram import (
    render_dependency_graph,
    render_project_structure,
)
from ies.modules.project_understanding.scanner import (
    CODE_EXTENSIONS,
    ProjectInfo,
    ScanLimit,
    ScanResult,
    scan_directory,
)
from ies.modules.project_understanding.snapshot import WorkspaceSnapshot
from ies.modules.project_understanding.structure import (
    ModuleInfo,
    ProjectStructure,
    ProjectStructureExtractor,
)

__all__ = [
    "WorkspaceSnapshot",
    "DependencyGraph",
    "build_dependency_graph",
    "CallGraph",
    "build_call_graph",
    "ProjectStructure",
    "ModuleInfo",
    "ProjectStructureExtractor",
    "render_dependency_graph",
    "render_project_structure",
    "scan_directory",
    "ScanResult",
    "ProjectInfo",
    "ScanLimit",
    "CODE_EXTENSIONS",
]
