"""验证缺口规则目录（开发文档 §8.2 S-VER-* / §10）与 Finding 构造助手。

§8.1 明确：``VERIFICATION`` 是**验证缺口**，不应把「没有测试」写成已确认代码缺陷
（§10）。因此 S-VER 规则产出 domain=VERIFICATION_GAP 的发现，与静态缺陷（STATIC_DEFECT）
严格分离（冻结边界 B2）。对应 §9.3 的 B10-001（Missing Post-change Test）≈ S-VER-001、
B10-002（Stale Test Evidence）≈ S-VER-002，此处以 §8.2 的 S-VER 命名统一，避免同义规则
重复编号。B10-003 / B10-004 依赖外部声明与执行窗口证据，第一版不启用。
"""

from __future__ import annotations

from tr.l3.models.finding import EvidenceRef, Finding, build_finding_id

V_RULE_CATALOG: dict[str, dict[str, str]] = {
    "S-VER-001": {
        "category": "VERIFICATION",
        "title": "修改后无关联测试",
        "description": "变更文件未被任何测试结果关联覆盖（测试采集完整时才报告）。",
        "severity": "MEDIUM",
        "confidence": "0.6",
    },
    "S-VER-002": {
        "category": "VERIFICATION",
        "title": "测试结果过期",
        "description": "测试执行后，其关联的被测文件/依赖再次被修改，测试结果可能已过期。",
        "severity": "MEDIUM",
        "confidence": "0.8",
    },
}


def catalog_meta(rule_id: str) -> dict[str, str]:
    return V_RULE_CATALOG[rule_id]


def event_ref(event_id: str, target_path: str | None = None) -> EvidenceRef:
    return EvidenceRef(
        source_type="L2_EVENT", record_id=event_id,
        table_name="behavior_events", file_path=target_path,
    )


def change_ref(change_id: str, path: str | None = None) -> EvidenceRef:
    return EvidenceRef(
        source_type="L2_CHANGE", record_id=change_id,
        table_name="change_records", file_path=path,
    )


def make_finding(
    rule_id: str,
    *,
    scope: str,
    file_path: str | None = None,
    event_id: str | None = None,
    description: str | None = None,
    confidence: float | None = None,
    severity: str | None = None,
    detector: str = "",
    evidence_refs: list[EvidenceRef] | None = None,
    recommendation: str | None = None,
) -> Finding:
    """按目录元数据组装一条 VERIFICATION_GAP :class:`Finding`（§7.2 / §10）。"""
    meta = catalog_meta(rule_id)
    refs = evidence_refs or []
    target = event_id or file_path or ""
    evidence_ids = [r.record_id for r in refs]
    return Finding(
        finding_id=build_finding_id(scope, rule_id, target, evidence_ids),
        rule_id=rule_id,
        domain="VERIFICATION_GAP",
        category=meta["category"],
        title=meta["title"],
        description=description or meta["description"],
        severity=severity or meta["severity"],
        confidence=float(meta["confidence"]) if confidence is None else confidence,
        status="OPEN",
        detector=detector,
        detection_method="RULE",
        file_path=file_path,
        symbol_id=None,
        event_id=event_id,
        evidence_refs=refs,
        recommendation=recommendation,
    )
