"""Evidence 数据模型：监督判断所依据的客观材料。

三个监督模块共享同一套证据，不应各自复制。大型证据只存引用与元数据，
实际内容放入 Artifact Store。
"""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from ies.core.enums import EvidenceSourceType, EvidenceType, TrustLevel


class Evidence(BaseModel):
    """统一的证据引用格式。

    证据不仅要保存内容，还要回答「谁提供的、什么时候采集的、描述的是操作
    之前还是之后、有没有被修改、能否证明当前 Finding」。

    - ``source_type`` / ``trust_level``：证据来源与可信等级。可信等级表达
      来源与验证程度，而非「Host 一定可信、Agent 一定不可信」——Host 实际
      运行测试得到的退出码（DIRECT）比 Agent 自称成功（CLAIM）更直接，但
      Host 若只是转述 Agent 的结果（TRANSCRIBED），就不能当作独立验证。
    - ``captured_at``（采集时间）与 ``observed_at``（事实发生时间）必须区分。
    """

    model_config = ConfigDict(extra="forbid")

    evidence_id: str
    evidence_type: EvidenceType
    source: str
    source_type: EvidenceSourceType | None = None
    source_id: str | None = None
    workspace_id: str | None = None
    file_path: str | None = None
    line_start: int | None = None
    line_end: int | None = None
    content_ref: str | None = None
    content_hash: str | None = None
    captured_at: datetime | None = None
    observed_at: datetime
    provenance: str | None = None
    trust_level: TrustLevel | None = None
    related_operation_id: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
