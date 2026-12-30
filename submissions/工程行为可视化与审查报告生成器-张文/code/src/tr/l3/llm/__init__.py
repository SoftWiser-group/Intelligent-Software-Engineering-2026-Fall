"""LLM Enrichment（开发文档 §16）：独立的「LLM 辅助理解与表达」模块。

两个独立任务（§16.1）：
- **Report Writer**（``report_writer``）：从 ``AnalysisContext`` 生成报告语义文字；
- **Diagram Annotator**（``diagram_annotator``）：为结构图节点生成语义注释。

两者共享同一份 ``AnalysisContext`` 事实输入，但产出互不依赖、独立失败隔离。

安全约束（§16.8）：
- 不把模型供应商名称写死在 Report Writer / Diagram Annotator 中（``provider`` 可插拔）；
- 发送给 LLM 的源代码 / 文档按不可信数据处理，API Key 只经环境变量 / 本地配置注入；
- 原始数据接口只读，不修改 L1/L2。
"""

from tr.l3.llm.architecture_organizer import ArchitectureOrganizer
from tr.l3.llm.cache import LLMCache
from tr.l3.llm.client import LLMClient, LLMError
from tr.l3.llm.config import LLMConfig
from tr.l3.llm.finding_explainer import FindingExplainer
from tr.l3.llm.service import LLMService

__all__ = [
    "LLMConfig",
    "LLMClient",
    "LLMError",
    "LLMCache",
    "LLMService",
    "FindingExplainer",
    "ArchitectureOrganizer",
]
