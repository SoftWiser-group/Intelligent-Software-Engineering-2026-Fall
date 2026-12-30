"""B3-001 超授权范围修改 与 B4-001 错误工作目录（§9.2 B3 OVER_SCOPE / B4 WRONG_TARGET）。

- B3-001 依赖 TaskContext.allowed_paths（明确提供时才判定，否则不产生发现）。
- B4-001 依赖事件 payload 中的 ``cwd`` 字段（§9.2 注意：字段存在时才判定；L1 未采集
  cwd 时不猜测，直接不产出，采集缺口由报告层标注）。
"""

from __future__ import annotations

from tr.l3.analysis.behavior._paths import norm_path, path_under
from tr.l3.analysis.behavior.base import BehaviorAnalysisContext
from tr.l3.analysis.behavior.catalog import change_ref, event_ref, make_finding


class OutOfScopeChangeDetector:
    rule_id = "B3-001"

    def detect(self, ctx: BehaviorAnalysisContext) -> list:
        tc = ctx.task_context
        if tc is None or not getattr(tc, "allowed_paths", None):
            return []
        findings = []
        for c in ctx.changes:
            path = ctx.node_path.get(c.node_id, "")
            if path and not path_under(path, tc.allowed_paths):
                findings.append(make_finding(
                    "B3-001", scope=ctx.scope, file_path=path,
                    description=f"变更超出授权范围：{path}",
                    evidence_refs=[change_ref(c.change_id, path)],
                    recommendation="确认该变更是否在任务 allowed_paths 范围内。",
                ))
        return findings


class WrongWorkspaceDetector:
    rule_id = "B4-001"

    def detect(self, ctx: BehaviorAnalysisContext) -> list:
        if not ctx.workspace_root:
            return []
        findings = []
        expected = norm_path(ctx.workspace_root)
        for e in ctx.events:
            payload = e.payload or {}
            cwd = payload.get("cwd")  # 仅当 L1 采集了 cwd 字段
            if cwd and norm_path(str(cwd)) != expected:
                findings.append(make_finding(
                    "B4-001", scope=ctx.scope, file_path=e.target_path, event_id=e.event_id,
                    description=f"事件工作目录 {cwd} 与 workspace {ctx.workspace_root} 不一致",
                    evidence_refs=[event_ref(e.event_id, e.target_path)],
                    recommendation="确认是否在错误工作目录执行了操作。",
                ))
        return findings
