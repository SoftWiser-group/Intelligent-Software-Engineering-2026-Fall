"""L2 持久化实体模型（第一批：结构层）。

字段命名尽量贴近 §5.8 表字段；JSON 列（``*_json``）在模型里用 ``dict`` 表示，
序列化/反序列化由仓储层负责。时间戳统一用 ISO 8601 字符串，与 SQLite TEXT
列对齐（SQLite 无原生时间类型）。
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from ies.l2.enums import (
    ChangeType,
    DetectedBy,
    DetectionMethod,
    FactStatus,
    MappingMethod,
    MappingStatus,
    MappingType,
    NodeType,
    ProjectStatus,
    RiskCategory,
    RiskSeverity,
    RiskStatus,
    RunStatus,
    SourceChannel,
    SymbolType,
)


def utcnow_iso() -> str:
    """当前 UTC 时间的 ISO 8601 字符串。"""
    return datetime.now(timezone.utc).isoformat()


class Project(BaseModel):
    """项目基本信息（``projects`` 表）。"""

    model_config = ConfigDict(extra="forbid")

    project_id: str
    name: str
    workspace_root: str
    repository_uri: str | None = None
    default_branch: str | None = None
    current_snapshot_id: str | None = None
    baseline_snapshot_id: str | None = None
    created_at: str = Field(default_factory=utcnow_iso)
    updated_at: str = Field(default_factory=utcnow_iso)
    status: ProjectStatus = ProjectStatus.ACTIVE
    metadata: dict[str, Any] | None = None


class AgentRun(BaseModel):
    """一次 Agent 执行任务（``agent_runs`` 表）。"""

    model_config = ConfigDict(extra="forbid")

    run_id: str
    project_id: str
    agent_name: str
    adapter_type: str
    agent_type: str | None = None
    adapter_version: str | None = None
    external_run_id: str | None = None
    session_id: str | None = None
    base_snapshot_id: str | None = None
    final_snapshot_id: str | None = None
    started_at: str = Field(default_factory=utcnow_iso)
    ended_at: str | None = None
    status: RunStatus = RunStatus.RUNNING
    capabilities: dict[str, Any] | None = None
    metadata: dict[str, Any] | None = None


class ProjectNode(BaseModel):
    """项目结构节点（``project_nodes`` 表）。"""

    model_config = ConfigDict(extra="forbid")

    node_id: str
    project_id: str
    snapshot_id: str
    node_type: NodeType
    name: str
    relative_path: str
    parent_node_id: str | None = None
    language: str | None = None
    content_hash: str | None = None
    parser_status: str | None = None
    is_deleted: bool = False
    metadata: dict[str, Any] | None = None
    created_at: str = Field(default_factory=utcnow_iso)
    updated_at: str = Field(default_factory=utcnow_iso)


class ProjectSymbol(BaseModel):
    """代码符号（``project_symbols`` 表）。"""

    model_config = ConfigDict(extra="forbid")

    symbol_id: str
    project_id: str
    snapshot_id: str
    file_node_id: str
    symbol_type: SymbolType
    name: str
    qualified_name: str
    parent_symbol_id: str | None = None
    signature: str | None = None
    start_line: int | None = None
    end_line: int | None = None
    start_column: int | None = None
    end_column: int | None = None
    content_hash: str | None = None
    parser_name: str | None = None
    is_deleted: bool = False
    metadata: dict[str, Any] | None = None


class BehaviorEvent(BaseModel):
    """标准化行为事件（``behavior_events`` 表）。

    对 L1 Event 做字段搬运 + 轻量索引（``target_path`` / ``command`` /
    ``exit_code``），原始 payload 存 ``payload``（落库为 ``payload_json``），
    不复制整份原始证据——L1 原始事件仍由 Evidence Manager 独立保存，
    ``raw_event_ref`` 只存引用。
    """

    model_config = ConfigDict(extra="forbid")

    event_id: str
    project_id: str
    run_id: str
    external_event_id: str | None = None
    parent_event_id: str | None = None
    operation_id: str | None = None
    event_type: str
    source_channel: SourceChannel
    actor: str | None = None
    target_path: str | None = None
    command: str | None = None
    exit_code: int | None = None
    occurred_at: str
    observed_at: str
    sequence_no: int | None = None
    raw_event_ref: str
    payload_hash: str | None = None
    trust_level: str | None = None
    payload: dict[str, Any] | None = None


class ChangeRecord(BaseModel):
    """文件修改事实（``change_records`` 表）。

    ``before_hash`` / ``after_hash`` 是修改前后内容哈希，``diff_hash`` 是原始
    diff 文本哈希；``detected_by`` 记录这条事实由哪个通道观察到，``fact_status``
    区分「已确认」与「待核实」。
    """

    model_config = ConfigDict(extra="forbid")

    change_id: str
    project_id: str
    run_id: str
    node_id: str
    event_id: str | None = None
    change_type: ChangeType
    before_hash: str | None = None
    after_hash: str | None = None
    diff_ref: str | None = None
    diff_hash: str | None = None
    lines_added: int = 0
    lines_deleted: int = 0
    detected_by: DetectedBy
    observed_at: str
    fact_status: FactStatus = FactStatus.CONFIRMED
    metadata: dict[str, Any] | None = None


class MappingRecord(BaseModel):
    """行为 / 修改与工程对象之间的关联（``mapping_records`` 表）。

    一条关联**必须且只能**有一个来源对象、一个目标对象（DDL CHECK 约束兜底）：
    来源是行为事件 / 修改记录 / 工程符号之一，目标是项目节点 / 工程符号之一。
    本模型不做该约束校验，由数据库层保证；写前非法值会因 CHECK 失败被拒绝。
    """

    # ``model_version`` 以 ``model_`` 开头，触发 pydantic v2 的保护命名空间告警；
    # 此处无同名方法冲突，显式关闭该保护。
    model_config = ConfigDict(extra="forbid", protected_namespaces=())

    mapping_id: str
    project_id: str
    source_event_id: str | None = None
    source_change_id: str | None = None
    source_symbol_id: str | None = None
    target_node_id: str | None = None
    target_symbol_id: str | None = None
    mapping_type: MappingType
    relation_type: str
    mapping_status: MappingStatus
    confidence: float | None = None
    method: MappingMethod
    rationale: str | None = None
    evidence_refs: list[str] | None = None
    model_version: str | None = None
    created_at: str = Field(default_factory=utcnow_iso)


class RiskRecord(BaseModel):
    """风险记录（``risk_records`` 表）。

    ``severity`` 用 §5.6 的 R1–R4（区别于 core ``Severity`` 的 INFO…CRITICAL），
    ``status`` 用 SUSPECTED / CONFIRMED / UNRESOLVED / REJECTED。风险可关联
    run / change / node / symbol，也允许暂无明确定位。``dedup_key`` 用于避免
    同一风险重复生成；``evidence_refs`` 指向支撑结论的证据（可回溯的事实锚点）。
    """

    model_config = ConfigDict(extra="forbid")

    risk_id: str
    project_id: str
    run_id: str | None = None
    change_id: str | None = None
    node_id: str | None = None
    symbol_id: str | None = None
    risk_category: RiskCategory
    severity: RiskSeverity
    status: RiskStatus = RiskStatus.SUSPECTED
    title: str
    description: str
    detection_method: DetectionMethod = DetectionMethod.RULE
    rule_id: str | None = None
    confidence: float | None = None
    evidence_refs: list[str] = Field(default_factory=list)
    first_seen_at: str
    last_seen_at: str
    resolved_at: str | None = None
    review_note: str | None = None
    dedup_key: str | None = None
    metadata: dict[str, Any] | None = None
