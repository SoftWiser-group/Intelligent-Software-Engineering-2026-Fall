"""Diagram Annotator（开发文档 §16.4）：为结构图节点生成语义注释。

三级分批策略（§16.4）：
- 模块级：全部注释（提供项目/模块语境）；
- 类（feature）/ 方法（entity）级：只注释「本次修改相关」的节点（status=modified），
  避免对未改动代码进行无关推断。

关系推断只作为注释展示，绝不写回图结构（§16.4 / §16.5）。
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from tr.l3.llm.client import LLMClient
from tr.l3.llm.validator import Validator
from tr.l3.models.analysis import AnalysisContext
from tr.l3.models.llm import DiagramAnnotation, DiagramAnnotationResult

PROMPT_VERSION = "1"

_PROMPT_PATH = Path(__file__).parent / "prompts" / "diagram_annotator.md"

_FALLBACK_PROMPT = (
    "[TASK=annotations]\n"
    "你是项目结构图的语义注释者，为 TARGET_NODES 中的每个节点生成一条注释，"
    "只依据 CONTEXT 中的事实，不编造行为。输出 JSON：{\"annotations\": ["
    "{\"node_id\": \"\", \"annotation_type\": \"PROJECT_CONTEXT\", \"responsibility\": \"\", "
    "\"current_state\": \"\", \"change_explanation\": \"\", \"relationship_inference\": \"\", "
    "\"related_node_ids\": [], \"evidence_refs\": [], \"confidence\": 0.9}]}"
)


class DiagramAnnotator:
    """为结构图节点生成 DiagramAnnotation 集合。"""

    def __init__(
        self,
        client: LLMClient,
        *,
        max_tokens: int = 3000,
        batch_size: int = 20,
    ) -> None:
        self.client = client
        self.max_tokens = max_tokens
        self.batch_size = batch_size

    def generate(
        self,
        context: AnalysisContext,
        nodes: list[dict[str, Any]],
        edges: list[dict[str, Any]],
    ) -> DiagramAnnotationResult:
        node_ids = {n["id"] for n in nodes}
        validator = Validator(context, node_ids=node_ids)

        selected = self._select_nodes(nodes)
        merged: list[DiagramAnnotation] = []
        for i in range(0, len(selected), self.batch_size):
            batch = selected[i:i + self.batch_size]
            prompt = self._build_prompt(context, batch)
            result = self.client.generate_json(
                prompt, DiagramAnnotationResult, max_tokens=self.max_tokens
            )
            merged.extend(result.annotations)

        return validator.validate_annotations(DiagramAnnotationResult(annotations=merged))

    @staticmethod
    def _select_nodes(nodes: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """三级分批选择：模块全部 + 修改过的 feature/entity（§16.4）。"""
        selected: list[dict[str, Any]] = []
        for n in nodes:
            if n.get("kind") == "module":
                selected.append(n)
            elif n.get("status") == "modified":
                selected.append(n)
        return selected

    @staticmethod
    def _build_prompt(context: AnalysisContext, batch: list[dict[str, Any]]) -> str:
        template = _PROMPT_PATH.read_text(encoding="utf-8") if _PROMPT_PATH.exists() else _FALLBACK_PROMPT
        target = json.dumps(
            [{
                "id": n["id"],
                "type": n.get("kind"),
                "name": n.get("label"),
                "changed": n.get("status") == "modified",
            } for n in batch],
            ensure_ascii=False,
        )
        facts = json.dumps(context.model_dump(mode="json"), ensure_ascii=False, indent=2)
        return (
            f"{template}\n\n"
            f"## TARGET_NODES_BEGIN\n{target}\n## TARGET_NODES_END\n\n"
            f"## CONTEXT（项目事实 JSON）\n```json\n{facts}\n```"
        )
