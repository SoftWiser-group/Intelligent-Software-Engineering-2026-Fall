"""修改统计模型（开发文档 §7.3）。"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from tr.l3.models.evidence import EvidenceReference
from tr.l3.models.finding import EvidenceRef

# L3 操作类型（§6.2）：IES ChangeType → CREATE / MODIFY / DELETE / UNKNOWN。
OPERATION_CREATE = "CREATE"
OPERATION_MODIFY = "MODIFY"
OPERATION_DELETE = "DELETE"
OPERATION_UNKNOWN = "UNKNOWN"

OPERATIONS = (OPERATION_CREATE, OPERATION_MODIFY, OPERATION_DELETE, OPERATION_UNKNOWN)


class FileChange(BaseModel):
    """单文件的修改汇总。"""

    model_config = ConfigDict(extra="forbid")

    file: str
    added: int = 0
    modified: int = 0
    deleted: int = 0
    renamed: int = 0
    lines_added: int = 0
    lines_deleted: int = 0
    diff: str | None = None       # 原始 unified diff（change_records.metadata.unified_diff，§8.4）


class EntityChange(BaseModel):
    """单条修改实体明细（Change 表格的一行，§8.4）。"""

    model_config = ConfigDict(extra="forbid")

    change_id: str
    file: str
    entity: str | None = None     # 符号 qualified_name；无法定位为 None（不伪造方法级定位）
    operation: str                # CREATE / MODIFY / DELETE / UNKNOWN
    lines_added: int = 0
    lines_deleted: int = 0
    evidence_refs: list[EvidenceReference] = Field(default_factory=list)


class ChangeStatistics(BaseModel):
    """修改统计（§7.3）。"""

    model_config = ConfigDict(extra="forbid")

    by_operation: dict[str, int] = Field(default_factory=dict)
    by_module: dict[str, int] = Field(default_factory=dict)
    by_file: list[FileChange] = Field(default_factory=list)
    entity_changes: list[EntityChange] = Field(default_factory=list)


class ChangeEntry(BaseModel):
    """v3 单条修改记录（§15 ``changes``）：由 change_records + mapping_records 预处理。

    证据引用统一为 :class:`EvidenceRef`（§7.2）；``entity`` 为 PHYSICAL 关联命中的
    符号 qualified_name，无法定位时为 None（不伪造方法级定位）。
    """

    model_config = ConfigDict(extra="forbid")

    change_id: str
    file: str
    operation: str                    # CREATE / MODIFY / DELETE / UNKNOWN（§6.2）
    entity: str | None = None
    lines_added: int = 0
    lines_deleted: int = 0
    evidence_refs: list[EvidenceRef] = Field(default_factory=list)
