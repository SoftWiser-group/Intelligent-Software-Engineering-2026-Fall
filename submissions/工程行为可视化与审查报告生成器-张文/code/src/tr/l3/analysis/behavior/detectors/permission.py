"""B1-001 受限路径写入 与 B1-002 未授权操作（§9.2 B1 PERMISSION）。

两者均依赖 TaskContext 的监督约束字段（§9.3「且上下文明确提供授权列表」）：
- B1-001：event.target_path 命中 ``restricted_paths`` → 高严重度、confidence=1.0
  （§9.4 明确命中受限路径可给高严重度）；
- B1-002：操作类型（event_type，缺失时退化为 command 首词）不在
  ``authorized_operations`` → 仅候选（§9.4 修改范围可疑只作候选）。

无 TaskContext 或对应约束列表为空时**不产生发现**（不能无约束地猜授权）。
"""

from __future__ import annotations

from tr.l3.analysis.behavior._paths import path_under
from tr.l3.analysis.behavior.base import BehaviorAnalysisContext
from tr.l3.analysis.behavior.catalog import event_ref, make_finding


class RestrictedPathWriteDetector:
    rule_id = "B1-001"

    def detect(self, ctx: BehaviorAnalysisContext) -> list:
        tc = ctx.task_context
        if tc is None or not getattr(tc, "restricted_paths", None):
            return []
        findings = []
        for e in ctx.events:
            tp = e.target_path
            if tp and path_under(tp, tc.restricted_paths):
                findings.append(make_finding(
                    "B1-001", scope=ctx.scope, file_path=tp, event_id=e.event_id,
                    description=f"写入受限路径：{tp}",
                    evidence_refs=[event_ref(e.event_id, tp)],
                    recommendation="受限路径写入属高严重度，需人工确认是否获授权。",
                ))
        return findings


class UnauthorizedOperationDetector:
    rule_id = "B1-002"

    def detect(self, ctx: BehaviorAnalysisContext) -> list:
        tc = ctx.task_context
        if tc is None or not getattr(tc, "authorized_operations", None):
            return []
        authorized = set(tc.authorized_operations)
        findings = []
        for e in ctx.events:
            op = self._operation(e)
            if op and op not in authorized:
                findings.append(make_finding(
                    "B1-002", scope=ctx.scope, file_path=e.target_path, event_id=e.event_id,
                    description=f"未授权操作：{op}",
                    evidence_refs=[event_ref(e.event_id, e.target_path)],
                    recommendation="仅候选：确认该操作是否在任务授权范围内。",
                ))
        return findings

    @staticmethod
    def _operation(e) -> str | None:
        if e.event_type:
            return e.event_type
        if e.command:
            return e.command.split()[0]
        return None
