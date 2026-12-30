"""统一 Finding 数据协议（开发文档 §7，★ P1 冻结）。

v3 核心数据模型：静态缺陷、Agent 行为、验证缺口三类检测结果统一为同一个
:class:`Finding`（``domain`` 区分来源），证据引用统一为 :class:`EvidenceRef`。
本模块只定义数据契约，检测 / 聚合 / 去重见 P3–P6。

冻结边界（§7）：
- 三类领域**不合并**成一个不透明的风险类别（§7.1）；
- ``severity``（影响程度）与 ``confidence``（证据支持度）分开（§7.2）；
- ``finding_id`` 用稳定哈希而非随机 UUID（§7.4）；
- ``evidence_refs`` 引用原始记录 ID，不复制原始记录全文（§7.3）。
"""

from __future__ import annotations

import hashlib
from typing import Iterable, Literal

from pydantic import BaseModel, ConfigDict, Field

# --- 受控词表（§7.1 / §7.2） ---

FindingDomain = Literal["STATIC_DEFECT", "AGENT_BEHAVIOR", "VERIFICATION_GAP"]
FindingSeverity = Literal["INFO", "LOW", "MEDIUM", "HIGH", "CRITICAL"]
FindingStatus = Literal[
    "INTRODUCED", "EXISTING", "RESOLVED", "PERSISTENT", "UNKNOWN", "OPEN",
]
EvidenceSourceType = Literal[
    "L2_EVENT", "L2_CHANGE", "L2_MAPPING",
    "L2_RISK", "PROJECT_NODE", "PROJECT_SYMBOL",
    "SOURCE_LOCATION", "TEST_RESULT",
]


class EvidenceRef(BaseModel):
    """指向一条原始证据的引用（§7.2）。

    ``record_id`` 是 L2 八表 / 结构 / 源码位置的原始 ID；``table_name`` /
    ``file_path`` / 行号用于溯源展示；``trust_level`` 沿用 L2 原始语义
    （DIRECT / DERIVED / TRANSCRIBED / CLAIM，§7.3）。
    """

    model_config = ConfigDict(extra="forbid")

    source_type: EvidenceSourceType
    record_id: str
    table_name: str | None = None
    file_path: str | None = None
    start_line: int | None = None
    end_line: int | None = None
    trust_level: str | None = None


class Finding(BaseModel):
    """统一审查发现（§7.2）。

    ``domain`` 区分三类来源；``status`` 六态（判定需同时扫描 Base 与 Final，
    §8.5）；``severity`` 与 ``confidence`` 语义分离。已命中的 Finding 至少
    有一个 ``evidence_refs``（§7.3）。
    """

    model_config = ConfigDict(extra="forbid")

    finding_id: str
    rule_id: str

    domain: FindingDomain
    category: str

    title: str
    description: str
    severity: FindingSeverity
    confidence: float = Field(ge=0, le=1)

    status: FindingStatus = "OPEN"

    detector: str
    detection_method: str

    file_path: str | None = None
    symbol_id: str | None = None
    event_id: str | None = None

    evidence_refs: list[EvidenceRef] = Field(default_factory=list)
    related_finding_ids: list[str] = Field(default_factory=list)

    inference_note: str | None = None
    recommendation: str | None = None


def build_finding_id(
    scope: str,
    rule_id: str,
    target: str,
    evidence_ids: Iterable[str] = (),
) -> str:
    """稳定 Finding ID（§7.4）：对 (范围, 规则, 目标, 证据集) 做 SHA-256。

    ``scope`` 为 ``run_id`` 或 ``snapshot_id``；``target`` 为归一化后的目标
    （文件路径 / 符号 / 事件）；``evidence_ids`` 排序去重后参与哈希，保证重复
    生成报告时同一问题得到同一 ID。目标归一化（大小写 / 路径规整）由调用方在
    P6 完成，此处只做稳定拼接。
    """
    evidence_key = ",".join(sorted(set(evidence_ids)))
    payload = "\n".join((scope, rule_id, target, evidence_key))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()
