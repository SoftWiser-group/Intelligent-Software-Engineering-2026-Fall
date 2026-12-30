"""Trace Query（开发文档 §5.1 / §9）：只读、分页地查询 L2 原始记录，供 Trace Explorer 使用。

八类记录 ↔ L2 八张物理表（P9 扩展至全表，只读）：

- ``projects`` → ``projects``
- ``runs``     → ``agent_runs``
- ``nodes``    → ``project_nodes``（按快照，见下）
- ``symbols``  → ``project_symbols``（按快照，见下）
- ``events``   → ``behavior_events``
- ``changes``  → ``change_records``
- ``mappings`` → ``mapping_records``
- ``risks``    → ``risk_records``

只读、确定性：不做风险/影响推断，只做过滤 + 分页 + 单条读取。注意两点：

- ``mapping_records`` 没有 ``run_id`` 列（按 ``project_id`` + 其 ``source_change_id`` /
  ``source_event_id`` 归属到某个 run）；
- ``project_nodes`` / ``project_symbols`` 按快照组织，列出时需要解析快照：给定
  ``run_id`` 用其 ``final_snapshot_id``（缺省回退 ``base_snapshot_id``），给定
  ``project_id`` 用其 ``current_snapshot_id``（缺省回退 ``baseline_snapshot_id``）。
"""

from __future__ import annotations

import json
from typing import Any

from pydantic import BaseModel, ConfigDict

from ies.l2 import L2Repository

TABLES = (
    "projects", "runs", "nodes", "symbols",
    "events", "changes", "mappings", "risks",
)

# 逻辑表名 → L2 八表物理表名。
TABLE_TO_DB = {
    "projects": "projects",
    "runs": "agent_runs",
    "nodes": "project_nodes",
    "symbols": "project_symbols",
    "events": "behavior_events",
    "changes": "change_records",
    "mappings": "mapping_records",
    "risks": "risk_records",
}
DB_TO_TABLE = {v: k for k, v in TABLE_TO_DB.items()}


class UnknownTableError(ValueError):
    """请求了不存在的记录类型。"""


class TracePage(BaseModel):
    """一页原始记录（§9.2）。"""

    model_config = ConfigDict(extra="forbid")

    table: str
    items: list[dict[str, Any]]
    total: int
    page: int
    page_size: int
    has_more: bool


class TraceReader:
    """只读分页查询四类 L2 原始记录。"""

    def __init__(self, repo: L2Repository) -> None:
        self.repo = repo

    def query(
        self,
        table: str,
        *,
        run_id: str | None = None,
        project_id: str | None = None,
        keyword: str | None = None,
        event_type: str | None = None,
        record_id: str | None = None,
        page: int = 1,
        page_size: int = 50,
    ) -> TracePage:
        """按表查询一页记录。

        ``record_id`` 给定则直接返回单条（证据跳转的锚定查询）。
        ``event_type`` 仅对 ``events`` 生效，前缀匹配（如 ``"test."``）。
        ``keyword`` 对记录完整 JSON 做大小写不敏感子串匹配。
        """
        self._check(table)
        page = max(1, page)
        page_size = max(1, page_size)

        if record_id is not None:
            rec = self.get_record(table, record_id, project_id=project_id)
            items = [rec] if rec is not None else []
            return TracePage(
                table=table, items=items, total=len(items),
                page=1, page_size=page_size, has_more=False,
            )

        records = self._fetch(table, run_id=run_id, project_id=project_id)
        if keyword:
            kw = keyword.lower()
            records = [r for r in records if kw in self._text(r).lower()]
        if event_type and table == "events":
            records = [
                r for r in records
                if (r.event_type or "").startswith(event_type)
            ]

        total = len(records)
        start = (page - 1) * page_size
        chunk = records[start:start + page_size]
        return TracePage(
            table=table,
            items=[self._dump(r) for r in chunk],
            total=total,
            page=page,
            page_size=page_size,
            has_more=start + page_size < total,
        )

    def get_record(
        self, table: str, record_id: str, *, project_id: str | None = None
    ) -> dict[str, Any] | None:
        """读取单条记录（用于证据跳转的锚定查询）。"""
        self._check(table)
        if table == "projects":
            r = self.repo.get_project(record_id)
        elif table == "runs":
            r = self.repo.get_run(record_id)
        elif table == "nodes":
            r = self.repo.get_node(record_id)
        elif table == "symbols":
            r = self.repo.get_symbol(record_id)
        elif table == "events":
            r = self.repo.get_event(record_id)
        elif table == "changes":
            r = self.repo.get_change(record_id)
        elif table == "risks":
            r = self.repo.get_risk(record_id)
        else:  # mappings：L2 无单条 getter，按 project_id 扫描
            if not project_id:
                return None
            r = next(
                (m for m in self.repo.get_mappings(project_id)
                 if m.mapping_id == record_id),
                None,
            )
        return self._dump(r) if r is not None else None

    # --- 内部 ---

    @staticmethod
    def _check(table: str) -> None:
        if table not in TABLES:
            raise UnknownTableError(f"未知记录类型：{table!r}，可选 {TABLES}")

    def _fetch(self, table: str, *, run_id: str | None, project_id: str | None) -> list[Any]:
        if table == "projects":
            projects = self.repo.list_projects()
            if project_id:
                projects = [p for p in projects if p.project_id == project_id]
            return projects
        if table == "runs":
            return self.repo.list_runs(project_id)
        if table in ("nodes", "symbols"):
            pid = project_id
            if not pid and run_id:
                run = self.repo.get_run(run_id)
                pid = run.project_id if run else None
            snap = self._snapshot_id(run_id, pid)
            if not pid or not snap:
                return []
            if table == "nodes":
                return self.repo.get_nodes(pid, snap)
            return self.repo.get_symbols(pid, snap)
        if table == "events":
            if run_id:
                return self.repo.get_events(run_id)
            if project_id:
                return self.repo.get_events_for_project(project_id)
            return []
        if table == "changes":
            return self.repo.get_changes(run_id) if run_id else []
        if table == "risks":
            if run_id:
                return self.repo.get_risks_for_run(run_id)
            if project_id:
                return self.repo.get_risks(project_id)
            return []
        # mappings：按 project_id，run_id 进一步按 change/event 来源归属
        if not project_id:
            return []
        mappings = self.repo.get_mappings(project_id)
        if run_id:
            change_ids = {c.change_id for c in self.repo.get_changes(run_id)}
            event_ids = {e.event_id for e in self.repo.get_events(run_id)}
            mappings = [
                m for m in mappings
                if m.source_change_id in change_ids or m.source_event_id in event_ids
            ]
        return mappings

    def _snapshot_id(self, run_id: str | None, project_id: str | None) -> str | None:
        """解析结构快照 id：run 优先取 final_snapshot，其次 base；项目取 current，其次 baseline。"""
        if run_id:
            run = self.repo.get_run(run_id)
            if run:
                return run.final_snapshot_id or run.base_snapshot_id
            return None
        if project_id:
            proj = self.repo.get_project(project_id)
            if proj:
                return proj.current_snapshot_id or proj.baseline_snapshot_id
        return None

    @staticmethod
    def _dump(record: Any) -> dict[str, Any]:
        if hasattr(record, "model_dump"):
            return record.model_dump(mode="json")
        return dict(record)

    @staticmethod
    def _text(record: Any) -> str:
        return json.dumps(TraceReader._dump(record), ensure_ascii=False, default=str)
