"""IES L2 项目结构理解与行为风险映射层 —— 持久化。

本包实现《开发文档》§5.8 的 V1 数据契约。第一批落地四张结构表
（``projects`` / ``agent_runs`` / ``project_nodes`` / ``project_symbols``），
第二批落地行为事件与修改事实（``behavior_events`` / ``change_records``），
并接入 L1 事件与 Git Diff 的提取。
"""

from ies.l2.behavior import event_to_behavior_event, payload_hash, raw_event_ref
from ies.l2.changes import extract_changes_from_snapshots, parse_unified_diff
from ies.l2.db import L2Database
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
from ies.l2.event_mapper import EventMapper
from ies.l2.impact import (
    HIGH_IMPACT_THRESHOLD,
    REL_IMPACTS,
    REL_INTERFACE_CHANGED,
    ImpactMapper,
    analyze_structural_risks,
    build_symbol_index,
    high_impact_change_ids,
    high_impact_risks,
    map_impacts,
    map_interface_changes,
)
from ies.l2.mapper import ChangeMapper
from ies.l2.models import (
    AgentRun,
    BehaviorEvent,
    ChangeRecord,
    MappingRecord,
    Project,
    ProjectNode,
    ProjectSymbol,
    RiskRecord,
)
from ies.l2.repository import L2Repository, SnapshotPersistResult
from ies.l2.risk import RiskAnalyzer
from ies.l2.semantic import REL_BELONGS_TO, map_semantics
from ies.l2.structure import (
    build_nodes_and_symbols,
    live_snapshot_id,
    node_id_for,
    relative_path_from_node_id,
    run_snapshot_id,
    snapshot_id_from_node_id,
)
from ies.l2.summary import build_run_summary, build_structure_diff

__all__ = [
    "L2Database",
    "L2Repository",
    "SnapshotPersistResult",
    "Project",
    "AgentRun",
    "ProjectNode",
    "ProjectSymbol",
    "BehaviorEvent",
    "ChangeRecord",
    "MappingRecord",
    "RiskRecord",
    "NodeType",
    "SymbolType",
    "SourceChannel",
    "ChangeType",
    "DetectedBy",
    "FactStatus",
    "MappingType",
    "MappingStatus",
    "MappingMethod",
    "RiskSeverity",
    "RiskStatus",
    "RiskCategory",
    "DetectionMethod",
    "ProjectStatus",
    "RunStatus",
    "build_nodes_and_symbols",
    "node_id_for",
    "snapshot_id_from_node_id",
    "relative_path_from_node_id",
    "run_snapshot_id",
    "live_snapshot_id",
    "event_to_behavior_event",
    "payload_hash",
    "raw_event_ref",
    "extract_changes_from_snapshots",
    "parse_unified_diff",
    "ChangeMapper",
    "EventMapper",
    "ImpactMapper",
    "build_symbol_index",
    "map_impacts",
    "map_interface_changes",
    "high_impact_change_ids",
    "high_impact_risks",
    "analyze_structural_risks",
    "REL_IMPACTS",
    "REL_INTERFACE_CHANGED",
    "HIGH_IMPACT_THRESHOLD",
    "RiskAnalyzer",
    "map_semantics",
    "REL_BELONGS_TO",
    "build_run_summary",
    "build_structure_diff",
]
