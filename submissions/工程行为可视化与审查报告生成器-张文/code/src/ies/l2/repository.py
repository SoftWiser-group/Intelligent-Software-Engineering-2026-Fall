"""L2 仓储层（第一批：结构持久化）。

在 :class:`L2Database` 之上提供项目/Run 的写入与查询，以及把工作区快照
持久化为版本化结构（节点 + 符号）。JSON 列在模型里用 ``dict`` 表示，此处
负责与 ``*_json`` 列的序列化；时间戳统一 ISO 字符串。
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from ies.core.events import Event
from ies.l2.behavior import event_to_behavior_event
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
from ies.l2.models import (
    AgentRun,
    BehaviorEvent,
    ChangeRecord,
    MappingRecord,
    Project,
    ProjectNode,
    ProjectSymbol,
    RiskRecord,
    utcnow_iso,
)
from ies.l2.structure import build_nodes_and_symbols
from ies.modules.project_understanding.snapshot import WorkspaceSnapshot


def _json_dump(value: Any) -> str | None:
    return json.dumps(value, ensure_ascii=False) if value is not None else None


def _json_load(text: str | None) -> Any:
    return json.loads(text) if text else None


_NODE_INSERT = (
    "INSERT INTO project_nodes "
    "(node_id, project_id, snapshot_id, parent_node_id, node_type, name, "
    " relative_path, language, content_hash, parser_status, is_deleted, "
    " metadata_json, created_at, updated_at) "
    "VALUES (:node_id, :project_id, :snapshot_id, :parent_node_id, "
    " :node_type, :name, :relative_path, :language, :content_hash, "
    " :parser_status, :is_deleted, :metadata_json, :created_at, :updated_at)"
)

_SYMBOL_INSERT = (
    "INSERT INTO project_symbols "
    "(symbol_id, project_id, snapshot_id, file_node_id, parent_symbol_id, "
    " symbol_type, name, qualified_name, signature, start_line, end_line, "
    " start_column, end_column, content_hash, parser_name, is_deleted, "
    " metadata_json) "
    "VALUES (:symbol_id, :project_id, :snapshot_id, :file_node_id, "
    " :parent_symbol_id, :symbol_type, :name, :qualified_name, :signature, "
    " :start_line, :end_line, :start_column, :end_column, :content_hash, "
    " :parser_name, :is_deleted, :metadata_json)"
)


def _insert_snapshot_rows(conn, nodes: list[ProjectNode],
                          symbols: list[ProjectSymbol]) -> None:
    """在调用方已开启的事务内批量写节点 + 符号（单事务全写或全回滚）。"""
    conn.executemany(_NODE_INSERT, [_node_row(n) for n in nodes])
    conn.executemany(_SYMBOL_INSERT, [_symbol_row(s) for s in symbols])


# --- 写入行（模型 -> 列字典） ---

def _project_row(p: Project) -> dict[str, Any]:
    return {
        "project_id": p.project_id,
        "name": p.name,
        "workspace_root": p.workspace_root,
        "repository_uri": p.repository_uri,
        "default_branch": p.default_branch,
        "current_snapshot_id": p.current_snapshot_id,
        "baseline_snapshot_id": p.baseline_snapshot_id,
        "created_at": p.created_at,
        "updated_at": p.updated_at,
        "status": p.status.value,
        "metadata_json": _json_dump(p.metadata),
    }


def _run_row(r: AgentRun) -> dict[str, Any]:
    return {
        "run_id": r.run_id,
        "project_id": r.project_id,
        "agent_name": r.agent_name,
        "agent_type": r.agent_type,
        "adapter_type": r.adapter_type,
        "adapter_version": r.adapter_version,
        "external_run_id": r.external_run_id,
        "session_id": r.session_id,
        "base_snapshot_id": r.base_snapshot_id,
        "final_snapshot_id": r.final_snapshot_id,
        "started_at": r.started_at,
        "ended_at": r.ended_at,
        "status": r.status.value,
        "capabilities_json": _json_dump(r.capabilities),
        "metadata_json": _json_dump(r.metadata),
    }


def _node_row(n: ProjectNode) -> dict[str, Any]:
    return {
        "node_id": n.node_id,
        "project_id": n.project_id,
        "snapshot_id": n.snapshot_id,
        "parent_node_id": n.parent_node_id,
        "node_type": n.node_type.value,
        "name": n.name,
        "relative_path": n.relative_path,
        "language": n.language,
        "content_hash": n.content_hash,
        "parser_status": n.parser_status,
        "is_deleted": 1 if n.is_deleted else 0,
        "metadata_json": _json_dump(n.metadata),
        "created_at": n.created_at,
        "updated_at": n.updated_at,
    }


def _symbol_row(s: ProjectSymbol) -> dict[str, Any]:
    return {
        "symbol_id": s.symbol_id,
        "project_id": s.project_id,
        "snapshot_id": s.snapshot_id,
        "file_node_id": s.file_node_id,
        "parent_symbol_id": s.parent_symbol_id,
        "symbol_type": s.symbol_type.value,
        "name": s.name,
        "qualified_name": s.qualified_name,
        "signature": s.signature,
        "start_line": s.start_line,
        "end_line": s.end_line,
        "start_column": s.start_column,
        "end_column": s.end_column,
        "content_hash": s.content_hash,
        "parser_name": s.parser_name,
        "is_deleted": 1 if s.is_deleted else 0,
        "metadata_json": _json_dump(s.metadata),
    }


# --- 读出（列字典 -> 模型） ---

def _project_from(row: Any) -> Project:
    return Project(
        project_id=row["project_id"],
        name=row["name"],
        workspace_root=row["workspace_root"],
        repository_uri=row["repository_uri"],
        default_branch=row["default_branch"],
        current_snapshot_id=row["current_snapshot_id"],
        baseline_snapshot_id=row["baseline_snapshot_id"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
        status=ProjectStatus(row["status"]),
        metadata=_json_load(row["metadata_json"]),
    )


def _run_from(row: Any) -> AgentRun:
    return AgentRun(
        run_id=row["run_id"],
        project_id=row["project_id"],
        agent_name=row["agent_name"],
        agent_type=row["agent_type"],
        adapter_type=row["adapter_type"],
        adapter_version=row["adapter_version"],
        external_run_id=row["external_run_id"],
        session_id=row["session_id"],
        base_snapshot_id=row["base_snapshot_id"],
        final_snapshot_id=row["final_snapshot_id"],
        started_at=row["started_at"],
        ended_at=row["ended_at"],
        status=RunStatus(row["status"]),
        capabilities=_json_load(row["capabilities_json"]),
        metadata=_json_load(row["metadata_json"]),
    )


def _node_from(row: Any) -> ProjectNode:
    return ProjectNode(
        node_id=row["node_id"],
        project_id=row["project_id"],
        snapshot_id=row["snapshot_id"],
        parent_node_id=row["parent_node_id"],
        node_type=NodeType(row["node_type"]),
        name=row["name"],
        relative_path=row["relative_path"],
        language=row["language"],
        content_hash=row["content_hash"],
        parser_status=row["parser_status"],
        is_deleted=bool(row["is_deleted"]),
        metadata=_json_load(row["metadata_json"]),
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


def _symbol_from(row: Any) -> ProjectSymbol:
    return ProjectSymbol(
        symbol_id=row["symbol_id"],
        project_id=row["project_id"],
        snapshot_id=row["snapshot_id"],
        file_node_id=row["file_node_id"],
        parent_symbol_id=row["parent_symbol_id"],
        symbol_type=SymbolType(row["symbol_type"]),
        name=row["name"],
        qualified_name=row["qualified_name"],
        signature=row["signature"],
        start_line=row["start_line"],
        end_line=row["end_line"],
        start_column=row["start_column"],
        end_column=row["end_column"],
        content_hash=row["content_hash"],
        parser_name=row["parser_name"],
        is_deleted=bool(row["is_deleted"]),
        metadata=_json_load(row["metadata_json"]),
    )


def _behavior_event_row(be: BehaviorEvent) -> dict[str, Any]:
    return {
        "event_id": be.event_id,
        "project_id": be.project_id,
        "run_id": be.run_id,
        "external_event_id": be.external_event_id,
        "parent_event_id": be.parent_event_id,
        "operation_id": be.operation_id,
        "event_type": be.event_type,
        "source_channel": be.source_channel.value,
        "actor": be.actor,
        "target_path": be.target_path,
        "command": be.command,
        "exit_code": be.exit_code,
        "occurred_at": be.occurred_at,
        "observed_at": be.observed_at,
        "sequence_no": be.sequence_no,
        "raw_event_ref": be.raw_event_ref,
        "payload_hash": be.payload_hash,
        "trust_level": be.trust_level,
        "payload_json": _json_dump(be.payload),
    }


def _change_record_row(c: ChangeRecord) -> dict[str, Any]:
    return {
        "change_id": c.change_id,
        "project_id": c.project_id,
        "run_id": c.run_id,
        "node_id": c.node_id,
        "event_id": c.event_id,
        "change_type": c.change_type.value,
        "before_hash": c.before_hash,
        "after_hash": c.after_hash,
        "diff_ref": c.diff_ref,
        "diff_hash": c.diff_hash,
        "lines_added": c.lines_added,
        "lines_deleted": c.lines_deleted,
        "detected_by": c.detected_by.value,
        "observed_at": c.observed_at,
        "fact_status": c.fact_status.value,
        "metadata_json": _json_dump(c.metadata),
    }


def _behavior_event_from(row: Any) -> BehaviorEvent:
    return BehaviorEvent(
        event_id=row["event_id"],
        project_id=row["project_id"],
        run_id=row["run_id"],
        external_event_id=row["external_event_id"],
        parent_event_id=row["parent_event_id"],
        operation_id=row["operation_id"],
        event_type=row["event_type"],
        source_channel=SourceChannel(row["source_channel"]),
        actor=row["actor"],
        target_path=row["target_path"],
        command=row["command"],
        exit_code=row["exit_code"],
        occurred_at=row["occurred_at"],
        observed_at=row["observed_at"],
        sequence_no=row["sequence_no"],
        raw_event_ref=row["raw_event_ref"],
        payload_hash=row["payload_hash"],
        trust_level=row["trust_level"],
        payload=_json_load(row["payload_json"]),
    )


def _change_record_from(row: Any) -> ChangeRecord:
    return ChangeRecord(
        change_id=row["change_id"],
        project_id=row["project_id"],
        run_id=row["run_id"],
        node_id=row["node_id"],
        event_id=row["event_id"],
        change_type=ChangeType(row["change_type"]),
        before_hash=row["before_hash"],
        after_hash=row["after_hash"],
        diff_ref=row["diff_ref"],
        diff_hash=row["diff_hash"],
        lines_added=row["lines_added"],
        lines_deleted=row["lines_deleted"],
        detected_by=DetectedBy(row["detected_by"]),
        observed_at=row["observed_at"],
        fact_status=FactStatus(row["fact_status"]),
        metadata=_json_load(row["metadata_json"]),
    )


def _mapping_row(m: MappingRecord) -> dict[str, Any]:
    return {
        "mapping_id": m.mapping_id,
        "project_id": m.project_id,
        "source_event_id": m.source_event_id,
        "source_change_id": m.source_change_id,
        "source_symbol_id": m.source_symbol_id,
        "target_node_id": m.target_node_id,
        "target_symbol_id": m.target_symbol_id,
        "mapping_type": m.mapping_type.value,
        "relation_type": m.relation_type,
        "mapping_status": m.mapping_status.value,
        "confidence": m.confidence,
        "method": m.method.value,
        "rationale": m.rationale,
        "evidence_refs_json": _json_dump(m.evidence_refs),
        "model_version": m.model_version,
        "created_at": m.created_at,
    }


def _mapping_from(row: Any) -> MappingRecord:
    return MappingRecord(
        mapping_id=row["mapping_id"],
        project_id=row["project_id"],
        source_event_id=row["source_event_id"],
        source_change_id=row["source_change_id"],
        source_symbol_id=row["source_symbol_id"],
        target_node_id=row["target_node_id"],
        target_symbol_id=row["target_symbol_id"],
        mapping_type=MappingType(row["mapping_type"]),
        relation_type=row["relation_type"],
        mapping_status=MappingStatus(row["mapping_status"]),
        confidence=row["confidence"],
        method=MappingMethod(row["method"]),
        rationale=row["rationale"],
        evidence_refs=_json_load(row["evidence_refs_json"]),
        model_version=row["model_version"],
        created_at=row["created_at"],
    )


def _risk_row(r: RiskRecord) -> dict[str, Any]:
    return {
        "risk_id": r.risk_id,
        "project_id": r.project_id,
        "run_id": r.run_id,
        "change_id": r.change_id,
        "node_id": r.node_id,
        "symbol_id": r.symbol_id,
        "risk_category": r.risk_category.value,
        "severity": r.severity.value,
        "status": r.status.value,
        "title": r.title,
        "description": r.description,
        "detection_method": r.detection_method.value,
        "rule_id": r.rule_id,
        "confidence": r.confidence,
        "evidence_refs_json": _json_dump(r.evidence_refs),
        "first_seen_at": r.first_seen_at,
        "last_seen_at": r.last_seen_at,
        "resolved_at": r.resolved_at,
        "review_note": r.review_note,
        "dedup_key": r.dedup_key,
        "metadata_json": _json_dump(r.metadata),
    }


def _risk_from(row: Any) -> RiskRecord:
    return RiskRecord(
        risk_id=row["risk_id"],
        project_id=row["project_id"],
        run_id=row["run_id"],
        change_id=row["change_id"],
        node_id=row["node_id"],
        symbol_id=row["symbol_id"],
        risk_category=RiskCategory(row["risk_category"]),
        severity=RiskSeverity(row["severity"]),
        status=RiskStatus(row["status"]),
        title=row["title"],
        description=row["description"],
        detection_method=DetectionMethod(row["detection_method"]),
        rule_id=row["rule_id"],
        confidence=row["confidence"],
        evidence_refs=_json_load(row["evidence_refs_json"]),
        first_seen_at=row["first_seen_at"],
        last_seen_at=row["last_seen_at"],
        resolved_at=row["resolved_at"],
        review_note=row["review_note"],
        dedup_key=row["dedup_key"],
        metadata=_json_load(row["metadata_json"]),
    )


@dataclass
class SnapshotPersistResult:
    """一次结构快照落库的统计。"""

    node_count: int
    symbol_count: int


class L2Repository:
    """L2 仓储：项目 / Run / 结构快照的读写。"""

    def __init__(self, db: L2Database) -> None:
        self.db = db

    @property
    def conn(self):
        return self.db.connect()

    # --- 项目 ---

    def create_project(self, project: Project) -> None:
        self.conn.execute(
            "INSERT INTO projects "
            "(project_id, name, workspace_root, repository_uri, default_branch, "
            " current_snapshot_id, baseline_snapshot_id, created_at, updated_at, "
            " status, metadata_json) "
            "VALUES (:project_id, :name, :workspace_root, :repository_uri, "
            " :default_branch, :current_snapshot_id, :baseline_snapshot_id, "
            " :created_at, :updated_at, :status, :metadata_json)",
            _project_row(project),
        )
        self.conn.commit()

    def get_project(self, project_id: str) -> Project | None:
        row = self.conn.execute(
            "SELECT * FROM projects WHERE project_id = ?", (project_id,)
        ).fetchone()
        return _project_from(row) if row else None

    def list_projects(self) -> list[Project]:
        rows = self.conn.execute("SELECT * FROM projects ORDER BY project_id").fetchall()
        return [_project_from(r) for r in rows]

    def set_current_snapshot(self, project_id: str, snapshot_id: str) -> None:
        """更新项目的当前快照指针（不覆盖历史结构，只动指针与 updated_at）。"""
        self.conn.execute(
            "UPDATE projects SET current_snapshot_id = ?, updated_at = ? "
            "WHERE project_id = ?",
            (snapshot_id, utcnow_iso(), project_id),
        )
        self.conn.commit()

    def set_baseline_snapshot(self, project_id: str, snapshot_id: str) -> None:
        """设置项目初始基线快照指针（§5.14，长期不变）。

        仅在 ``baseline_snapshot_id`` 尚为空时写入（幂等，首次接入即锁定基线），
        后续 Run / 刷新推进的是 ``current_snapshot_id``，不再改基线。
        """
        self.conn.execute(
            "UPDATE projects SET baseline_snapshot_id = ?, updated_at = ? "
            "WHERE project_id = ? AND baseline_snapshot_id IS NULL",
            (snapshot_id, utcnow_iso(), project_id),
        )
        self.conn.commit()

    # --- Agent Run ---

    def create_run(self, run: AgentRun) -> None:
        self.conn.execute(
            "INSERT INTO agent_runs "
            "(run_id, project_id, agent_name, agent_type, adapter_type, "
            " adapter_version, external_run_id, session_id, base_snapshot_id, "
            " final_snapshot_id, started_at, ended_at, status, capabilities_json, "
            " metadata_json) "
            "VALUES (:run_id, :project_id, :agent_name, :agent_type, :adapter_type, "
            " :adapter_version, :external_run_id, :session_id, :base_snapshot_id, "
            " :final_snapshot_id, :started_at, :ended_at, :status, :capabilities_json, "
            " :metadata_json)",
            _run_row(run),
        )
        self.conn.commit()

    def get_run(self, run_id: str) -> AgentRun | None:
        row = self.conn.execute(
            "SELECT * FROM agent_runs WHERE run_id = ?", (run_id,)
        ).fetchone()
        return _run_from(row) if row else None

    def list_runs(self, project_id: str | None = None) -> list[AgentRun]:
        """列出 Run；可选按 ``project_id`` 过滤（§10.5 ``GET /api/runs``）。"""
        if project_id is not None:
            rows = self.conn.execute(
                "SELECT * FROM agent_runs WHERE project_id = ? "
                "ORDER BY started_at DESC", (project_id,),
            ).fetchall()
        else:
            rows = self.conn.execute(
                "SELECT * FROM agent_runs ORDER BY started_at DESC"
            ).fetchall()
        return [_run_from(r) for r in rows]

    def update_run_status(
        self,
        run_id: str,
        *,
        status: RunStatus,
        ended_at: str | None = None,
        final_snapshot_id: str | None = None,
        session_path: str | None = None,
    ) -> None:
        """更新 Run 终态（实时采集模式收尾：RUNNING → COMPLETED/FAILED/INTERRUPTED）。

        ``ended_at`` / ``final_snapshot_id`` / ``session_path`` 在结束时才知道，
        故以关键字入参，允许仅更新状态。``session_path`` 只作为旁证元数据写入
        ``metadata.self_report``（session.jsonl 不进入行为事实），不改动
        ``started_at`` 与其它已有 metadata。
        """
        if session_path is not None:
            row = self.conn.execute(
                "SELECT metadata_json FROM agent_runs WHERE run_id = ?",
                (run_id,),
            ).fetchone()
            metadata = _json_load(row["metadata_json"]) if row else None
            if not isinstance(metadata, dict):
                metadata = {}
            metadata.setdefault("self_report", {})["session_jsonl"] = session_path
            self.conn.execute(
                "UPDATE agent_runs SET metadata_json = ? WHERE run_id = ?",
                (_json_dump(metadata), run_id),
            )
        self.conn.execute(
            "UPDATE agent_runs SET status = ?, ended_at = ?, final_snapshot_id = ? "
            "WHERE run_id = ?",
            (status.value, ended_at, final_snapshot_id, run_id),
        )
        self.conn.commit()

    def save_run_summary(self, run_id: str, summary: dict) -> None:
        """把 Run Summary 存入 ``agent_runs.metadata_json["summary"]``（§10.21.5）。

        不新增表（维持八表约束），汇总作为 Run 的元数据附带；覆盖式写入，
        重复生成不产生重复汇总（§10.21.11）。
        """
        row = self.conn.execute(
            "SELECT metadata_json FROM agent_runs WHERE run_id = ?", (run_id,)
        ).fetchone()
        metadata = _json_load(row["metadata_json"]) if row else None
        if not isinstance(metadata, dict):
            metadata = {}
        metadata["summary"] = summary
        self.conn.execute(
            "UPDATE agent_runs SET metadata_json = ? WHERE run_id = ?",
            (_json_dump(metadata), run_id),
        )
        self.conn.commit()

    def get_run_summary(self, run_id: str) -> dict | None:
        """读回已保存的 Run Summary（未生成返回 None）。"""
        row = self.conn.execute(
            "SELECT metadata_json FROM agent_runs WHERE run_id = ?", (run_id,)
        ).fetchone()
        metadata = _json_load(row["metadata_json"]) if row else None
        if isinstance(metadata, dict):
            summary = metadata.get("summary")
            if isinstance(summary, dict):
                return summary
        return None

    # --- 结构快照 ---

    def persist_snapshot(
        self,
        project_id: str,
        snapshot_id: str,
        workspace: WorkspaceSnapshot,
        root_name: str = "",
        cache: Any | None = None,
    ) -> SnapshotPersistResult:
        """把一次工作区快照落库为版本化结构。

        同一 ``snapshot_id`` 只允许写一次（历史结构不被覆盖）；重复写会抛
        :class:`ValueError`。``cache`` 为可选解析缓存（§5.13.4 Hash 缓存），
        命中时复用未变文件的 AST 解析结果。
        """
        nodes, symbols = build_nodes_and_symbols(
            project_id, snapshot_id, workspace, root_name, cache=cache)
        conn = self.conn
        exists = conn.execute(
            "SELECT 1 FROM project_nodes WHERE project_id = ? AND snapshot_id = ? "
            "LIMIT 1", (project_id, snapshot_id),
        ).fetchone()
        if exists:
            raise ValueError(
                f"snapshot already exists: project={project_id} snapshot={snapshot_id}")
        with conn:  # 单事务：全写或全回滚
            _insert_snapshot_rows(conn, nodes, symbols)
        return SnapshotPersistResult(node_count=len(nodes), symbol_count=len(symbols))

    def replace_snapshot(
        self,
        project_id: str,
        snapshot_id: str,
        workspace: WorkspaceSnapshot,
        root_name: str = "",
        cache: Any | None = None,
    ) -> SnapshotPersistResult:
        """替换（覆盖）某个快照的结构内容，供 Live Structure 使用（§5.14.3）。

        与 :meth:`persist_snapshot` 的「同一快照只写一次」不同，本方法允许重复
        写同一 ``snapshot_id``：先清空该快照既有的节点/符号，再整体重插。仅用于
        运行中的 ``snap-live-<run_id>`` 快照（随 Agent 写文件反复刷新）；基线 /
        终态快照仍走 :meth:`persist_snapshot`，保证不被覆盖。
        """
        nodes, symbols = build_nodes_and_symbols(
            project_id, snapshot_id, workspace, root_name, cache=cache)
        conn = self.conn
        with conn:  # 单事务：清旧 + 写新，全成功或全回滚
            # 先删符号：子先于父（qualified_name 更具体的靠后，倒序删），满足
            # parent_symbol_id 自引用外键；再删节点：最深（文件）先于根。
            for (sid,) in conn.execute(
                "SELECT symbol_id FROM project_symbols "
                "WHERE project_id = ? AND snapshot_id = ? "
                "ORDER BY qualified_name DESC",
                (project_id, snapshot_id),
            ).fetchall():
                conn.execute("DELETE FROM project_symbols WHERE symbol_id = ?", (sid,))
            for (nid,) in conn.execute(
                "SELECT node_id FROM project_nodes "
                "WHERE project_id = ? AND snapshot_id = ? "
                "ORDER BY LENGTH(relative_path) DESC",
                (project_id, snapshot_id),
            ).fetchall():
                conn.execute("DELETE FROM project_nodes WHERE node_id = ?", (nid,))
            _insert_snapshot_rows(conn, nodes, symbols)
        return SnapshotPersistResult(node_count=len(nodes), symbol_count=len(symbols))

    def list_snapshots(self, project_id: str) -> list[str]:
        rows = self.conn.execute(
            "SELECT DISTINCT snapshot_id FROM project_nodes WHERE project_id = ? "
            "ORDER BY snapshot_id", (project_id,),
        ).fetchall()
        return [r["snapshot_id"] for r in rows]

    def get_nodes(self, project_id: str, snapshot_id: str) -> list[ProjectNode]:
        rows = self.conn.execute(
            "SELECT * FROM project_nodes WHERE project_id = ? AND snapshot_id = ? "
            "ORDER BY relative_path", (project_id, snapshot_id),
        ).fetchall()
        return [_node_from(r) for r in rows]

    def get_node(self, node_id: str) -> ProjectNode | None:
        """单条节点（用于把事件/修改的映射反解回结构对象）。"""
        row = self.conn.execute(
            "SELECT * FROM project_nodes WHERE node_id = ?", (node_id,)
        ).fetchone()
        return _node_from(row) if row else None

    def get_symbols(self, project_id: str, snapshot_id: str) -> list[ProjectSymbol]:
        rows = self.conn.execute(
            "SELECT * FROM project_symbols WHERE project_id = ? AND snapshot_id = ? "
            "ORDER BY qualified_name, start_line", (project_id, snapshot_id),
        ).fetchall()
        return [_symbol_from(r) for r in rows]

    def get_symbol(self, symbol_id: str) -> ProjectSymbol | None:
        """单条符号（用于把 change 的映射解析回符号对象）。"""
        row = self.conn.execute(
            "SELECT * FROM project_symbols WHERE symbol_id = ?", (symbol_id,)
        ).fetchone()
        return _symbol_from(row) if row else None

    # --- 行为事件（behavior_events） ---

    def create_behavior_event(self, event: BehaviorEvent) -> None:
        self.conn.execute(
            "INSERT INTO behavior_events "
            "(event_id, project_id, run_id, external_event_id, parent_event_id, "
            " operation_id, event_type, source_channel, actor, target_path, command, "
            " exit_code, occurred_at, observed_at, sequence_no, raw_event_ref, "
            " payload_hash, trust_level, payload_json) "
            "VALUES (:event_id, :project_id, :run_id, :external_event_id, "
            " :parent_event_id, :operation_id, :event_type, :source_channel, :actor, "
            " :target_path, :command, :exit_code, :occurred_at, :observed_at, "
            " :sequence_no, :raw_event_ref, :payload_hash, :trust_level, :payload_json)",
            _behavior_event_row(event),
        )
        self.conn.commit()

    def ingest_events(self, project_id: str, events: list[Event]) -> int:
        """把一批 L1 Event 归一化并落库为 behavior_events，返回写入条数。

        要求每个事件对应的 ``run_id`` 已存在于 ``agent_runs``（外键）。
        """
        rows = [
            _behavior_event_row(event_to_behavior_event(e, project_id)) for e in events
        ]
        if not rows:
            return 0
        conn = self.conn
        with conn:
            conn.executemany(
                "INSERT INTO behavior_events "
                "(event_id, project_id, run_id, external_event_id, parent_event_id, "
                " operation_id, event_type, source_channel, actor, target_path, command, "
                " exit_code, occurred_at, observed_at, sequence_no, raw_event_ref, "
                " payload_hash, trust_level, payload_json) "
                "VALUES (:event_id, :project_id, :run_id, :external_event_id, "
                " :parent_event_id, :operation_id, :event_type, :source_channel, :actor, "
                " :target_path, :command, :exit_code, :occurred_at, :observed_at, "
                " :sequence_no, :raw_event_ref, :payload_hash, :trust_level, "
                " :payload_json)",
                rows,
            )
        return len(rows)

    def get_events(self, run_id: str) -> list[BehaviorEvent]:
        rows = self.conn.execute(
            "SELECT * FROM behavior_events WHERE run_id = ? "
            "ORDER BY occurred_at, sequence_no", (run_id,),
        ).fetchall()
        return [_behavior_event_from(r) for r in rows]

    def get_events_page(
        self,
        run_id: str,
        *,
        after_cursor: tuple[str, str] | None = None,
        limit: int,
    ) -> tuple[list[BehaviorEvent], bool]:
        """游标分页（§10.20.6）：按 ``(occurred_at, event_id)`` 键集游标返回一页。

        ``sequence_no`` 是采集器本地计数器、非全局单调，不能作游标；事件流内真正
        单调的是 ``occurred_at``（事件自身时间戳），``event_id`` 唯一、作同刻并列的
        决胜键。返回 ``(events, has_more)``：``events`` 为该页（升序），``has_more``
        表示是否还有下一页（取 limit+1 探测）。
        """
        params: list[object] = [run_id]
        where = "run_id = ?"
        if after_cursor is not None:
            occurred_at, event_id = after_cursor
            where += " AND (occurred_at > ? OR (occurred_at = ? AND event_id > ?))"
            params += [occurred_at, occurred_at, event_id]
        rows = self.conn.execute(
            f"SELECT * FROM behavior_events WHERE {where} "
            "ORDER BY occurred_at, event_id LIMIT ?",
            (*params, limit + 1),
        ).fetchall()
        has_more = len(rows) > limit
        page = rows[:limit]
        return [_behavior_event_from(r) for r in page], has_more

    def get_event(self, event_id: str) -> BehaviorEvent | None:
        """单条事件（§10.5 ``GET /api/events/{event_id}``）。"""
        row = self.conn.execute(
            "SELECT * FROM behavior_events WHERE event_id = ?", (event_id,)
        ).fetchone()
        return _behavior_event_from(row) if row else None

    def get_events_for_node(self, node_id: str) -> list[BehaviorEvent]:
        """关联到某文件节点的行为事件（§10.13 结构→事件反向跳转）。"""
        rows = self.conn.execute(
            "SELECT be.* FROM behavior_events be "
            "JOIN mapping_records m ON m.source_event_id = be.event_id "
            "WHERE m.target_node_id = ? "
            "ORDER BY be.occurred_at, be.sequence_no", (node_id,),
        ).fetchall()
        return [_behavior_event_from(r) for r in rows]

    def get_events_for_symbol(self, symbol_id: str) -> list[BehaviorEvent]:
        """关联到某符号的行为事件（§10.13 结构→事件反向跳转）。"""
        rows = self.conn.execute(
            "SELECT be.* FROM behavior_events be "
            "JOIN mapping_records m ON m.source_event_id = be.event_id "
            "WHERE m.target_symbol_id = ? "
            "ORDER BY be.occurred_at, be.sequence_no", (symbol_id,),
        ).fetchall()
        return [_behavior_event_from(r) for r in rows]

    def get_events_for_project(self, project_id: str) -> list[BehaviorEvent]:
        """项目全部事件（首页「最近活动」与事件归属总览）。"""
        rows = self.conn.execute(
            "SELECT * FROM behavior_events WHERE project_id = ? "
            "ORDER BY occurred_at, sequence_no", (project_id,),
        ).fetchall()
        return [_behavior_event_from(r) for r in rows]

    # --- 修改记录（change_records） ---

    def create_change(self, change: ChangeRecord) -> None:
        self.conn.execute(
            "INSERT INTO change_records "
            "(change_id, project_id, run_id, node_id, event_id, change_type, "
            " before_hash, after_hash, diff_ref, diff_hash, lines_added, lines_deleted, "
            " detected_by, observed_at, fact_status, metadata_json) "
            "VALUES (:change_id, :project_id, :run_id, :node_id, :event_id, "
            " :change_type, :before_hash, :after_hash, :diff_ref, :diff_hash, "
            " :lines_added, :lines_deleted, :detected_by, :observed_at, :fact_status, "
            " :metadata_json)",
            _change_record_row(change),
        )
        self.conn.commit()

    def create_changes(self, changes: list[ChangeRecord]) -> int:
        """批量写入修改事实（单事务），返回写入条数。"""
        if not changes:
            return 0
        conn = self.conn
        with conn:
            conn.executemany(
                "INSERT INTO change_records "
                "(change_id, project_id, run_id, node_id, event_id, change_type, "
                " before_hash, after_hash, diff_ref, diff_hash, lines_added, "
                " lines_deleted, detected_by, observed_at, fact_status, metadata_json) "
                "VALUES (:change_id, :project_id, :run_id, :node_id, :event_id, "
                " :change_type, :before_hash, :after_hash, :diff_ref, :diff_hash, "
                " :lines_added, :lines_deleted, :detected_by, :observed_at, "
                " :fact_status, :metadata_json)",
                [_change_record_row(c) for c in changes],
            )
        return len(changes)

    def get_changes(self, run_id: str) -> list[ChangeRecord]:
        rows = self.conn.execute(
            "SELECT * FROM change_records WHERE run_id = ? "
            "ORDER BY observed_at, change_id", (run_id,),
        ).fetchall()
        return [_change_record_from(r) for r in rows]

    def get_change(self, change_id: str) -> ChangeRecord | None:
        """单条修改事实（§10.13 ``GET /api/runs/{run_id}/changes/{change_id}``）。"""
        row = self.conn.execute(
            "SELECT * FROM change_records WHERE change_id = ?", (change_id,)
        ).fetchone()
        return _change_record_from(row) if row else None

    def get_changes_for_node(self, node_id: str) -> list[ChangeRecord]:
        """某文件节点关联的修改记录（§10.21 ``GET /runs/{id}/entities/{id}/changes``）。"""
        rows = self.conn.execute(
            "SELECT * FROM change_records WHERE node_id = ? "
            "ORDER BY observed_at, change_id", (node_id,),
        ).fetchall()
        return [_change_record_from(r) for r in rows]

    def get_changes_for_symbol(self, symbol_id: str) -> list[ChangeRecord]:
        """某符号关联的修改记录（经 PHYSICAL 关联反解，§10.21 实体→修改）。"""
        rows = self.conn.execute(
            "SELECT cr.* FROM change_records cr "
            "JOIN mapping_records m ON m.source_change_id = cr.change_id "
            "WHERE m.target_symbol_id = ? "
            "ORDER BY cr.observed_at, cr.change_id", (symbol_id,),
        ).fetchall()
        return [_change_record_from(r) for r in rows]

    # --- 关联记录（mapping_records） ---

    def create_mapping(self, mapping: MappingRecord) -> None:
        self.conn.execute(
            "INSERT INTO mapping_records "
            "(mapping_id, project_id, source_event_id, source_change_id, "
            " source_symbol_id, target_node_id, target_symbol_id, mapping_type, "
            " relation_type, mapping_status, confidence, method, rationale, "
            " evidence_refs_json, model_version, created_at) "
            "VALUES (:mapping_id, :project_id, :source_event_id, :source_change_id, "
            " :source_symbol_id, :target_node_id, :target_symbol_id, :mapping_type, "
            " :relation_type, :mapping_status, :confidence, :method, :rationale, "
            " :evidence_refs_json, :model_version, :created_at)",
            _mapping_row(mapping),
        )
        self.conn.commit()

    def create_mappings(self, mappings: list[MappingRecord]) -> int:
        """批量写入关联记录（单事务），返回写入条数。"""
        if not mappings:
            return 0
        conn = self.conn
        with conn:
            conn.executemany(
                "INSERT INTO mapping_records "
                "(mapping_id, project_id, source_event_id, source_change_id, "
                " source_symbol_id, target_node_id, target_symbol_id, mapping_type, "
                " relation_type, mapping_status, confidence, method, rationale, "
                " evidence_refs_json, model_version, created_at) "
                "VALUES (:mapping_id, :project_id, :source_event_id, "
                " :source_change_id, :source_symbol_id, :target_node_id, "
                " :target_symbol_id, :mapping_type, :relation_type, :mapping_status, "
                " :confidence, :method, :rationale, :evidence_refs_json, "
                " :model_version, :created_at)",
                [_mapping_row(m) for m in mappings],
            )
        return len(mappings)

    def get_mappings_for_change(self, change_id: str) -> list[MappingRecord]:
        rows = self.conn.execute(
            "SELECT * FROM mapping_records WHERE source_change_id = ? "
            "ORDER BY mapping_id", (change_id,),
        ).fetchall()
        return [_mapping_from(r) for r in rows]

    def get_mappings_for_event(self, event_id: str) -> list[MappingRecord]:
        rows = self.conn.execute(
            "SELECT * FROM mapping_records WHERE source_event_id = ? "
            "ORDER BY mapping_id", (event_id,),
        ).fetchall()
        return [_mapping_from(r) for r in rows]

    def get_mappings(self, project_id: str) -> list[MappingRecord]:
        rows = self.conn.execute(
            "SELECT * FROM mapping_records WHERE project_id = ? "
            "ORDER BY mapping_id", (project_id,),
        ).fetchall()
        return [_mapping_from(r) for r in rows]

    # --- 风险记录（risk_records） ---

    def create_risk(self, risk: RiskRecord) -> None:
        self.conn.execute(
            "INSERT INTO risk_records "
            "(risk_id, project_id, run_id, change_id, node_id, symbol_id, "
            " risk_category, severity, status, title, description, detection_method, "
            " rule_id, confidence, evidence_refs_json, first_seen_at, last_seen_at, "
            " resolved_at, review_note, dedup_key, metadata_json) "
            "VALUES (:risk_id, :project_id, :run_id, :change_id, :node_id, :symbol_id, "
            " :risk_category, :severity, :status, :title, :description, "
            " :detection_method, :rule_id, :confidence, :evidence_refs_json, "
            " :first_seen_at, :last_seen_at, :resolved_at, :review_note, :dedup_key, "
            " :metadata_json)",
            _risk_row(risk),
        )
        self.conn.commit()

    def create_risks(self, risks: list[RiskRecord]) -> int:
        """批量写入风险记录（单事务），返回写入条数。"""
        if not risks:
            return 0
        conn = self.conn
        with conn:
            conn.executemany(
                "INSERT INTO risk_records "
                "(risk_id, project_id, run_id, change_id, node_id, symbol_id, "
                " risk_category, severity, status, title, description, "
                " detection_method, rule_id, confidence, evidence_refs_json, "
                " first_seen_at, last_seen_at, resolved_at, review_note, dedup_key, "
                " metadata_json) "
                "VALUES (:risk_id, :project_id, :run_id, :change_id, :node_id, "
                " :symbol_id, :risk_category, :severity, :status, :title, "
                " :description, :detection_method, :rule_id, :confidence, "
                " :evidence_refs_json, :first_seen_at, :last_seen_at, :resolved_at, "
                " :review_note, :dedup_key, :metadata_json)",
                [_risk_row(r) for r in risks],
            )
        return len(risks)

    def upsert_risks(self, risks: list[RiskRecord]) -> int:
        """按 ``(project_id, dedup_key)`` 去重写入，返回新增条数。

        已有同一 ``dedup_key`` 的风险只更新 ``last_seen_at``（不覆盖旧结论，
        §5.8.3）；无 ``dedup_key`` 的风险直接插入。
        """
        if not risks:
            return 0
        conn = self.conn
        inserted = 0
        with conn:
            for risk in risks:
                if risk.dedup_key is None:
                    conn.execute(self._risk_insert_sql(), _risk_row(risk))
                    inserted += 1
                    continue
                existing = conn.execute(
                    "SELECT risk_id FROM risk_records "
                    "WHERE project_id = ? AND dedup_key = ?",
                    (risk.project_id, risk.dedup_key),
                ).fetchone()
                if existing is None:
                    conn.execute(self._risk_insert_sql(), _risk_row(risk))
                    inserted += 1
                else:
                    conn.execute(
                        "UPDATE risk_records SET last_seen_at = ? "
                        "WHERE risk_id = ?",
                        (risk.last_seen_at, existing["risk_id"]),
                    )
        return inserted

    @staticmethod
    def _risk_insert_sql() -> str:
        return (
            "INSERT INTO risk_records "
            "(risk_id, project_id, run_id, change_id, node_id, symbol_id, "
            " risk_category, severity, status, title, description, detection_method, "
            " rule_id, confidence, evidence_refs_json, first_seen_at, last_seen_at, "
            " resolved_at, review_note, dedup_key, metadata_json) "
            "VALUES (:risk_id, :project_id, :run_id, :change_id, :node_id, :symbol_id, "
            " :risk_category, :severity, :status, :title, :description, "
            " :detection_method, :rule_id, :confidence, :evidence_refs_json, "
            " :first_seen_at, :last_seen_at, :resolved_at, :review_note, :dedup_key, "
            " :metadata_json)"
        )

    def get_risks_for_run(self, run_id: str) -> list[RiskRecord]:
        rows = self.conn.execute(
            "SELECT * FROM risk_records WHERE run_id = ? "
            "ORDER BY severity DESC, first_seen_at", (run_id,),
        ).fetchall()
        return [_risk_from(r) for r in rows]

    def get_risks_for_change(self, change_id: str) -> list[RiskRecord]:
        rows = self.conn.execute(
            "SELECT * FROM risk_records WHERE change_id = ? "
            "ORDER BY severity DESC, first_seen_at", (change_id,),
        ).fetchall()
        return [_risk_from(r) for r in rows]

    def get_risks(self, project_id: str) -> list[RiskRecord]:
        rows = self.conn.execute(
            "SELECT * FROM risk_records WHERE project_id = ? "
            "ORDER BY severity DESC, first_seen_at", (project_id,),
        ).fetchall()
        return [_risk_from(r) for r in rows]

    def get_risk(self, risk_id: str) -> RiskRecord | None:
        row = self.conn.execute(
            "SELECT * FROM risk_records WHERE risk_id = ?", (risk_id,),
        ).fetchone()
        return _risk_from(row) if row else None

    def get_risks_for_node(self, node_id: str) -> list[RiskRecord]:
        rows = self.conn.execute(
            "SELECT * FROM risk_records WHERE node_id = ? "
            "ORDER BY severity DESC, first_seen_at", (node_id,),
        ).fetchall()
        return [_risk_from(r) for r in rows]

    def get_risks_for_symbol(self, symbol_id: str) -> list[RiskRecord]:
        rows = self.conn.execute(
            "SELECT * FROM risk_records WHERE symbol_id = ? "
            "ORDER BY severity DESC, first_seen_at", (symbol_id,),
        ).fetchall()
        return [_risk_from(r) for r in rows]

    def update_risk(
        self,
        risk_id: str,
        *,
        status: RiskStatus,
        review_note: str | None = None,
    ) -> RiskRecord | None:
        """更新风险状态与人工意见（§5.8 rule 3 状态变更可追溯）。

        状态推进到 CONFIRMED / REJECTED 时记 ``resolved_at``，其余置空；不覆盖
        ``first_seen_at`` / ``last_seen_at`` 与证据引用（完整审计快照留后续）。
        """
        resolved_at = (
            utcnow_iso()
            if status in (RiskStatus.CONFIRMED, RiskStatus.REJECTED)
            else None
        )
        self.conn.execute(
            "UPDATE risk_records SET status = ?, review_note = ?, resolved_at = ? "
            "WHERE risk_id = ?",
            (status.value, review_note, resolved_at, risk_id),
        )
        self.conn.commit()
        return self.get_risk(risk_id)
