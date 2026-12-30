"""证据关联：v3 EvidenceRef → 可跳转 EvidenceReference（开发文档 §11.2，★ P6）。

§11.2 要求每个证据链接都包含**来源类型、记录 ID 和 run_id**，且不能只存一个
前端无法解析的自然语言链接。v3 :class:`EvidenceRef`（§7.2）只有 ``source_type``
+ ``record_id``（无 ``run_id``），故 P6 用既有 v2 :class:`EvidenceReference`
（含 ``run_id`` + ``table_name``）作为报告证据索引的**可跳转投影**：

- L2 记录（事件/修改/映射/风险）→ 真实表名 + 主键 + ``run_id``，可直接跳转；
- 结构记录（节点/符号）→ ``project_nodes`` / ``project_symbols`` + 主键；
- 源码位置 → ``source_location`` + ``file:line``（结构化定位，非自然语言）；
- 测试结果 → 复用 ``behavior_events``（TEST_RUNNER 事件）。

``run_id`` 来自 ``scope``（Finding 哈希范围，即 run_id）。``SOURCE_LOCATION``
的 ``file_path`` / 行号仍保留在 Finding 本体，跳转定位不丢信息。
"""

from __future__ import annotations

from tr.l3.models.evidence import EvidenceReference
from tr.l3.models.finding import EvidenceRef, Finding

# EvidenceSourceType → (v2 source_type, table_name)
_SOURCE_TYPE_MAP: dict[str, tuple[str, str]] = {
    "L2_EVENT": ("event", "behavior_events"),
    "L2_CHANGE": ("change", "change_records"),
    "L2_MAPPING": ("mapping", "mapping_records"),
    "L2_RISK": ("risk", "risk_records"),
    "PROJECT_NODE": ("node", "project_nodes"),
    "PROJECT_SYMBOL": ("symbol", "project_symbols"),
    "TEST_RESULT": ("test", "behavior_events"),
    "SOURCE_LOCATION": ("location", "source_location"),
}


class EvidenceLinker:
    """把 L3 发现证据投影为报告可跳转的 EvidenceReference（§11.2）。"""

    @staticmethod
    def to_reference(ref: EvidenceRef, run_id: str) -> EvidenceReference:
        """v3 EvidenceRef → v2 EvidenceReference（补齐 run_id / table_name）。"""
        source_type, default_table = _SOURCE_TYPE_MAP.get(
            ref.source_type, (ref.source_type.lower(), ref.table_name or ""))
        return EvidenceReference(
            source_type=source_type,
            record_id=ref.record_id,
            table_name=ref.table_name or default_table,
            run_id=run_id,
        )

    @staticmethod
    def index(findings: list[Finding], run_id: str) -> list[EvidenceReference]:
        """汇总全部发现的证据为去重后的跳转索引（§11.2）。"""
        seen: set[tuple[str, str, str, str]] = set()
        out: list[EvidenceReference] = []
        for f in findings:
            for ref in f.evidence_refs:
                r = EvidenceLinker.to_reference(ref, run_id)
                key = (r.source_type, r.record_id, r.table_name, r.run_id)
                if key not in seen:
                    seen.add(key)
                    out.append(r)
        return out
