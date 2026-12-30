"""Finding 归并与关联（开发文档 §11.1，★ P6）。

去重与关联只作用于 L3 产出（三类领域 Finding），**不触碰 L2 原始风险**
（§11.1 规则 3：L2 风险保留为原始来源，不覆盖、不参与去重）。

规则（§11.1）：
1. **精确重复归并**：同一 ``finding_id``（范围+规则+目标+证据集相同）只保留一条，
   合并 ``related_finding_ids`` 与 ``evidence_refs``；
2. **根因关联**：不同规则、但落在同一根因目标（symbol → event → file 优先级）
   上的发现，互为 ``related_finding_ids``；不跨领域合并（冻结边界 B2）；
3. 不做标题/文本相似度去重（避免误并两个无关但描述相近的问题）。
"""

from __future__ import annotations

from collections import defaultdict

from tr.l3.models.finding import EvidenceRef, Finding


def _union(a: list[str], b: list[str]) -> list[str]:
    return sorted(set(a) | set(b))


def _dedup_evidence(refs: list[EvidenceRef]) -> list[EvidenceRef]:
    """按 (source_type, record_id) 去重证据引用，保持首次出现顺序。"""
    seen: set[tuple[str, str]] = set()
    out: list[EvidenceRef] = []
    for r in refs:
        key = (r.source_type, r.record_id)
        if key not in seen:
            seen.add(key)
            out.append(r)
    return out


def _root_key(f: Finding) -> tuple[str, str] | None:
    """同一「根因目标」的判据（优先级 symbol → event → file）。

    文件级是保守分组：同文件不同规则视为潜在同根，交由 P7（LLM）进一步
    精确归因，第一版不擅自合并。
    """
    if f.symbol_id:
        return ("symbol", f.symbol_id)
    if f.event_id:
        return ("event", f.event_id)
    if f.file_path:
        return ("file", f.file_path)
    return None


class FindingNormalizer:
    """对 L3 发现的去重与根因关联（§11.1）。"""

    @staticmethod
    def dedup(findings: list[Finding]) -> list[Finding]:
        """精确重复归并（§11.1 规则 1）。原地合并，返回去重后的列表。"""
        by_id: dict[str, Finding] = {}
        for f in findings:
            existing = by_id.get(f.finding_id)
            if existing is None:
                by_id[f.finding_id] = f
                continue
            existing.related_finding_ids = _union(
                existing.related_finding_ids, f.related_finding_ids)
            existing.evidence_refs = _dedup_evidence(
                list(existing.evidence_refs) + list(f.evidence_refs))
        return list(by_id.values())

    @staticmethod
    def link_related(findings: list[Finding]) -> list[Finding]:
        """根因关联（§11.1 规则 2）：不同规则、同一根因目标互为 related。"""
        groups: dict[tuple[str, str], list[Finding]] = defaultdict(list)
        for f in findings:
            key = _root_key(f)
            if key is not None:
                groups[key].append(f)

        for fs in groups.values():
            rule_ids = {f.rule_id for f in fs}
            if len(rule_ids) < 2:
                continue  # 只有一个规则，无跨规则关联
            for f in fs:
                others = [g.finding_id for g in fs if g.rule_id != f.rule_id]
                f.related_finding_ids = _union(f.related_finding_ids, others)
        return findings

    @staticmethod
    def normalize(findings: list[Finding]) -> list[Finding]:
        """去重 + 关联（§11.1）。"""
        return FindingNormalizer.link_related(FindingNormalizer.dedup(findings))
