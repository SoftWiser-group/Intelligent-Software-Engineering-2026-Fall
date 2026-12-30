"""分析上下文模型（开发文档 §7.9 / §16.2）。

``AnalysisContext`` 是 LLM 的**唯一事实输入**：只承载程序预处理后的确定性事实
（来自 L1/L2 只读数据 + P0 确定性 Builder），不含任何 LLM 推断结果。

设计边界（§16.2「程序提供事实，LLM 生成解释」）：
- 本模块的字段**全部来自程序**，LLM 无权改写；
- LLM 的产出（``ReportNarrative`` / ``DiagramAnnotation``）见 ``models/llm.py``，
  两者结构上互不依赖、互不引用。
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from tr.l3.models.finding import Finding


class ProjectFact(BaseModel):
    """项目级事实（§7.9）。"""

    model_config = ConfigDict(extra="forbid")

    name: str
    language: list[str] = Field(default_factory=list)
    module_count: int = 0
    root_path: str | None = None


class ModuleFact(BaseModel):
    """模块级事实：模块名 + 其下属实体（类 / 方法 / 函数）的 qualified_name 列表。"""

    model_config = ConfigDict(extra="forbid")

    module_id: str
    name: str
    entities: list[str] = Field(default_factory=list)


class ChangeFact(BaseModel):
    """单条文件修改事实（§7.9）：由 change_records + mapping_records 预处理。"""

    model_config = ConfigDict(extra="forbid")

    change_id: str
    file_path: str
    operation: str                    # CREATE / MODIFY / DELETE / UNKNOWN（§6.2）
    symbol_name: str | None = None    # PHYSICAL 关联命中的符号 qualified_name
    diff_summary: str = ""            # 程序预处理后的 Diff 摘要（§16.3）
    evidence_refs: list[str] = Field(default_factory=list)


class TestFact(BaseModel):
    """单条测试事实（§7.9）：由 test.* 事件预处理。"""

    model_config = ConfigDict(extra="forbid")

    test_id: str
    name: str
    result: str                        # passed / failed / skipped / unknown
    executed_at: str | None = None
    evidence_refs: list[str] = Field(default_factory=list)


class RiskFact(BaseModel):
    """单条风险事实（§7.9）：由 risk_records 整理，不重新计算。"""

    model_config = ConfigDict(extra="forbid")

    risk_id: str
    category: str
    severity: str
    status: str
    title: str
    evidence_refs: list[str] = Field(default_factory=list)


class AnalysisContext(BaseModel):
    """LLM 的唯一事实输入（开发文档 §7.9）。"""

    model_config = ConfigDict(extra="forbid")

    project: ProjectFact
    modules: list[ModuleFact] = Field(default_factory=list)
    changes: list[ChangeFact] = Field(default_factory=list)
    tests: list[TestFact] = Field(default_factory=list)
    risks: list[RiskFact] = Field(default_factory=list)
    findings: list[Finding] = Field(default_factory=list)
    dependency_edges: list[dict[str, Any]] = Field(default_factory=list)
    events_summary: dict[str, Any] = Field(default_factory=dict)
    evidence_gaps: list[dict[str, Any]] = Field(default_factory=list)
    collection_notes: list[str] = Field(default_factory=list)
