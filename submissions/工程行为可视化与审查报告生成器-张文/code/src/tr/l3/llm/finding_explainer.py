"""Finding Explainer（开发文档 §18，★ P7 三任务之「finding 解释」）。

从 ``AnalysisContext.findings`` 为每条 Finding 生成解释，帮助人工审查者理解：
规则为什么触发、对项目可能意味着什么、需要关注哪些问题。

安全边界（冻结边界 B1 / §18.4）：
- 只解释规则引擎已产出的 Finding，**不判定**缺陷/风险是否存在、不重评严重度；
- 每条解释的 ``evidence_refs`` 只能是该 Finding 自己的证据记录 ID（§18.5 白名单）；
- 生成内容按不可信数据处理：``extra="ignore"`` 容忍多余字段，经 ``Validator`` 清洗。

分批策略（§18.6 成本控制）：按 ``batch_size`` 分批，避免一次发送过多 Finding。
"""

from __future__ import annotations

import json
from pathlib import Path

from tr.l3.llm.client import LLMClient
from tr.l3.llm.validator import Validator
from tr.l3.models.analysis import AnalysisContext
from tr.l3.models.finding import Finding
from tr.l3.models.llm import FindingExplanationResult

from ies.l2.models import utcnow_iso

PROMPT_VERSION = "1"

_PROMPT_PATH = Path(__file__).parent / "prompts" / "finding_explainer.md"

_FALLBACK_PROMPT = (
    "[TASK=findings]\n"
    "你是工程审查发现的解释者，为 TARGET_FINDINGS 中每条 finding 生成解释，"
    "只依据 TARGET_FINDINGS 与 CONTEXT 中的事实，不编造证据、不重评严重度。\n"
    "输出 JSON：{\"explanations\": [{\"finding_id\": \"\", \"summary\": \"\", "
    "\"interpretation\": \"\", \"review_questions\": [], \"evidence_refs\": [], "
    "\"uncertainty\": null}]}"
)


class FindingExplainer:
    """为 AnalysisContext.findings 生成 FindingExplanation 集合（§18）。"""

    def __init__(
        self,
        client: LLMClient,
        *,
        max_tokens: int = 3000,
        batch_size: int = 20,
        model_id: str = "",
        prompt_version: str = PROMPT_VERSION,
    ) -> None:
        self.client = client
        self.max_tokens = max_tokens
        self.batch_size = batch_size
        self.model_id = model_id
        self.prompt_version = prompt_version

    def generate(self, context: AnalysisContext) -> FindingExplanationResult:
        findings = context.findings
        if not findings:
            return FindingExplanationResult()

        validator = Validator(context)
        merged: list = []
        for i in range(0, len(findings), self.batch_size):
            batch = findings[i:i + self.batch_size]
            prompt = self._build_prompt(context, batch)
            result = self.client.generate_json(
                prompt, FindingExplanationResult, max_tokens=self.max_tokens
            )
            merged.extend(result.explanations)

        return validator.validate_findings(
            self._stamp_provenance(FindingExplanationResult(explanations=merged)),
            findings,
        )

    def _stamp_provenance(self, result: FindingExplanationResult) -> FindingExplanationResult:
        ts = utcnow_iso()
        for e in result.explanations:
            e.model_id = self.model_id
            e.prompt_version = self.prompt_version
            e.generated_at = ts
        return result

    @staticmethod
    def _build_prompt(context: AnalysisContext, batch: list[Finding]) -> str:
        template = _PROMPT_PATH.read_text(encoding="utf-8") if _PROMPT_PATH.exists() else _FALLBACK_PROMPT
        target = json.dumps(
            [{
                "finding_id": f.finding_id,
                "rule_id": f.rule_id,
                "domain": f.domain,
                "title": f.title,
                "severity": f.severity,
                "confidence": f.confidence,
                "description": f.description,
                "file_path": f.file_path,
                "symbol_id": f.symbol_id,
                "event_id": f.event_id,
                "evidence_record_ids": [r.record_id for r in f.evidence_refs],
                "recommendation": f.recommendation,
            } for f in batch],
            ensure_ascii=False,
        )
        facts = json.dumps(context.model_dump(mode="json"), ensure_ascii=False, indent=2)
        return (
            f"{template}\n\n"
            f"## TARGET_FINDINGS_BEGIN\n{target}\n## TARGET_FINDINGS_END\n\n"
            f"## CONTEXT（项目事实 JSON）\n```json\n{facts}\n```"
        )
