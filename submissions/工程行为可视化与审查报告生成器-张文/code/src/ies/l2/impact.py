"""ImpactMapper：把修改事实映射到受影响方（IMPACT 关联，静态推断）。

依据 §9.4 P2.5：对每条 ChangeRecord，用**文件级依赖图**（谁导入被改文件）与
**符号级调用图**（谁调用被改符号）求受影响方，产出 ``mapping_type=IMPACT`` 的
关联（``relation_type="IMPACTS"``）。IMPACT 是「静态依赖 + 规则推断」的潜在
影响，``mapping_status=INFERRED``、``confidence`` 标注静态推断，不冒充已确认
事实（§5.8.4）；SEMANTIC 关联不在本轮（LLM 语义分析留待后续）。

不反写事实：即使关联判错也不影响 change / event / structure 原始记录。
"""

from __future__ import annotations

from collections import defaultdict

from ies.l2.enums import (
    ChangeType,
    DetectionMethod,
    MappingMethod,
    MappingStatus,
    MappingType,
    RiskCategory,
    RiskSeverity,
    RiskStatus,
)
from ies.l2.models import (
    ChangeRecord,
    MappingRecord,
    ProjectSymbol,
    RiskRecord,
    utcnow_iso,
)
from ies.l2.structure import relative_path_from_node_id

REL_IMPACTS = "IMPACTS"
REL_INTERFACE_CHANGED = "INTERFACE_CHANGED"

# 一条修改的受影响方数量达到该阈值即判为「高影响修改」（§3.2 高影响变更）。
HIGH_IMPACT_THRESHOLD = 3


def _impact_id(source_ref: str, target_ref: str) -> str:
    return f"map:{source_ref}:{target_ref}"


def build_symbol_index(
    symbols: list[ProjectSymbol],
) -> dict[str, list[ProjectSymbol]]:
    """按 qualified_name 建立符号索引（同名符号跨文件时保留全部候选）。"""
    index: dict[str, list[ProjectSymbol]] = defaultdict(list)
    for s in symbols:
        index[s.qualified_name].append(s)
    return dict(index)


class ImpactMapper:
    """把修改事实映射到受影响方。

    用法：:

        ImpactMapper().map_change(
            change, affected_symbols,
            target_snapshot_id="snap-final",
            dependency_graph=dep_graph, call_graph=call_graph,
            symbols_by_qualified_name=index,
        )
    """

    def map_change(
        self,
        change: ChangeRecord,
        affected_symbols: list[ProjectSymbol],
        *,
        target_snapshot_id: str,
        dependency_graph=None,
        call_graph=None,
        symbols_by_qualified_name: dict[str, list[ProjectSymbol]] | None = None,
    ) -> list[MappingRecord]:
        """求一条修改事实的受影响方，返回 IMPACT 关联列表（可为空）。

        ``affected_symbols`` 是被改符号（由 ChangeMapper 的 PHYSICAL 映射给出）；
        ``target_snapshot_id`` 是受影响方所在的快照（依赖方/调用方在最终态中）。
        """
        # by_target 以目标引用去重（同一 change 经不同被改符号命中同一调用方）。
        by_target: dict[str, MappingRecord] = {}

        # 文件级：导入被改文件的依赖方受影响。
        if dependency_graph is not None:
            path = relative_path_from_node_id(change.node_id)
            for dep in sorted(dependency_graph.dependents_of(path)):
                node_id = f"node:{target_snapshot_id}:{dep}"
                by_target[node_id] = self._impact(
                    change,
                    target_node_id=node_id,
                    rationale=f"依赖方 {dep} 导入被改文件 {path}",
                )

        # 符号级：调用被改符号的调用方受影响。
        if call_graph is not None and affected_symbols:
            for sym in affected_symbols:
                for caller_qname in sorted(call_graph.callers_of(sym.qualified_name)):
                    candidates = (symbols_by_qualified_name or {}).get(caller_qname, [])
                    for target in candidates:
                        by_target[target.symbol_id] = self._impact(
                            change,
                            target_symbol_id=target.symbol_id,
                            rationale=f"{caller_qname} 调用被改符号 {sym.qualified_name}",
                        )

        return list(by_target.values())

    def _impact(
        self,
        change: ChangeRecord,
        *,
        target_node_id: str | None = None,
        target_symbol_id: str | None = None,
        rationale: str,
    ) -> MappingRecord:
        target = target_node_id or target_symbol_id
        return MappingRecord(
            mapping_id=_impact_id(change.change_id, target),
            project_id=change.project_id,
            source_change_id=change.change_id,
            target_node_id=target_node_id,
            target_symbol_id=target_symbol_id,
            mapping_type=MappingType.IMPACT,
            relation_type=REL_IMPACTS,
            mapping_status=MappingStatus.INFERRED,
            confidence=0.6,
            method=MappingMethod.RULE,
            rationale=rationale,
        )


