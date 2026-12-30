"""LLM 输出模型（开发文档 §7.10 / §16.2）。

这些是「LLM 生成解释」层的模型，**不是事实层**：
- 事实层由 ``AnalysisContext`` 承载（程序生成，只读）；
- 解释层的每条文字都要求携带 ``evidence_refs``，回溯到事实锚点
  （change_id / test_id / risk_id），供 UI 呈现与人工追溯。

LLM 输出按**不可信数据**处理：``extra="ignore"`` 容忍真实模型输出中的多余字段，
避免因多余字段导致整体校验失败（多余字段被静默丢弃，不进入结果）。
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from ies.l2.models import utcnow_iso


class GenerationStatus(BaseModel):
    """单类 LLM 任务（Report Writer / Diagram Annotator）的生成状态（§7.10）。"""

    model_config = ConfigDict(extra="forbid")

    status: Literal["PENDING", "SUCCESS", "PARTIAL", "UNAVAILABLE", "FAILED"] = "PENDING"
    model: str | None = None
    generated_at: str | None = None
    error: str | None = None


class EvidenceLinkedText(BaseModel):
    """一段带证据引用的解释文字（§16.3）：文字是解释，evidence_refs 是事实锚点。"""

    model_config = ConfigDict(extra="ignore")

    content: str
    evidence_refs: list[str] = Field(default_factory=list)


class ReportNarrative(BaseModel):
    """Report Writer 产出的报告语义文字（§16.3）。

    只承载「自然语言表达」，不承载任何统计数字的权威值——统计数字由程序生成
    （``ReportOverview`` / ``TestSummary``），LLM 若引用数字必须与事实一致。
    """

    model_config = ConfigDict(extra="ignore")

    executive_summary: str = ""
    change_overview: list[EvidenceLinkedText] = Field(default_factory=list)
    module_summaries: list[EvidenceLinkedText] = Field(default_factory=list)
    risk_explanations: list[EvidenceLinkedText] = Field(default_factory=list)
    test_summary: str = ""
    review_points: list[EvidenceLinkedText] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


class DiagramAnnotation(BaseModel):
    """Diagram Annotator 为单个结构图节点生成的语义注释（§16.4）。

    关系推断只作为**注释**展示，绝不写回图结构（§16.4「不接受生成的新依赖边」）。
    """

    model_config = ConfigDict(extra="ignore")

    node_id: str
    annotation_type: Literal[
        "PROJECT_CONTEXT", "CHANGE_EXPLANATION", "RELATIONSHIP_INFERENCE"
    ] = "PROJECT_CONTEXT"
    responsibility: str = ""
    current_state: str = ""
    change_explanation: str = ""
    relationship_inference: str = ""
    related_node_ids: list[str] = Field(default_factory=list)
    evidence_refs: list[str] = Field(default_factory=list)
    confidence: float = 1.0


class DiagramAnnotationResult(BaseModel):
    """Diagram Annotator 单批/合并后的注释集合。"""

    model_config = ConfigDict(extra="ignore")

    annotations: list[DiagramAnnotation] = Field(default_factory=list)


class FindingExplanation(BaseModel):
    """Finding Explainer 为单条 Finding 生成的解释（§18.3，三任务之一）。

    - 只解释规则**为什么触发**、对项目**可能意味着什么**，不重评严重度 / 置信度；
    - ``evidence_refs`` 只允许引用该 finding 自己的证据记录 ID（§18.5 证据白名单）；
    - ``uncertainty`` 无法确定时写「无法从当前证据确认」，不把推断写成事实（§18.4）。
    """

    model_config = ConfigDict(extra="ignore", protected_namespaces=())

    finding_id: str
    summary: str = ""
    interpretation: str = ""
    review_questions: list[str] = Field(default_factory=list)
    evidence_refs: list[str] = Field(default_factory=list)
    uncertainty: str | None = None
    model_id: str = ""
    prompt_version: str = ""
    generated_at: str = ""


class FindingExplanationResult(BaseModel):
    """Finding Explainer 单批/合并后的解释集合。"""

    model_config = ConfigDict(extra="ignore")

    explanations: list[FindingExplanation] = Field(default_factory=list)


class ArchitectureGroup(BaseModel):
    """Architecture Organizer 归纳出的功能模块（L3 结构图 LLM 整理）。

    只对程序提取的真实实体做「职责分组」，不创建新实体；``members`` 里是程序
    生成的实体 ID，必须存在于程序原始实体集合（由 validator 校验）。
    """

    model_config = ConfigDict(extra="ignore")

    id: str
    name: str = ""
    description: str = ""
    members: list[str] = Field(default_factory=list)
    importance: str = "CORE"


class KeyRelationship(BaseModel):
    """Architecture Organizer 筛选出的模块间重要关系。

    ``source`` / ``target`` 使用模块 ID；程序必须能从成员实体的真实依赖边验证该关系。
    """

    model_config = ConfigDict(extra="ignore")

    source: str
    target: str
    reason: str = ""


class KeyAnnotation(BaseModel):
    """Architecture Organizer 对关键实体的简短注释（``target`` 为原始实体 ID）。"""

    model_config = ConfigDict(extra="ignore")

    target: str
    content: str = ""


class ArchitectureOrganization(BaseModel):
    """Architecture Organizer 输出（对应结构整理的 JSON Schema）。

    顶层即为 LLM 的 JSON 输出：overview / groups / key_relationships / annotations。
    经 ``validate_organization`` 校验（实体合法、无重复归属、关系可验证、修改覆盖）
    后进入报告；校验失败则回退程序原始结构图。
    """

    model_config = ConfigDict(extra="ignore")

    overview: str = ""
    groups: list[ArchitectureGroup] = Field(default_factory=list)
    key_relationships: list[KeyRelationship] = Field(default_factory=list)
    annotations: list[KeyAnnotation] = Field(default_factory=list)
