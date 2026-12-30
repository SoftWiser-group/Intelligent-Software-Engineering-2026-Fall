"""Base / Final 发现对比（开发文档 §8.5）。

把「单快照扫描」检测器在 Base 与 Final 上分别产出的发现合并，并按 §8.5 的优先级
判定六态：

- 匹配键：rule_id + file_path + symbol_id（§8.5 第一优先级；无符号的规则退化为
  rule_id + file_path，同类多命中按出现顺序配对）；
- Final 有、Base 有 → 文件已改 PERSISTENT，未改 EXISTING；
- Final 有、Base 无 → INTRODUCED；
- Base 有、Final 无 → RESOLVED；
- Base 不可扫描（``base_files is None``）→ 新增文件 INTRODUCED、已改文件 UNKNOWN、
  未改文件 EXISTING（预先存在）。

``mode="diff"`` 的检测器（如 S-ARC-003）不经过本比较器，其发现状态由检测器直接给出。
"""

from __future__ import annotations

from collections import defaultdict

from tr.l3.models.finding import Finding


def _match_key(f: Finding) -> tuple[str, str, str]:
    return (f.rule_id, f.file_path or "", f.symbol_id or "")


def compare_findings(
    base: list[Finding],
    final: list[Finding],
    *,
    added_files: set[str],
    changed_files: set[str],
    base_available: bool,
) -> list[Finding]:
    """合并 Base 与 Final 的 scan 发现，判定六态（§8.5）。

    返回排序后的最终发现列表（Final 命中在前，Base 残留 RESOLVED 在后）。输入的
    Finding 会被就地修改 ``status``（调用方不再需要原列表）。
    """
    base_buckets: dict[tuple[str, str, str], list[Finding]] = defaultdict(list)
    for b in base:
        base_buckets[_match_key(b)].append(b)

    result: list[Finding] = []

    for f in final:
        key = _match_key(f)
        bucket = base_buckets.get(key)
        if bucket:
            bucket.pop(0)  # 按出现顺序配对
            f.status = "PERSISTENT" if (f.file_path or "") in changed_files else "EXISTING"
        elif not base_available:
            path = f.file_path or ""
            if path in added_files:
                f.status = "INTRODUCED"
            elif path in changed_files:
                f.status = "UNKNOWN"
            else:
                f.status = "EXISTING"
        else:
            f.status = "INTRODUCED"
        result.append(f)

    # Base 残留：Base 有、Final 无 → RESOLVED。
    for bucket in base_buckets.values():
        for b in bucket:
            b.status = "RESOLVED"
            result.append(b)

    return result