def map_impacts(
    changes: list[ChangeRecord],
    physical_mappings: list[MappingRecord],
    *,
    symbols: list[ProjectSymbol],
    target_snapshot_id: str,
    dependency_graph=None,
    call_graph=None,
) -> list[MappingRecord]:
    """对一批 change + 其 PHYSICAL 映射产出 IMPACT 映射（demo / dsh 共用接线）。

    从 PHYSICAL 映射的 ``target_symbol_id`` 反查被改符号，再按依赖图 / 调用图
    求受影响方。``symbols`` 需含 final（被改符号）与 base（已删符号）两池；
    但调用方只存在于最终态，故「调用方名 → 符号」解析仅用 ``target_snapshot_id``
    的符号，避免同名符号同时解析出 base / final 两个候选。
    """
    sym_by_id = {s.symbol_id: s for s in symbols}
    caller_symbols = [s for s in symbols if s.snapshot_id == target_snapshot_id]
    index = build_symbol_index(caller_symbols)
    physical_by_change: dict[str, list[MappingRecord]] = defaultdict(list)
    for m in physical_mappings:
        if m.source_change_id:
            physical_by_change[m.source_change_id].append(m)

    mapper = ImpactMapper()
    out: list[MappingRecord] = []
    for ch in changes:
        affected = [
            sym_by_id[m.target_symbol_id]
            for m in physical_by_change.get(ch.change_id, [])
            if m.target_symbol_id and m.target_symbol_id in sym_by_id
        ]
        out += mapper.map_change(
            ch,
            affected,
            target_snapshot_id=target_snapshot_id,
            dependency_graph=dependency_graph,
            call_graph=call_graph,
            symbols_by_qualified_name=index,
        )
    return out


# ---------------------------------------------------------------------------
# §3.2 工程风险影响提示（P2.5 补充）：接口变更 / 高影响变更 / 破坏依赖。
# ---------------------------------------------------------------------------


def _interface_id(source_change_id: str, target_ref: str) -> str:
    return f"map:iface:{source_change_id}:{target_ref}"


def _interface_changed(change: ChangeRecord) -> bool:
    """判断一条 MODIFIED 修改是否落在函数/类签名行（§3.2 非预期接口变更）。

    只看 unified diff 中被删除（``-``）的签名行：只有「删除了 def/class 签名」
    才意味着既有接口契约被改写（删除符号或改签名）；纯新增 ``+def`` 是加新符号，
    不构成接口变更。
    """
    if change.change_type is not ChangeType.MODIFIED:
        return False
    diff = (change.metadata or {}).get("unified_diff", "")
    for line in diff.splitlines():
        if line.startswith(("---", "+++", "@@")):
            continue
        if not line.startswith("-"):
            continue
        code = line[1:].lstrip()
        if code.startswith(("def ", "async def ", "class ")):
            return True
    return False


def _interface_mapping(
    change: ChangeRecord,
    *,
    target_node_id: str | None = None,
    target_symbol_id: str | None = None,
) -> MappingRecord:
    target = target_node_id or target_symbol_id
    return MappingRecord(
        mapping_id=_interface_id(change.change_id, target),
        project_id=change.project_id,
        source_change_id=change.change_id,
        target_node_id=target_node_id,
        target_symbol_id=target_symbol_id,
        mapping_type=MappingType.IMPACT,
        relation_type=REL_INTERFACE_CHANGED,
        mapping_status=MappingStatus.INFERRED,
        confidence=0.7,
        method=MappingMethod.DIFF,
        rationale="函数/类签名行发生变化，接口契约可能改变",
    )


def map_interface_changes(
    changes: list[ChangeRecord],
    physical_mappings: list[MappingRecord],
) -> list[MappingRecord]:
    """对落在签名行上的 MODIFIED 修改，产出 ``INTERFACE_CHANGED`` 影响映射。

    目标优先取 PHYSICAL 映射已定位到的被改符号（精确到符号）；无符号映射时退回
    文件级（``target_node_id = change.node_id``）。与 ``map_impacts`` 一样，
    判断不反写 change / symbol 原始事实。
    """
    physical_by_change: dict[str, list[MappingRecord]] = defaultdict(list)
    for m in physical_mappings:
        if m.source_change_id:
            physical_by_change[m.source_change_id].append(m)

    out: list[MappingRecord] = []
    for change in changes:
        if not _interface_changed(change):
            continue
        targets = sorted({
            m.target_symbol_id
            for m in physical_by_change.get(change.change_id, [])
            if m.target_symbol_id
        })
        if targets:
            for tid in targets:
                out.append(_interface_mapping(change, target_symbol_id=tid))
        else:
            out.append(_interface_mapping(change, target_node_id=change.node_id))
    return out


def _impact_targets(impact_mappings: list[MappingRecord]) -> dict[str, set[str]]:
    """把 IMPACT 映射按 source_change_id 聚合为去重目标集（node/symbol）。"""
    targets: dict[str, set[str]] = defaultdict(set)
    for m in impact_mappings:
        if m.source_change_id:
            targets[m.source_change_id].add(
                m.target_node_id or m.target_symbol_id)
    return dict(targets)


