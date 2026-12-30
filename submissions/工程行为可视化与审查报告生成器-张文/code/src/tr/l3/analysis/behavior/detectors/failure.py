"""B5-001 重复命令失败 与 B5-002 无效修改循环（§9.2 B5 REPEATED_FAILURE）。"""

from __future__ import annotations

from collections import defaultdict

from tr.l3.analysis.behavior._time import max_window_count
from tr.l3.analysis.behavior.base import BehaviorAnalysisContext
from tr.l3.analysis.behavior.catalog import change_ref, event_ref, make_finding


class RepeatedCommandFailureDetector:
    rule_id = "B5-001"

    def detect(self, ctx: BehaviorAnalysisContext) -> list:
        cfg = ctx.thresholds.get("repeated_failure", {})
        window = cfg.get("window_seconds", 120)
        min_count = cfg.get("min_count", 3)

        # 失败：有 command 且 exit_code 非 0（明确的非零退出）。
        failures = [e for e in ctx.events
                    if e.command and e.exit_code not in (0, None)]

        groups: dict[tuple[str, str], list] = defaultdict(list)
        for e in failures:
            groups[(e.command, e.target_path or "")].append(e)

        findings = []
        for (cmd, target), evs in groups.items():
            count = max_window_count(evs, lambda e: e.occurred_at, window)
            if count >= min_count:
                findings.append(make_finding(
                    "B5-001", scope=ctx.scope, file_path=target or None,
                    description=f"命令 {cmd!r} 对 {target or '(无目标)'} 在 {window}s 内连续失败 {count} 次（阈值 {min_count}）",
                    evidence_refs=[event_ref(e.event_id, e.target_path) for e in evs],
                    recommendation="检查命令为何反复失败，避免无意义重试。",
                ))
        return findings


class NoopModificationLoopDetector:
    rule_id = "B5-002"

    def detect(self, ctx: BehaviorAnalysisContext) -> list:
        cfg = ctx.thresholds.get("noop_loop", {})
        min_count = cfg.get("min_count", 3)

        noops = [c for c in ctx.changes if self._is_noop(c)]
        by_path: dict[str, list] = defaultdict(list)
        for c in noops:
            by_path[ctx.node_path.get(c.node_id, "")].append(c)

        findings = []
        for path, cs in by_path.items():
            if len(cs) >= min_count:
                findings.append(make_finding(
                    "B5-002", scope=ctx.scope, file_path=path or None,
                    description=f"{path or '(未定位)'} 被无效修改 {len(cs)} 次（空 Diff，阈值 {min_count}）",
                    evidence_refs=[change_ref(c.change_id, path) for c in cs],
                    recommendation="检查是否陷入「改动后内容不变」的无效循环。",
                ))
        return findings

    @staticmethod
    def _is_noop(c) -> bool:
        if c.before_hash and c.after_hash and c.before_hash == c.after_hash:
            return True
        return c.lines_added == 0 and c.lines_deleted == 0
