"""Architecture Graph 数据协议（开发文档 §12）与 ProjectModel（§15 ``project_model``）。

v3 用结构化 nodes / edges 作为唯一结构数据（§12.1），Mermaid 仅作导出/静态预览。
图四层（§12.2）：PROJECT → MODULE → CLASS → METHOD/FUNCTION（Feature 先退化为类）；
关系边五类（§12.3）：CONTAINS / DEPENDS_ON / CALLS / IMPACTS / RISK_LINK。

本模块只定义数据契约，节点/边由 ``analysis/project/*`` 构建；``finding_ids`` /
``ai_annotation_id`` / IMPACTS / RISK_LINK 由 P3–P7 填充，P2 阶段为空。
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

# --- 受控词表 ---

GraphNodeType = Literal["PROJECT", "MODULE", "CLASS", "FUNCTION", "METHOD"]
GraphRelation = Literal["CONTAINS", "DEPENDS_ON", "CALLS", "IMPACTS", "RISK_LINK"]
EvidenceType = Literal["AST", "STATIC_ANALYSIS", "RULE", "LLM"]
ChangeStatus = Literal["UNCHANGED", "ADDED", "MODIFIED", "DELETED", "RENAMED", "RELATED"]


class GraphNode(BaseModel):
    """结构图节点（§12.1）。"""

    model_config = ConfigDict(extra="forbid")

    id: str
    parent_id: str | None
    node_type: GraphNodeType
    label: str
    file_path: str | None
    start_line: int | None
    end_line: int | None

    change_status: ChangeStatus
    finding_ids: list[str] = Field(default_factory=list)
    ai_annotation_id: str | None = None


class GraphEdge(BaseModel):
    """结构图关系边（§12.1 / §12.3）。"""

    model_config = ConfigDict(extra="forbid")

    id: str
    source: str
    target: str
    relation: GraphRelation
    evidence_type: EvidenceType
    confidence: float | None = None


class ArchitectureGraph(BaseModel):
    """Architecture Graph（§12.1）：结构化节点 + 关系边。"""

    model_config = ConfigDict(extra="forbid")

    nodes: list[GraphNode] = Field(default_factory=list)
    edges: list[GraphEdge] = Field(default_factory=list)
    layout: str = "hierarchy"
    data_status: str = "UNAVAILABLE"


# --- ProjectModel（§15 ``project_model``：模块 → 类 → 方法/函数 层级） ---


class SymbolModel(BaseModel):
    """单个方法 / 函数（L3，§12.2）。"""

    model_config = ConfigDict(extra="forbid")

    symbol_id: str
    name: str
    qualified_name: str
    kind: Literal["FUNCTION", "METHOD"]
    file_path: str | None
    start_line: int | None
    change_status: ChangeStatus


class ClassModel(BaseModel):
    """单个类（L2，§12.2）。"""

    model_config = ConfigDict(extra="forbid")

    symbol_id: str
    name: str
    qualified_name: str
    file_path: str | None
    start_line: int | None
    change_status: ChangeStatus
    methods: list[SymbolModel] = Field(default_factory=list)


class ModuleModel(BaseModel):
    """顶层模块（L1，§12.2）：类 + 顶层函数。"""

    model_config = ConfigDict(extra="forbid")

    module_id: str
    name: str
    change_status: ChangeStatus
    classes: list[ClassModel] = Field(default_factory=list)
    functions: list[SymbolModel] = Field(default_factory=list)


class ProjectModel(BaseModel):
    """项目结构模型（§15 ``project_model``）：模块 → 类 → 方法/函数 层级。"""

    model_config = ConfigDict(extra="forbid")

    name: str
    root_path: str | None
    language: list[str] = Field(default_factory=list)
    modules: list[ModuleModel] = Field(default_factory=list)
