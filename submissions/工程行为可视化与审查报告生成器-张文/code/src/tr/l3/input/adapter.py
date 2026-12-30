"""L2 Input Adapter（开发文档 §6.3）：只读读取 L2 八表，组装 RunContext。

- **只读**：仅调用 ``L2Repository`` 的 ``get_*`` 方法，不写库、不建表（§6.3）；
- **两种模式**（§6.1）：
  - ``load_run`` → AGENT_REVIEW，按 ``run_id`` 关联八表数据；
  - ``load_project`` → PROJECT_OVERVIEW，只读当前项目快照，无 Run；
- **失败隔离**（§6.3）：读取失败逐段标 ``FAILED``，不吞异常返回空列表；查询
  成功但结果为空标 ``UNAVAILABLE``，与 FAILED 区分（§6.3 note 5）；
- 所有事件 / 修改 / 风险保留原始 ID（§6.4）。
"""

from __future__ import annotations

from typing import Any, Callable

from ies.core.context import TaskContext
from ies.l2.models import Project, ProjectNode, ProjectSymbol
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
from tr.l3.input.run_context import (
    ProjectNotFoundError,
    RunContext,
    RunNotFoundError,
)
from tr.l3.models.statistics_model import DataStatus


class InputAdapter:
    """只读输入适配器：把 L2 八表组装为 :class:`RunContext`。"""

    def __init__(self, repo: L2Repository) -> None:
        self.repo = repo

    # --- 两种分析模式（§6.1） ---

    def load_run(
        self, run_id: str, task_context: TaskContext | None = None
    ) -> RunContext:
        """AGENT_REVIEW：读取一次 Run 的全部八表相关数据。"""
        run = self.repo.get_run(run_id)
        if run is None:
            raise RunNotFoundError(f"run not found: {run_id}")
        project = self.repo.get_project(run.project_id)
        if project is None:
            raise RunNotFoundError(
                f"project not found for run {run_id}: {run.project_id}")

        status: dict[str, DataStatus] = {"project": DataStatus.AVAILABLE}

        # final 结构：flat nodes/symbols；base 只带指针，内容由 load_snapshot 按需加载。
        nodes, symbols = self._load_final(project.project_id, run.final_snapshot_id, status)
        status["base_snapshot"] = (
            DataStatus.AVAILABLE
            if run.base_snapshot_id is not None
            else DataStatus.UNAVAILABLE
        )

        events = self._read("events", self.repo.get_events, run_id, status=status)
        changes = self._read("changes", self.repo.get_changes, run_id, status=status)
        risks = self._read("risks", self.repo.get_risks_for_run, run_id, status=status)
        mappings = self._read_mappings(project.project_id, changes, events, status)

        nodes, symbols, changes, events, risks, mappings = self._filter_build_artifacts(
            nodes, symbols, changes, events, risks, mappings,
        )

        return RunContext(
            project_id=project.project_id,
            run_id=run_id,
            mode="AGENT_REVIEW",
            workspace_root=project.workspace_root,
            base_snapshot_id=run.base_snapshot_id,
            final_snapshot_id=run.final_snapshot_id,
            project=project,
            task_context=task_context,
            nodes=nodes,
            symbols=symbols,
            events=events,
            changes=changes,
            mappings=mappings,
            risks=risks,
            data_status=status,
        )

    def load_project(
        self, project_id: str, task_context: TaskContext | None = None
    ) -> RunContext:
        """PROJECT_OVERVIEW：只读当前项目快照，没有 Agent Run。"""
        project = self.repo.get_project(project_id)
        if project is None:
            raise ProjectNotFoundError(f"project not found: {project_id}")

        status: dict[str, DataStatus] = {"project": DataStatus.AVAILABLE}
        snapshot_id = project.current_snapshot_id or project.baseline_snapshot_id
        nodes, symbols = self._load_final(project_id, snapshot_id, status)

        # 无 Run：行为 / 修改 / 映射 / 风险 / 测试一律 UNAVAILABLE（§6.1，不展示成 0）。
        for segment in ("events", "changes", "mappings", "risks"):
            status[segment] = DataStatus.UNAVAILABLE

        return RunContext(
            project_id=project_id,
            run_id=None,
            mode="PROJECT_OVERVIEW",
            workspace_root=project.workspace_root,
            base_snapshot_id=None,
            final_snapshot_id=None,
            project=project,
            task_context=task_context,
            nodes=nodes,
            symbols=symbols,
            data_status=status,
        )

    # --- 快照加载（§5.2 snapshot_loader；供 P3 静态引擎按需读 base/final） ---

    def load_snapshot(
        self, project_id: str, snapshot_id: str | None
    ) -> tuple[list[ProjectNode], list[ProjectSymbol]]:
        """按快照 id 只读加载节点 + 符号；id 为空返回空（不抛异常）。"""
        if snapshot_id is None:
            return [], []
        nodes = self.repo.get_nodes(project_id, snapshot_id)
        symbols = self.repo.get_symbols(project_id, snapshot_id)
        artifact_ids = artifact_node_ids(nodes)
        return (
            filter_nodes(nodes, artifact_ids),
            filter_symbols(symbols, artifact_ids),
        )

    # --- 内部辅助 ---

    def _load_final(
        self,
        project_id: str,
        snapshot_id: str | None,
        status: dict[str, DataStatus],
    ) -> tuple[list[ProjectNode], list[ProjectSymbol]]:
        """加载当前结构快照（flat nodes/symbols），并记录其数据状态。"""
        if snapshot_id is None:
            status["final_snapshot"] = DataStatus.UNAVAILABLE
            return [], []
        try:
            nodes = self.repo.get_nodes(project_id, snapshot_id)
            symbols = self.repo.get_symbols(project_id, snapshot_id)
        except Exception:  # 失败隔离：标 FAILED，不阻断整体读取
            status["final_snapshot"] = DataStatus.FAILED
            return [], []
        status["final_snapshot"] = (
            DataStatus.AVAILABLE if (nodes or symbols) else DataStatus.UNAVAILABLE
        )
        return nodes, symbols

    def _read(
        self,
        segment: str,
        fn: Callable[..., list[Any]],
        *args: Any,
        status: dict[str, DataStatus],
    ) -> list[Any]:
        """调用一次只读查询；失败标 FAILED 返回空，成功但为空标 UNAVAILABLE。"""
        try:
            rows = fn(*args)
        except Exception:
            status[segment] = DataStatus.FAILED
            return []
        status[segment] = DataStatus.AVAILABLE if rows else DataStatus.UNAVAILABLE
        return rows

    def _read_mappings(
        self,
        project_id: str,
        changes: list[Any],
        events: list[Any],
        status: dict[str, DataStatus],
    ) -> list[Any]:
        """读取本 Run 的关联记录（mapping_records 无 run_id，按 change/event 来源过滤）。"""
        try:
            all_mappings = self.repo.get_mappings(project_id)
        except Exception:
            status["mappings"] = DataStatus.FAILED
            return []
        change_ids = {c.change_id for c in changes}
        event_ids = {e.event_id for e in events}
        result = [
            m for m in all_mappings
            if m.source_change_id in change_ids or m.source_event_id in event_ids
        ]
        status["mappings"] = DataStatus.AVAILABLE if result else DataStatus.UNAVAILABLE
        return result

    @staticmethod
    def _filter_build_artifacts(nodes, symbols, changes, events, risks, mappings):
        """过滤掉构建产物（.next/ 等）相关的节点/符号/修改/事件/风险/映射。

        只影响读入后的派生视图，不修改 L2 原始数据（见 ``tr.l3.artifacts``）。
        此处 nodes/symbols 为 final 快照（base 由 ``load_snapshot`` 另行过滤）。
        """
        artifact_ids = artifact_node_ids(nodes)
        dropped_change_ids = {c.change_id for c in changes if c.node_id in artifact_ids}
        dropped_event_ids = {
            e.event_id for e in events if is_build_artifact(e.target_path)
        }
        dropped_symbol_ids = {
            s.symbol_id for s in symbols if s.file_node_id in artifact_ids
        }
        return (
            filter_nodes(nodes, artifact_ids),
            filter_symbols(symbols, artifact_ids),
            filter_changes(changes, artifact_ids),
            filter_events(events),
            filter_risks(risks, artifact_ids),
            filter_mappings(
                mappings,
                dropped_change_ids=dropped_change_ids,
                dropped_event_ids=dropped_event_ids,
                dropped_symbol_ids=dropped_symbol_ids,
            ),
        )