def high_impact_change_ids(
    impact_mappings: list[MappingRecord],
    *,
    threshold: int = HIGH_IMPACT_THRESHOLD,
) -> set[str]:
    """返回受影响方数量 ≥ ``threshold`` 的 change_id 集合（§3.2 高影响修改）。

    只统计去重后的目标（node/symbol），同一 change 命中同一目标多次只计一次。
    """
    return {
        cid for cid, targets in _impact_targets(impact_mappings).items()
        if len(targets) >= threshold
    }


def high_impact_risks(
    changes: list[ChangeRecord],
    impact_mappings: list[MappingRecord],
    *,
    threshold: int = HIGH_IMPACT_THRESHOLD,
    observed_at: str | None = None,
) -> list[RiskRecord]:
    """把高影响修改升级为风险提示（§3.2 高影响变更 → 高风险提示）。

    受影响方数量 ≥ ``threshold`` 的 change 产出一条 ``ABNORMAL_BEHAVIOR / R2``
    风险，``evidence_refs`` 回链 change（M2 结构）；受影响方（依赖方 / 调用方）
    经 IMPACT 映射在 API 风险详情的 ``mappings_by_type`` 中呈现，与 ``node_id``
    反向跳转到的 M1 事件共同构成跨层证据链。
    """
    observed_at = observed_at or utcnow_iso()
    change_by_id = {c.change_id: c for c in changes}
    risks: list[RiskRecord] = []
    for cid, targets in sorted(_impact_targets(impact_mappings).items()):
        if len(targets) < threshold:
            continue
        change = change_by_id.get(cid)
        if change is None:
            continue
        path = relative_path_from_node_id(change.node_id)
        risks.append(RiskRecord(
            risk_id=f"risk:{change.run_id}:high_impact:{cid}",
            project_id=change.project_id,
            run_id=change.run_id,
            change_id=cid,
            node_id=change.node_id,
            risk_category=RiskCategory.ABNORMAL_BEHAVIOR,
            severity=RiskSeverity.R2,
            status=RiskStatus.SUSPECTED,
            title="高影响修改",
            description=f"修改影响 {len(targets)} 个依赖方：{path}",
            detection_method=DetectionMethod.RULE,
            rule_id="high_impact",
            confidence=0.7,
            evidence_refs=[cid],
            first_seen_at=observed_at,
            last_seen_at=observed_at,
            dedup_key=f"high_impact:{cid}",
        ))
    return risks


def analyze_structural_risks(
    changes: list[ChangeRecord],
    *,
    symbols: list[ProjectSymbol],
    target_snapshot_id: str,
    call_graph=None,
    observed_at: str | None = None,
) -> list[RiskRecord]:
    """检测结构异常（§3.2 破坏依赖 / 孤儿引用）。

    对 DELETED 修改：若被删符号在最终态调用图里仍被调用（孤儿引用），产出一条
    ``DESTRUCTIVE_ACTION / R3`` 风险，``evidence_refs`` 回链 change + 调用方
    符号（跨层证据链）。``symbols`` 需含 base（被删符号）与 final（调用方）两池，
    由 ``snapshot_id != target_snapshot_id`` 区分。
    """
    observed_at = observed_at or utcnow_iso()
    deleted_symbols_by_file: dict[str, list[ProjectSymbol]] = defaultdict(list)
    for s in symbols:
        if s.snapshot_id != target_snapshot_id:
            deleted_symbols_by_file[s.file_node_id].append(s)
    caller_index = build_symbol_index(
        [s for s in symbols if s.snapshot_id == target_snapshot_id])

    risks: list[RiskRecord] = []
    for change in changes:
        if change.change_type is not ChangeType.DELETED:
            continue
        for sym in deleted_symbols_by_file.get(change.node_id, []):
            callers = call_graph.callers_of(sym.qualified_name) if call_graph else set()
            if not callers:
                continue
            caller_refs = [
                c.symbol_id
                for qname in sorted(callers)
                for c in caller_index.get(qname, [])
            ]
            risks.append(RiskRecord(
                risk_id=f"risk:{change.run_id}:broken_dependency:{sym.symbol_id}",
                project_id=change.project_id,
                run_id=change.run_id,
                change_id=change.change_id,
                node_id=change.node_id,
                symbol_id=sym.symbol_id,
                risk_category=RiskCategory.DESTRUCTIVE_ACTION,
                severity=RiskSeverity.R3,
                status=RiskStatus.SUSPECTED,
                title="删除符号仍被引用",
                description=(
                    f"被删符号 {sym.qualified_name} 仍被调用方引用："
                    + ", ".join(sorted(callers))
                ),
                detection_method=DetectionMethod.RULE,
                rule_id="broken_dependency",
                confidence=0.8,
                evidence_refs=[change.change_id, *caller_refs],
                first_seen_at=observed_at,
                last_seen_at=observed_at,
                dedup_key=f"broken_dependency:{sym.symbol_id}",
            ))
    return risks
