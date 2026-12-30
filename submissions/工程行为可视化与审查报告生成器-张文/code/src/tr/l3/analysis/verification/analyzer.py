"""验证证据适用性分析器（开发文档 §10，★ P5）。

从 L2 测试事件（``source_channel=TEST_RUNNER``）提取 :class:`TestResult`，按 §10.2
判定适用性，并产出 VERIFICATION_GAP 发现（§8.2 S-VER-001 / S-VER-002）。

适用性判定（第一版）：
- ``UNAVAILABLE``：没有测试事件（data_status.tests=UNAVAILABLE）；
- ``UNCERTAIN``：无法从测试命令/目标解析覆盖范围（§10.3 优先级 3，不宣称完整覆盖）；
- ``STALE``：测试之后，其关联文件出现后续修改（§10.3 优先级 1 关联）；
- ``VALID``：未发现后续修改，证据足够（仅表示「未见过期」，不等于「覆盖充分/无缺陷」，§10.2）。

关联策略（§10.3）：第一版只做优先级 1（测试命令/目标明确关联的文件）；依赖图/调用图
反向可达（优先级 2）留待后续。L2 事件无独立 start/finish，``started_at=occurred_at``、
``finished_at=observed_at``，STALE 比较以 ``occurred_at`` 为测试执行时间。
"""

from __future__ import annotations

import re
from datetime import datetime

from ies.l2.enums import SourceChannel
from tr.l3.analysis.verification.catalog import change_ref, event_ref, make_finding
from tr.l3.analysis.verification.context import VerificationContext, VerificationResult
from tr.l3.models.verification import Applicability, TestOutcome, TestResult

_PY_PATH_RE = re.compile(r"([\w./\\-]+\.py)")


def _parse(ts: str | None) -> datetime | None:
    if not ts:
        return None
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except (ValueError, TypeError):
        return None


def _norm(p: str | None) -> str:
    return (p or "").replace("\\", "/").rstrip("/")


def _touches(path: str, affected: str) -> bool:
    p, a = _norm(path), _norm(affected)
    if not p or not a:
        return False
    return p == a or p.startswith(a + "/") or a.startswith(p + "/")


class VerificationAnalyzer:
    def run(self, context: VerificationContext) -> VerificationResult:
        test_events = [e for e in context.events
                       if e.source_channel == SourceChannel.TEST_RUNNER]
        if not test_events:
            return VerificationResult(data_status={"tests": "UNAVAILABLE"})

        results: list[TestResult] = []
        stale_by_test: dict[str, list] = {}
        has_unparsed = False
        for e in test_events:
            # §23.4：summary_parsed=false 表示测试命令执行了但结果数量未解析。
            if (e.payload or {}).get("summary_parsed") is False:
                has_unparsed = True
            affected = self._affected_files(e)
            applicability, reason, stale = self._assess(
                e, affected, context.changes, context.node_path)
            stale_by_test[e.event_id] = stale
            results.append(TestResult(
                test_id=e.event_id,
                run_id=context.scope,
                command=e.command,
                started_at=e.occurred_at,
                finished_at=e.observed_at,
                outcome=self._outcome(e),
                exit_code=e.exit_code,
                affected_files=affected,
                snapshot_binding=context.snapshot_binding,
                applicability=applicability,
                applicability_reason=reason,
                evidence_refs=[event_ref(e.event_id, e.target_path)],
            ))

        findings = self._findings(context, results, stale_by_test)
        # §23.4：存在未解析数量的测试事件时降级为 PARTIAL（不宣称完整可用）。
        return VerificationResult(
            test_results=results, findings=findings,
            data_status={"tests": "PARTIAL" if has_unparsed else "AVAILABLE"},
        )

    # --- 关联（§10.3） ---

    @staticmethod
    def _affected_files(e) -> list[str]:
        files = [m.replace("\\", "/") for m in _PY_PATH_RE.findall(e.command or "")]
        if e.target_path:
            files.append(_norm(e.target_path))
        seen: set[str] = set()
        out: list[str] = []
        for f in files:
            if f and f not in seen:
                seen.add(f)
                out.append(f)
        return out

    # --- 适用性（§10.2） ---

    def _assess(self, e, affected: list[str], changes: list, node_path: dict[str, str]):
        if not affected:
            return Applicability.UNCERTAIN, "无法解析测试覆盖范围，保守标记 UNCERTAIN", []

        test_ts = _parse(e.occurred_at)
        stale = []
        for c in changes:
            path = node_path.get(c.node_id, "")
            if not path or not any(_touches(path, a) for a in affected):
                continue
            cts = _parse(c.observed_at)
            if cts is not None and test_ts is not None and cts > test_ts:
                stale.append(c)

        if stale:
            names = ", ".join(node_path.get(c.node_id, "") for c in stale[:3])
            return Applicability.STALE, f"测试后 {len(stale)} 处相关文件被修改（{names}）", stale
        return Applicability.VALID, "测试后未发现相关被测文件被后续修改", []

    @staticmethod
    def _outcome(e) -> TestOutcome:
        if e.exit_code == 0:
            return TestOutcome.PASS
        if e.exit_code is not None and e.exit_code != 0:
            return TestOutcome.FAIL
        et = (e.event_type or "").lower()
        if "error" in et:
            return TestOutcome.ERROR
        if "fail" in et:
            return TestOutcome.FAIL
        if "pass" in et or "success" in et or "completed" in et:
            return TestOutcome.PASS
        return TestOutcome.UNKNOWN

    # --- VERIFICATION_GAP 发现 ---

    def _findings(self, context, results: list[TestResult], stale_by_test) -> list:
        findings = []
        for r in results:
            if r.applicability != Applicability.STALE:
                continue
            stale = stale_by_test.get(r.test_id, [])
            refs = [event_ref(r.test_id, r.affected_files[0] if r.affected_files else None)]
            refs += [change_ref(c.change_id, context.node_path.get(c.node_id)) for c in stale]
            findings.append(make_finding(
                "S-VER-002", scope=context.scope, event_id=r.test_id,
                file_path=r.affected_files[0] if r.affected_files else None,
                description=f"测试 {r.test_id} 结果已过期：{r.applicability_reason}",
                evidence_refs=refs,
                recommendation="重新运行该测试，获取对应最新代码的结果。",
            ))

        # S-VER-001：仅当至少一个测试能解析出覆盖范围时才报告「无关联测试」（§9.4）。
        covered: set[str] = set()
        for r in results:
            covered.update(r.affected_files)
        if covered:
            for c in context.changes:
                path = context.node_path.get(c.node_id, "")
                if path and not any(_touches(path, a) for a in covered):
                    findings.append(make_finding(
                        "S-VER-001", scope=context.scope, file_path=path,
                        description=f"变更 {path} 无关联测试覆盖",
                        evidence_refs=[change_ref(c.change_id, path)],
                        recommendation="为修改补充测试，或确认该变更无需测试覆盖。",
                    ))
        return findings
