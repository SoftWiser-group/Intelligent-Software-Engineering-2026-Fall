"""项目结构图模型（开发文档 §7.2 / §8.3）。"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ProjectGraph(BaseModel):
    """项目结构图：节点 + 边。

    节点/边用 dict 表示，前端 React Flow 与静态图（SVG / Mermaid）共用同一份数据。

    节点 ``kind``：``module`` / ``feature``（类）/ ``entity``（方法 / 函数）。
    节点 ``status``（§8.3 五态）：``added`` / ``modified`` / ``deleted`` / ``related`` /
    ``unchanged``（``added`` / ``deleted`` 仅模块级，由快照差分确定性推导）。
    边 ``kind``：``contains``（层级归属，P1 已实现）；``depends`` / ``calls``（P3 补齐）。
    """

    model_config = ConfigDict(extra="forbid")

    nodes: list[dict[str, Any]] = Field(default_factory=list)
    edges: list[dict[str, Any]] = Field(default_factory=list)


class FileAst(BaseModel):
    """单个源文件的文件级 AST（开发文档 §26，展示用，程序确定性解析）。

    与 :class:`ProjectGraph` 的模块/功能/实体结构不同，这里保留每个源文件的**整棵
    结构 AST**（类 / 方法 / 条件分支 / 循环 / 调用等），供「点击文件名 → 查看该文件
    AST」交互使用。解析失败不抛异常：``root`` 为 None，``error`` 记原因，``status``
    记 ``source_unavailable``（文件缺失 / 超大 / 不可解析）。
    """

    model_config = ConfigDict(extra="forbid")

    relative_path: str
    language: str | None = None
    status: str  # added / modified / unchanged / source_unavailable
    node_count: int = 0
    root: dict[str, Any] | None = None  # 根节点 type="program"
    error: str | None = None
