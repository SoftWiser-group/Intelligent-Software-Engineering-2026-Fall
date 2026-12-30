"""Artifact 数据模型：监督模块产出的结构化分析产物描述。

M1 Code Understanding 的产物（项目结构、依赖图、调用图等）通过
AnalysisArtifact 描述；实际内容放入 Artifact Store，此处只存引用与来源。
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from ies.core.enums import ArtifactType


class AnalysisArtifact(BaseModel):
    """结构化分析产物描述。"""

    model_config = ConfigDict(extra="forbid")

    artifact_id: str
    run_id: str
    artifact_type: ArtifactType
    source_evidence_ids: list[str] = Field(default_factory=list)
    content_ref: str
    generated_at: datetime
