"""Report Writer（开发文档 §16.3）：从 AnalysisContext 生成报告语义文字。

原则（§16.3）：程序提供事实，LLM 只负责「把事实组织成人类易读的自然语言」，
**不重新计算 / 不修改任何统计数字**；需要引用数字时逐字引用事实里的值。
"""

from __future__ import annotations

import json
from pathlib import Path

from tr.l3.llm.client import LLMClient
from tr.l3.llm.validator import Validator
from tr.l3.models.analysis import AnalysisContext
from tr.l3.models.llm import ReportNarrative

PROMPT_VERSION = "2"

_PROMPT_PATH = Path(__file__).parent / "prompts" / "report_writer.md"

_FALLBACK_PROMPT = (
    "[TASK=report]\n"
    "你是工程行为审查报告的语义文字撰写者，只依据下方事实组织自然语言，"
    "不编造事实、不修改统计数字，每条有证据的文字携带 evidence_refs。\n"
    "输出 JSON：{\"executive_summary\": \"\", \"change_overview\": [], "
    "\"module_summaries\": [], \"risk_explanations\": [], \"test_summary\": \"\", "
    "\"review_points\": [], \"limitations\": []}"
)


class ReportWriter:
    """生成 ReportNarrative（报告语义文字）。"""

    def __init__(self, client: LLMClient, *, max_tokens: int = 4000) -> None:
        self.client = client
        self.max_tokens = max_tokens

    def generate(self, context: AnalysisContext) -> ReportNarrative:
        prompt = self._build_prompt(context)
        narrative = self.client.generate_json(
            prompt, ReportNarrative, max_tokens=self.max_tokens
        )
        return Validator(context).validate_report(narrative)

    @staticmethod
    def _build_prompt(context: AnalysisContext) -> str:
        template = _PROMPT_PATH.read_text(encoding="utf-8") if _PROMPT_PATH.exists() else _FALLBACK_PROMPT
        facts = json.dumps(context.model_dump(mode="json"), ensure_ascii=False, indent=2)
        return f"{template}\n\n## AnalysisContext（事实输入，JSON）\n```json\n{facts}\n```"
