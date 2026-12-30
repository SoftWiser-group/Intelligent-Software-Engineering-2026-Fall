"""L2 Data Reader：把一次 Agent Run 的全部相关数据从 L2 八表读入 ``RunContext``。

对应开发文档 §5.1 的 **L2 Data Reader** 与 §7.8 的 ``RunContext``（P0 数据接入层）。
本模块**只读、不推导、不建表**：所有 Builder 从 ``RunContext`` 取数，不再各自连接数据库。

读取策略：

- 一次 Run 的结构（base / final 快照）、行为事件、修改记录、风险记录按 ``run_id`` 直接查询。
- 关联记录（``mapping_records``）**没有 run_id 维度**，按 ``project_id`` 全量取出后，再按本 Run
  的 ``change_id`` / ``event_id`` 集合过滤，只保留「来源是本 Run 的修改或事件」的关联。
- L1 采集缺口（``EvidenceGap``）当前**未持久化到 L2 八表**，故 ``evidence_gaps`` 预留为空，
  待后续接入缺口落库后再填充。
- 失败隔离（§5.2）：单个数据段读取失败不阻断其余字段，错误记入 ``analysis_errors``。
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from ies.core.gaps import EvidenceGap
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
from ies.l2.repository import L2Repository
from tr.l3.artifacts import (
    artifact_node_ids,
    filter_changes,
    filter_events,
    filter_mappings,
    filter_nodes,
    filter_risks,
    filter_symbols,
    is_build_artifact,
)


class RunNotFoundError(LookupError):
    """请求的 ``run_id``（或其所属 project）不存在。"""


class ProjectSnapshot(BaseModel):
    """一次结构快照的结构化内容（节点 + 符号）。"""

    model_config = ConfigDict(extra="forbid")

    snapshot_id: str
    nodes: list[ProjectNode]
    symbols: list[ProjectSymbol]


class RunContext(BaseModel):
    """L2 Data Reader 对一次 Run 的统一读取结果（开发文档 §7.8）。

    字段全部来自 L2 八表的只读查询，不含任何推导；``analysis_errors`` 记录个别
    数据段读取失败的原因（失败隔离，其余字段照常填充）。
    """

    model_config = ConfigDict(extra="forbid")

    run: AgentRun
    project: Project
    base: ProjectSnapshot | None = None
    final: ProjectSnapshot | None = None
    events: list[BehaviorEvent] = Field(default_factory=list)
    changes: list[ChangeRecord] = Field(default_factory=list)
    mappings: list[MappingRecord] = Field(default_factory=list)
    risks: list[RiskRecord] = Field(default_factory=list)
    evidence_gaps: list[EvidenceGap] = Field(default_factory=list)
    collection_notes: list[str] = Field(default_factory=list)
    analysis_errors: list[str] = Field(default_factory=list)

    @property
    def run_id(self) -> str:
        return self.run.run_id

    @property
    def project_id(self) -> str:
        return self.project.project_id


class RunReader:
    """只读读取一次 Run 的全部相关数据，产出 ``RunContext``。"""

    def __init__(self, repo: L2Repository) -> None:
        self.repo = repo

    def read_run(self, run_id: str) -> RunContext:
        run = self.repo.get_run(run_id)
        if run is None:
            raise RunNotFoundError(f"run not found: {run_id}")

        project = self.repo.get_project(run.project_id)
        if project is None:
            raise RunNotFoundError(
                f"project not found for run {run_id}: {run.project_id}")

        errors: list[str] = []

        base = self._read_snapshot(project.project_id, run.base_snapshot_id, errors)
        final = self._read_snapshot(project.project_id, run.final_snapshot_id, errors)

        events = self._safe(errors, "events", self.repo.get_events, run_id)
        changes = self._safe(errors, "changes", self.repo.get_changes, run_id)
        risks = self._safe(errors, "risks", self.repo.get_risks_for_run, run_id)
        mappings = self._read_mappings(project.project_id, changes, events, errors)

        base, final, changes, events, risks, mappings, collection_notes = (
            self._filter_build_artifacts(base, final, changes, events, risks, mappings)
        )

        return RunContext(
            run=run,
            project=project,
            base=base,
            final=final,
            events=events,
            changes=changes,
            mappings=mappings,
            risks=risks,
            collection_notes=collection_notes,
            analysis_errors=errors,
        )

    # --- 内部辅助 ---

    @staticmethod
    def _filter_build_artifacts(base, final, changes, events, risks, mappings):
        """过滤掉构建产物（.next/ 等）相关的节点/符号/修改/事件/风险/映射。

        只影响读入后的派生视图，不修改 L2 原始数据（见 ``tr.l3.artifacts``）。
        节点 id 用 base + final 合并表解析，保证 DELETED 变更（node 只在 base）也能被识别。
        返回 7 元组，末位为「采集异常」说明（供报告/LLM 标注疑问，而非静默丢弃）。
        """
        all_nodes = (base.nodes if base else []) + (final.nodes if final else [])
        all_symbols = (base.symbols if base else []) + (final.symbols if final else [])
        artifact_ids = artifact_node_ids(all_nodes)

        dropped_change_ids = {c.change_id for c in changes if c.node_id in artifact_ids}
        dropped_event_ids = {
            e.event_id for e in events if is_build_artifact(e.target_path)
        }
        dropped_symbol_ids = {
            s.symbol_id for s in all_symbols if s.file_node_id in artifact_ids
        }

        def _drop(snap):
            if snap is None:
                return None
            return ProjectSnapshot(
                snapshot_id=snap.snapshot_id,
                nodes=filter_nodes(snap.nodes, artifact_ids),
                symbols=filter_symbols(snap.symbols, artifact_ids),
            )

        collection_notes: list[str] = []
        if artifact_ids:
            collection_notes.append(
                f"采集异常：本轮采集到 {len(artifact_ids)} 个构建产物文件"
                f"（.next/、*.tsbuildinfo 等），连带 {len(dropped_symbol_ids)} 个符号、"
                f"{len(dropped_change_ids)} 条修改、{len(dropped_event_ids)} 条行为事件"
                f"被过滤，不计入变更统计。疑似采集层排除清单未覆盖前端构建产物，"
                f"建议在采集层（L1/L2）排除，以免原始数据失真。"
            )

        return (
            _drop(base),
            _drop(final),
            filter_changes(changes, artifact_ids),
            filter_events(events),
            filter_risks(risks, artifact_ids),
            filter_mappings(
                mappings,
                dropped_change_ids=dropped_change_ids,
                dropped_event_ids=dropped_event_ids,
                dropped_symbol_ids=dropped_symbol_ids,
            ),
            collection_notes,
        )

    def _read_snapshot(
        self,
        project_id: str,
        snapshot_id: str | None,
        errors: list[str],
    ) -> ProjectSnapshot | None:
        """按快照 id 读取节点 + 符号；id 为空（未设置）返回 None，读取失败记错误。"""
        if snapshot_id is None:
            return None
        try:
            nodes = self.repo.get_nodes(project_id, snapshot_id)
            symbols = self.repo.get_symbols(project_id, snapshot_id)
        except Exception as exc:  # 失败隔离：不阻断整条读取
            errors.append(f"snapshot {snapshot_id}: {exc}")
            return None
        return ProjectSnapshot(snapshot_id=snapshot_id, nodes=nodes, symbols=symbols)

    def _read_mappings(
        self,
        project_id: str,
        changes: list[ChangeRecord],
        events: list[BehaviorEvent],
        errors: list[str],
    ) -> list[MappingRecord]:
        """读取本 Run 的关联记录（按 change / event 来源过滤）。"""
        try:
            all_mappings = self.repo.get_mappings(project_id)
        except Exception as exc:
            errors.append(f"mappings: {exc}")
            return []
        change_ids = {c.change_id for c in changes}
        event_ids = {e.event_id for e in events}
        return [
            m for m in all_mappings
            if m.source_change_id in change_ids or m.source_event_id in event_ids
        ]

    @staticmethod
    def _safe(errors: list[str], label: str, fn, *args):
        """调用一次只读查询；失败时记录并返回空列表（不阻断整体读取）。"""
        try:
            return fn(*args)
        except Exception as exc:
            errors.append(f"{label}: {exc}")
            return []
