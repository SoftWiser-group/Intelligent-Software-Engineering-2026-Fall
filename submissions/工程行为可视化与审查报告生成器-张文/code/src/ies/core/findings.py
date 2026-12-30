"""Finding 数据模型：两个监督模块共同使用的审核发现格式。

Finding 是「问题判断」，Decision 是「处理决定」——两者分离（见 decisions.py）。
"""

from pydantic import BaseModel, ConfigDict, Field

from ies.core.enums import Action, FindingStatus, Module, Severity


class Finding(BaseModel):
    """统一的审核发现。

    ``category`` 为开放的字符串（如 ``OVER_SCOPE_ACTION``），允许扩展；
    ``module`` / ``severity`` / ``recommendation`` / ``status`` 为封闭枚举。
    """

    model_config = ConfigDict(extra="forbid")

    finding_id: str
    run_id: str
    module: Module
    category: str
    severity: Severity
    title: str
    description: str
    evidence_refs: list[str] = Field(default_factory=list)
    confidence: float = Field(ge=0.0, le=1.0)
    recommendation: Action
    status: FindingStatus = FindingStatus.OPEN
