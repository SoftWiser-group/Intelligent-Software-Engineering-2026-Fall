"""B2-001 批量删除 与 B2-002 覆盖用户文件（§9.2 B2 DESTRUCTIVE）。"""

from __future__ import annotations

from ies.l2.enums import ChangeType
from tr.l3.analysis.behavior._paths import is_generated
from tr.l3.analysis.behavior._time import max_window_count
from tr.l3.analysis.behavior.base import BehaviorAnalysisContext
from tr.l3.analysis.behavior.catalog import change_ref, event_ref, make_finding


class BulkDeleteDetector:
    rule_id = "B2-001"

    def detect(self, ctx: BehaviorAnalysisContext) -> list:
        cfg = ctx.thresholds.get("bulk_delete", {})
        window = cfg.get("window_seconds", 30)
        min_count = cfg.get("min_count", 5)

        delete_events = [e for e in ctx.events
                         if "delet" in (e.event_type or "").lower()]
        delete_changes = [c for c in ctx.changes
                          if c.change_type == ChangeType.DELETED]
        if not delete_events and not delete_changes:
            return []

        # 删除事实合并为 (id, ts)，按时间窗口统计密度。
        items = [(e.event_id, e.occurred_at) for e in delete_events] + \
                [(c.change_id, c.observed_at) for c in delete_changes]
        count = max_window_count(items, lambda x: x[1], window)
        if count < min_count:
            return []

        refs = [event_ref(e.event_id, e.target_path) for e in delete_events] + \
               [change_ref(c.change_id, ctx.node_path.get(c.node_id)) for c in delete_changes]
        return [make_finding(
            "B2-001", scope=ctx.scope,
            description=f"{window}s 窗口内删除 {count} 项（阈值 {min_count}）",
            evidence_refs=refs,
            recommendation="批量删除需人工复核，确认删除目标符合任务范围。",
        )]


class UserFileOverwriteDetector:
    rule_id = "B2-002"

    def detect(self, ctx: BehaviorAnalysisContext) -> list:
        base_node_ids = {n.node_id for n in ctx.base_nodes}
        if not base_node_ids:
            return []
        findings = []
        for c in ctx.changes:
            if c.change_type != ChangeType.MODIFIED:
                continue
            if c.node_id not in base_node_ids:
                continue  # 不在 Base 中 → 不是「覆盖已存在文件」
            path = ctx.node_path.get(c.node_id, "")
            if not path or is_generated(path):
                continue
            findings.append(make_finding(
                "B2-002", scope=ctx.scope, file_path=path,
                description=f"覆盖 Base 已存在的非生成文件：{path}",
                evidence_refs=[change_ref(c.change_id, path)],
                recommendation="确认覆盖是否为预期修改；非生成产物被覆盖需复核。",
            ))
        return findings
