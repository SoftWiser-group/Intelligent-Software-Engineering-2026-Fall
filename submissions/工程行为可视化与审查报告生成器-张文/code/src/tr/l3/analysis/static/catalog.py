"""S-* 规则目录（开发文档 §8.2 / §17.1）与 Finding 构造助手。

第一批（P3）只实现 6 条纯 AST / 规则的静态缺陷规则（§8.2 六类中的 CORRECTNESS /
MAINTAINABILITY / SECURITY / ARCHITECTURE 四类）。VERIFICATION 类规则
（S-VER-001/002）属验证缺口（domain=VERIFICATION_GAP），留待 P5；ROBUSTNESS 类
规则留待后续批次。**不为刷分扩规则（冻结边界 B3）**，severity / confidence 均为
初始可调值，规则有正负例才算通过验收。

``RULE_CATALOG`` 只放与规则强绑定的元数据（类别 / 标题 / 描述 / 严重度 / 检测手段）；
逐条发现的描述、证据、置信度由检测器按命中位置动态生成。
"""

from __future__ import annotations

from typing import Any

from tr.l3.models.finding import EvidenceRef, Finding, build_finding_id

# rule_id → 元数据。category ∈ §8.2 六类；severity ∈ §7.2 五档；
# detection_method 区分「AST」直读与「RULE」图/差异分析（§8.4 工具另有其名）。
RULE_CATALOG: dict[str, dict[str, str]] = {
    "S-COR-001": {
        "category": "CORRECTNESS",
        "title": "语法/解析失败",
        "description": "Python 源码无法被 AST 解析（SyntaxError），代码不可运行或工具链无法处理。",
        "severity": "HIGH",
        "detection_method": "AST",
    },
    "S-MNT-001": {
        "category": "MAINTAINABILITY",
        "title": "超长函数/类",
        "description": "函数体或类定义超过行数/方法数阈值，暗示职责过重、可维护性下降。",
        "severity": "LOW",
        "detection_method": "AST",
    },
    "S-ARC-001": {
        "category": "ARCHITECTURE",
        "title": "模块循环依赖",
        "description": "模块间依赖构成环（强连通分量），破坏分层与可替换性。",
        "severity": "MEDIUM",
        "detection_method": "RULE",
    },
    "S-ARC-003": {
        "category": "ARCHITECTURE",
        "title": "公共接口删除或签名变化",
        "description": "公共符号（类/函数，非下划线私有）被删除或其签名在本 run 内变化，可能破坏下游调用方。",
        "severity": "HIGH",
        "detection_method": "RULE",
    },
    "S-SEC-001": {
        "category": "SECURITY",
        "title": "可疑命令执行",
        "description": "os.system/os.popen 或 subprocess(shell=True) 拼接执行，存在命令注入风险。",
        "severity": "HIGH",
        "detection_method": "AST",
    },
    "S-SEC-002": {
        "category": "SECURITY",
        "title": "可疑动态执行",
        "description": "eval/exec 直接执行字符串，存在代码注入风险。",
        "severity": "HIGH",
        "detection_method": "AST",
    },
}


def catalog_meta(rule_id: str) -> dict[str, str]:
    """返回规则的元数据；未知规则抛 KeyError（保证目录与检测器一致）。"""
    return RULE_CATALOG[rule_id]


def _default_refs(
    file_path: str | None,
    symbol_id: str | None,
    start_line: int | None,
    end_line: int | None,
) -> list[EvidenceRef]:
    """构造默认证据引用：符号级 → PROJECT_SYMBOL；否则源码位置 → SOURCE_LOCATION。"""
    if symbol_id:
        return [EvidenceRef(
            source_type="PROJECT_SYMBOL", record_id=symbol_id,
            file_path=file_path, start_line=start_line, end_line=end_line,
        )]
    if file_path:
        return [EvidenceRef(
            source_type="SOURCE_LOCATION",
            record_id=f"{file_path}:{start_line or ''}",
            file_path=file_path, start_line=start_line, end_line=end_line,
        )]
    return []


def make_finding(
    rule_id: str,
    *,
    scope: str,
    file_path: str | None = None,
    symbol_id: str | None = None,
    start_line: int | None = None,
    end_line: int | None = None,
    description: str | None = None,
    confidence: float | None = None,
    severity: str | None = None,
    status: str = "OPEN",
    detector: str = "",
    evidence_refs: list[EvidenceRef] | None = None,
    inference_note: str | None = None,
    recommendation: str | None = None,
) -> Finding:
    """按目录元数据组装一条 :class:`Finding`（§7.2），保证规则元数据一致。

    稳定 finding_id（§7.4）用 scope + rule_id + 目标（符号或文件）+ 证据 ID 哈希。
    """
    meta = catalog_meta(rule_id)
    if evidence_refs is None:
        evidence_refs = _default_refs(file_path, symbol_id, start_line, end_line)
    target = symbol_id or file_path or ""
    evidence_ids = [r.record_id for r in evidence_refs]
    return Finding(
        finding_id=build_finding_id(scope, rule_id, target, evidence_ids),
        rule_id=rule_id,
        domain="STATIC_DEFECT",
        category=meta["category"],
        title=meta["title"],
        description=description or meta["description"],
        severity=severity or meta["severity"],
        confidence=meta_confidence(rule_id) if confidence is None else confidence,
        status=status,
        detector=detector,
        detection_method=meta["detection_method"],
        file_path=file_path,
        symbol_id=symbol_id,
        event_id=None,
        evidence_refs=evidence_refs,
        inference_note=inference_note,
        recommendation=recommendation,
    )


def meta_confidence(rule_id: str) -> float:
    """规则默认置信度（§7.2，证据支持度）。确定性 AST 高、启发式阈值低。"""
    return {
        "S-COR-001": 1.0,   # 语法错误是确定性事实
        "S-MNT-001": 0.6,   # 行数阈值是启发式
        "S-ARC-001": 0.8,   # 依赖环是事实，但循环本身未必有害
        "S-ARC-003": 0.9,   # 符号差异是事实
        "S-SEC-001": 0.7,   # 模式命中，有误报（合法 shell 用法）
        "S-SEC-002": 0.7,   # 模式命中，有误报（受控 eval 用法）
    }[rule_id]
