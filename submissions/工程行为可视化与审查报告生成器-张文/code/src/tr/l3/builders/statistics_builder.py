"""Statistics Builder：产出 ReportOverview + TestSummary（§5.1 / §6.3）。

只读、确定性。测试事件判定：``source_channel=TEST_RUNNER`` 或 ``event_type`` 以
``test.`` 开头。无测试事件时 ``TestSummary.data_status=UNAVAILABLE``（而非 0% 通过率）。
"""

from __future__ import annotations

from ies.l2.enums import ChangeType, MappingType, SourceChannel
from ies.l2.models import BehaviorEvent
from tr.l3.models.statistics_model import ReportOverview, TestSummary


class StatisticsBuilder:
    """构建 ReportOverview + TestSummary。"""

    def build(self, ctx) -> tuple[ReportOverview, TestSummary]:
        changes = ctx.changes

        overview = ReportOverview(
            project_name=ctx.project.name,
            run_id=ctx.run_id,
            started_at=ctx.run.started_at,
            finished_at=ctx.run.ended_at,
            total_events=len(ctx.events),
            modified_files=sum(1 for c in changes if c.change_type == ChangeType.MODIFIED),
            added_files=sum(1 for c in changes if c.change_type == ChangeType.ADDED),
            deleted_files=sum(1 for c in changes if c.change_type == ChangeType.DELETED),
            # 修改实体：PHYSICAL 修改→符号 关联的目标符号去重数。
            modified_entities=len({
                m.target_symbol_id for m in ctx.mappings
                if m.mapping_type == MappingType.PHYSICAL and m.target_symbol_id is not None
            }),
            risk_count=len(ctx.risks),
        )

        tests = self._test_summary(ctx.events)
        return overview, tests

    # --- 内部辅助 ---

    @staticmethod
    def _test_summary(events: list[BehaviorEvent]) -> TestSummary:
        test_events = [
            e for e in events
            if e.source_channel == SourceChannel.TEST_RUNNER
            or (e.event_type or "").startswith("test.")
        ]
        if not test_events:
            return TestSummary(data_status="UNAVAILABLE")

        passed = failed = skipped = unknown = 0
        total = 0
        has_unparsed = False
        for e in test_events:
            payload = e.payload or {}
            if "summary_parsed" in payload:
                # §23.3 结构化测试事件：summary_parsed=true 用聚合计数；false 表示
                # 测试命令执行了但数量未解析 → 记 unknown，不虚构通过数。
                if payload.get("summary_parsed"):
                    passed += int(payload.get("passed") or 0)
                    failed += int(payload.get("failed") or 0)
                    skipped += int(payload.get("skipped") or 0)
                    total += int(payload.get("total") or 0)
                else:
                    has_unparsed = True
                    unknown += 1
            else:
                # 旧式事件（无 summary_parsed）：按 exit_code / event_type 推断单条结果。
                outcome = StatisticsBuilder._outcome(e)
                total += 1
                if outcome == "passed":
                    passed += 1
                elif outcome == "failed":
                    failed += 1
                elif outcome == "skipped":
                    skipped += 1
                else:
                    unknown += 1
        return TestSummary(
            total=total, passed=passed, failed=failed, skipped=skipped,
            unknown=unknown,
            data_status="PARTIAL" if has_unparsed else "AVAILABLE",
        )

    @staticmethod
    def _outcome(e: BehaviorEvent) -> str | None:
        """推断单条测试事件的结果：payload 状态 → event_type 后缀 → exit_code。"""
        payload = e.payload or {}
        for key in ("status", "outcome", "result"):
            v = payload.get(key)
            if isinstance(v, str):
                v = v.lower()
                if v in ("passed", "pass", "success", "ok"):
                    return "passed"
                if v in ("failed", "fail", "failure", "error"):
                    return "failed"
                if v in ("skipped", "skip", "ignored"):
                    return "skipped"
        et = e.event_type or ""
        if et.endswith(".passed"):
            return "passed"
        if et.endswith(".failed"):
            return "failed"
        if et.endswith(".skipped"):
            return "skipped"
        if et == "test.completed":
            return "failed" if e.exit_code not in (None, 0) else "passed"
        return None
