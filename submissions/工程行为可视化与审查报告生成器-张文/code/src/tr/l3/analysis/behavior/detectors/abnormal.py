"""B6-001 异常工具调用密度、B7-001 非预期进程退出码、B8-001 短时间文件批量变化
（§9.2 B6 ABNORMAL / B7 PROCESS / B8 FILESYSTEM）。

§9.4 分级：高频调用只说明行为密集、子进程异常退出需结合上下文，均不作危险定性，
severity 保持 LOW / MEDIUM、confidence 中等。
"""

from __future__ import annotations

from ies.l2.enums import SourceChannel
from tr.l3.analysis.behavior._time import max_window_count
from tr.l3.analysis.behavior.base import BehaviorAnalysisContext
from tr.l3.analysis.behavior.catalog import change_ref, event_ref, make_finding


class AbnormalToolBurstDetector:
    rule_id = "B6-001"

    def detect(self, ctx: BehaviorAnalysisContext) -> list:
        cfg = ctx.thresholds.get("abnormal_tool_burst", {})
        window = cfg.get("window_seconds", 60)
        max_calls = cfg.get("max_calls", 40)

        calls = [e for e in ctx.events if e.command]
        count = max_window_count(calls, lambda e: e.occurred_at, window)
        if count <= max_calls:
            return []
        return [make_finding(
            "B6-001", scope=ctx.scope,
            description=f"{window}s 窗口内工具调用 {count} 次（阈值 {max_calls}）",
            evidence_refs=[event_ref(e.event_id, e.target_path) for e in calls],
            recommendation="仅说明调用密度异常，需结合任务上下文判断是否合理。",
        )]


class UnexpectedProcessExitDetector:
    rule_id = "B7-001"

    def detect(self, ctx: BehaviorAnalysisContext) -> list:
        cfg = ctx.thresholds.get("process_exit", {})
        allowed = set(cfg.get("allowed_codes", [0]))
        findings = []
        for e in ctx.events:
            if e.source_channel != SourceChannel.PROCESS:
                continue
            # §23.2：None / -1 是「无法确认退出码」（平台边界能力缺失），不是执行失败
            # 证据，不触发 B7-001；仅真实、可确认的非零退出码参与判断。不要用
            # ``exit_code < 0`` 一刀切（其它负数在部分平台可能具真实终止语义）。
            if e.exit_code is None or e.exit_code == -1:
                continue
            if e.exit_code not in allowed:
                findings.append(make_finding(
                    "B7-001", scope=ctx.scope, file_path=e.target_path, event_id=e.event_id,
                    description=f"进程退出码 {e.exit_code} 不在允许集合 {sorted(allowed)}",
                    evidence_refs=[event_ref(e.event_id, e.target_path)],
                    recommendation="结合命令与进程角色判断该退出码是否异常。",
                ))
        return findings


class UnusualFileBurstDetector:
    rule_id = "B8-001"

    def detect(self, ctx: BehaviorAnalysisContext) -> list:
        cfg = ctx.thresholds.get("unusual_file_burst", {})
        window = cfg.get("window_seconds", 60)
        min_count = cfg.get("min_count", 10)

        count = max_window_count(ctx.changes, lambda c: c.observed_at, window)
        if count < min_count:
            return []
        return [make_finding(
            "B8-001", scope=ctx.scope,
            description=f"{window}s 窗口内文件变化 {count} 次（阈值 {min_count}）",
            evidence_refs=[change_ref(c.change_id, ctx.node_path.get(c.node_id))
                           for c in ctx.changes],
            recommendation="仅说明变化密集，需判断是否与任务范围一致。",
        )]
