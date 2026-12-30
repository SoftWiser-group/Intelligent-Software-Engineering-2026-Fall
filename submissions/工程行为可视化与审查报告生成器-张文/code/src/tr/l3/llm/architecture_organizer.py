"""Architecture Organizer（L3 结构图 LLM 整理功能）。

把程序提取的**扁平结构**（大量函数/方法平铺）经 LLM 语义归纳为少量功能模块，
再由程序校验，最终生成「简洁 + 带文字说明」的结构图总览。

设计要点（对应开发方案）：
- **不让 LLM 读源码 / 不自行扫描**：只送 ``ArchitectureSummary``（程序提取的实体、
  依赖、修改记录），由 :func:`build_architecture_summary` 组装；
- **LLM 只提供整理建议**：产出经 :func:`validate_organization` 严格校验
  （实体合法、无重复归属、关系可验证、修改覆盖、规模限制）；
- **校验失败即回退**：``ArchitectureOrganizer.generate`` 校验不过返回 ``None``，
  由上层回退到程序原始结构图，LLM 只是增强步骤，不成为报告生成的必要依赖。

实体 ID 复用 ``ProjectGraph`` 节点的 ``id``（程序生成、全局唯一），依赖边来自
``ProjectGraph`` 的 ``depends`` / ``calls`` 边，修改实体来自节点 ``status=modified``
——三者都不做新的代码扫描。
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from tr.l3.llm.client import LLMClient
from tr.l3.models.llm import (
    ArchitectureGroup,
    ArchitectureOrganization,
    KeyAnnotation,
    KeyRelationship,
)
from tr.l3.models.project_model import ProjectGraph

PROMPT_VERSION = "1"

_PROMPT_PATH = Path(__file__).parent / "prompts" / "architecture_organizer.md"

_FALLBACK_PROMPT = (
    "[TASK=architecture]\n"
    "你是软件工程项目架构分析助手，根据程序提取的结构摘要，把实体归纳为少量功能模块，"
    "只依据输入，不虚构实体与依赖。输出 JSON：{\"overview\": \"\", \"groups\": "
    "[{\"id\": \"\", \"name\": \"\", \"description\": \"\", \"members\": [], \"importance\": \"CORE\"}], "
    "\"key_relationships\": [{\"source\": \"\", \"target\": \"\", \"reason\": \"\"}], "
    "\"annotations\": [{\"target\": \"\", \"content\": \"\"}]}"
)


class ArchitectureSummary(BaseModel):
    """结构摘要：LLM 的唯一结构输入（程序提取结果，非源码）。"""

    model_config = ConfigDict(extra="forbid")

    project_name: str = ""
    entities: list[dict[str, Any]] = Field(default_factory=list)
    dependencies: list[dict[str, str]] = Field(default_factory=list)
    modified_entities: list[str] = Field(default_factory=list)


def build_architecture_summary(
    graph: ProjectGraph,
    *,
    project_name: str = "",
    modified_entities: list[str] | None = None,
) -> ArchitectureSummary:
    """组装结构摘要：实体（feature/entity）、真实依赖边、本次修改实体。

    ``modified_entities`` 缺省时取节点 ``status == "modified"`` 的 feature/entity
    （该状态由 ProjectBuilder 依据变更记录程序化标记，属「来自现有修改记录」）。
    """
    entities: list[dict[str, Any]] = []
    for n in graph.nodes:
        if n.get("kind") not in ("feature", "entity"):
            continue
        entities.append({
            "id": n["id"],
            "type": n.get("kind"),
            "file": n.get("file"),
            "name": n.get("label"),
            "module": n.get("module"),
        })

    dependencies: list[dict[str, str]] = [
        {"source": e.get("source", ""), "target": e.get("target", "")}
        for e in graph.edges
        if e.get("kind") in ("depends", "calls")
    ]

    if modified_entities is None:
        modified_entities = [
            n["id"] for n in graph.nodes
            if n.get("status") == "modified" and n.get("kind") in ("feature", "entity")
        ]

    return ArchitectureSummary(
        project_name=project_name,
        entities=entities,
        dependencies=dependencies,
        modified_entities=list(modified_entities),
    )


def validate_organization(
    result: ArchitectureOrganization,
    summary: ArchitectureSummary,
    *,
    max_groups: int = 20,
    max_annotations: int = 200,
) -> ArchitectureOrganization | None:
    """对 LLM 产出做真实性 / 边界校验（对应开发方案 §5.1）。

    规则：实体合法、实体不重复归属、关系可验证、修改覆盖、规模限制。任一硬约束
    不满足（如修改实体全部遗漏、无有效模块）返回 ``None`` 触发回退。
    """
    entity_ids = {e["id"] for e in summary.entities}
    module_of = {e["id"]: e.get("module") for e in summary.entities if e.get("module")}
    dep_pairs = {(d["source"], d["target"]) for d in summary.dependencies}
    modified = set(summary.modified_entities)

    # 1. 实体合法性 + 去重（一个实体只归属第一个主要模块）。
    assigned: dict[str, str] = {}
    groups: list[ArchitectureGroup] = []
    for g in result.groups[:max_groups]:
        members: list[str] = []
        for m in g.members:
            if m not in entity_ids:
                continue  # 无效实体 → 丢弃
            if m in assigned:
                continue  # 已归属其它模块 → 丢弃（保留首次归属）
            assigned[m] = g.id
            members.append(m)
        if not members:
            continue  # 空模块 → 丢弃
        g.members = members
        groups.append(g)

    if not groups:
        return None  # 无法形成有效结构 → 回退

    group_by_id = {g.id: g for g in groups}

    def _endpoints(g: ArchitectureGroup) -> set[str]:
        eps = set(g.members)
        eps.update(module_of.get(m) for m in g.members if module_of.get(m))
        return eps

    # 2. 关系合法性：source/target 必须存在，且存在可验证的原始依赖边。
    relationships: list[KeyRelationship] = []
    for r in result.key_relationships:
        sg = group_by_id.get(r.source)
        tg = group_by_id.get(r.target)
        if sg is None or tg is None:
            continue
        if not any(s in _endpoints(sg) and t in _endpoints(tg) for s, t in dep_pairs):
            continue  # 无真实依赖边 → 丢弃
        relationships.append(r)

    # 3. 修改覆盖：本次修改实体不能全部被遗漏。
    if modified and not (modified & set(assigned)):
        return None  # 全部遗漏 → 回退程序原始结构图

    # 4. 注释合法性 + 规模限制。
    annotations = [
        a for a in result.annotations[:max_annotations]
        if a.target in entity_ids
    ]

    return ArchitectureOrganization(
        overview=result.overview,
        groups=groups,
        key_relationships=relationships,
        annotations=annotations,
    )


class ArchitectureOrganizer:
    """调用 LLM 完成结构整理，返回校验后的 ``ArchitectureOrganization`` 或 ``None``。"""

    def __init__(self, client: LLMClient, *, max_tokens: int = 6000) -> None:
        self.client = client
        self.max_tokens = max_tokens

    def generate(self, summary: ArchitectureSummary) -> ArchitectureOrganization | None:
        prompt = self._build_prompt(summary)
        result = self.client.generate_json(
            prompt, ArchitectureOrganization, max_tokens=self.max_tokens
        )
        return validate_organization(result, summary)

    @staticmethod
    def _build_prompt(summary: ArchitectureSummary) -> str:
        template = _PROMPT_PATH.read_text(encoding="utf-8") if _PROMPT_PATH.exists() else _FALLBACK_PROMPT
        data = json.dumps(summary.model_dump(mode="json"), ensure_ascii=False, indent=2)
        return (
            f"{template}\n\n"
            f"## STRUCTURE_SUMMARY（程序提取的结构摘要，JSON）\n```json\n{data}\n```"
        )
