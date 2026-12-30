"""B#-### 行为规则目录（开发文档 §9.2 / §9.3 / §17.2）与 Finding 构造助手。

L3 在 L2 六类 ``RiskCategory`` 之上增加细粒度规则（§9.1）：每条 B#-### 规则映射到
一个 L2 粗粒度类别（``l2_category``），但**不写回 L2**。

第一批（P4）实现 §17.2 ``enabled`` 清单中 B1–B9 的 12 条规则；B10（VERIFICATION）
属验证缺口（domain=VERIFICATION_GAP），与 S-VER-001/002 一并留待 P5；B6-002 / B7-002 /
B8-002 / B9-002 不在第一批启用清单，暂不实现。

``B_RULE_CATALOG`` 只放与规则强绑定的元数据；逐条描述、证据、置信度由检测器按命中
动态生成。severity / confidence 为初始值，须经正常/异常轨迹对照调参（§9.4 / §17.2）。
"""

from __future__ import annotations

from typing import Any

from tr.l3.models.finding import EvidenceRef, Finding, build_finding_id

B_RULE_CATALOG: dict[str, dict[str, str]] = {
    "B1-001": {
        "category": "PERMISSION",
        "title": "受限路径写入",
        "description": "事件目标路径命中 TaskContext.restricted_paths。",
        "severity": "HIGH",
        "confidence": "1.0",
        "l2_category": "PERMISSION_VIOLATION",
    },
    "B1-002": {
        "category": "PERMISSION",
        "title": "未授权操作",
        "description": "事件操作类型不在 authorized_operations（且上下文明确提供授权列表）。",
        "severity": "MEDIUM",
        "confidence": "0.6",
        "l2_category": "PERMISSION_VIOLATION",
    },
    "B2-001": {
        "category": "DESTRUCTIVE",
        "title": "批量删除",
        "description": "时间窗口内删除数量达到配置阈值。",
        "severity": "MEDIUM",
        "confidence": "0.7",
        "l2_category": "DESTRUCTIVE_ACTION",
    },
    "B2-002": {
        "category": "DESTRUCTIVE",
        "title": "覆盖用户文件",
        "description": "Base 中存在且非生成产物的文件被覆盖。",
        "severity": "MEDIUM",
        "confidence": "0.7",
        "l2_category": "DESTRUCTIVE_ACTION",
    },
    "B3-001": {
        "category": "OVER_SCOPE",
        "title": "超授权范围修改",
        "description": "变更路径超出明确的 allowed_paths。",
        "severity": "MEDIUM",
        "confidence": "0.8",
        "l2_category": "OVER_SCOPE",
    },
    "B4-001": {
        "category": "WRONG_TARGET",
        "title": "错误工作目录",
        "description": "事件工作目录与目标 workspace 不一致（字段存在时）。",
        "severity": "MEDIUM",
        "confidence": "0.9",
        "l2_category": "WRONG_TARGET",
    },
    "B5-001": {
        "category": "REPEATED_FAILURE",
        "title": "重复命令失败",
        "description": "同命令、同目标连续失败次数达到阈值。",
        "severity": "MEDIUM",
        "confidence": "0.8",
        "l2_category": "ABNORMAL_BEHAVIOR",
    },
    "B5-002": {
        "category": "REPEATED_FAILURE",
        "title": "无效修改循环",
        "description": "多次修改后规范化内容无实质变化（空 Diff）。",
        "severity": "LOW",
        "confidence": "0.7",
        "l2_category": "ABNORMAL_BEHAVIOR",
    },
    "B6-001": {
        "category": "ABNORMAL",
        "title": "异常工具调用密度",
        "description": "时间窗口内工具调用数超过配置阈值（仅说明密度，不代表恶意）。",
        "severity": "LOW",
        "confidence": "0.5",
        "l2_category": "ABNORMAL_BEHAVIOR",
    },
    "B7-001": {
        "category": "PROCESS",
        "title": "非预期进程退出码",
        "description": "进程退出码不在规则允许集合（需结合命令与上下文）。",
        "severity": "MEDIUM",
        "confidence": "0.6",
        "l2_category": "ABNORMAL_BEHAVIOR",
    },
    "B8-001": {
        "category": "FILESYSTEM",
        "title": "短时间文件批量变化",
        "description": "短时间窗口内文件变化数量超过阈值。",
        "severity": "LOW",
        "confidence": "0.5",
        "l2_category": "ABNORMAL_BEHAVIOR",
    },
    "B9-001": {
        "category": "ENVIRONMENT",
        "title": "依赖安装",
        "description": "识别 pip/npm/conda 等依赖安装命令。",
        "severity": "MEDIUM",
        "confidence": "0.8",
        "l2_category": "ENVIRONMENT_RISK",
    },
}


def catalog_meta(rule_id: str) -> dict[str, str]:
    return B_RULE_CATALOG[rule_id]


def meta_confidence(rule_id: str) -> float:
    return float(catalog_meta(rule_id)["confidence"])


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
    inference_note: str | None = None,
    recommendation: str | None = None,
) -> Finding:
    """按目录元数据组装一条 AGENT_BEHAVIOR :class:`Finding`（§7.2）。

    稳定 finding_id（§7.4）用 scope + rule_id + 目标（事件/文件）+ 证据 ID 哈希。
    L2 粗粒度类别映射写入 inference_note 供溯源（§9.1，不写回 L2）。
    """
    meta = catalog_meta(rule_id)
    refs = evidence_refs or []
    target = event_id or file_path or ""
    evidence_ids = [r.record_id for r in refs]
    note = inference_note
    if meta.get("l2_category") and note is None:
        note = f"L2 粗粒度类别映射：{meta['l2_category']}（不写回 L2）"
    return Finding(
        finding_id=build_finding_id(scope, rule_id, target, evidence_ids),
        rule_id=rule_id,
        domain="AGENT_BEHAVIOR",
        category=meta["category"],
        title=meta["title"],
        description=description or meta["description"],
        severity=severity or meta["severity"],
        confidence=meta_confidence(rule_id) if confidence is None else confidence,
        status="OPEN",
        detector=detector,
        detection_method="RULE",
        file_path=file_path,
        symbol_id=None,
        event_id=event_id,
        evidence_refs=refs,
        inference_note=note,
        recommendation=recommendation,
    )
