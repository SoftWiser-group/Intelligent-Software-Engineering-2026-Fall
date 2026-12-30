"""Run Summary（§10.21.5）：Run 结束后自动生成的程序确定性汇总。

只做**确定性统计**，不依赖 LLM 推断：

- 文件/类/方法的新增/修改/删除计数；
- 受影响模块聚合（按顶层路径段归组）；
- 逐实体的 ``ChangeSummary``（FILE / CLASS / FUNCTION / METHOD，关联原始 change 与风险）；
- 关联风险 ID 列表。

关键约束：``_symbol_id`` / ``_node_id`` 都编码了 ``snapshot_id``，因此 base 与 final
两份快照对同一代码实体会产生**不同**的 symbol/node ID。汇总与结构 diff 一律用
**快照无关键** ``(relative_path, qualified_name)`` 匹配同一实体，避免跨快照错配。

``raw_change_count`` 语义：当前采集链路对一次 Run 只做 base→final 净差分，
每个文件至多一条 ``change_records``（``extract_changes_from_snapshots`` 逐文件产一条），
因此单实体在本 Run 内的 ``raw_change_count`` 恒为 1；「同一方法被改 N 次」的 M×N
聚合需待中间态（live 快照 / 逐次修改事件）接入后再细化，本轮不冒充。
"""

from __future__ import annotations

import posixpath
from typing import Any

from ies.l2.enums import ChangeType, MappingType, SymbolType
from ies.l2.models import ProjectSymbol, utcnow_iso
from ies.l2.structure import node_id_for, relative_path_from_node_id


def _module_name(path: str) -> str:
    """受影响模块名：取顶层路径段；扁平项目（无目录）归入 ``(root)``。"""
    if "/" in path:
        return path.split("/", 1)[0]
    return "(root)"


def _entity_type_of(symbol: ProjectSymbol) -> str:
    """符号 → ChangeSummary.entity_type。CLASS/FUNCTION/METHOD 原样映射。"""
    return symbol.symbol_type.value


def _classify_change_symbols(
    repo,
    project_id: str,
    change,
    base_idx: dict[tuple[str, str], ProjectSymbol],
    final_idx: dict[tuple[str, str], ProjectSymbol],
) -> tuple[list[ProjectSymbol], list[ProjectSymbol], list[ProjectSymbol]]:
    """把一个文件级 change 归到 (新增, 删除, 修改) 三组符号。

    - 新增 / 删除：直接由 base↔final 的 ``qualified_name`` 集合差得出，不依赖
      现有 mapping（文件级 ADDED/DELETED 语义确定）。
    - 修改：用 ChangeMapper 落库的 PHYSICAL 关联（行级精确）定位被改动符号，
      再与 base 求交，避免「新增符号被误标为修改」；未被行级命中的同名符号
      不计入（只改 import 时无符号级修改）。
    """
    path = relative_path_from_node_id(change.node_id)
    base_qnames = {q for (p, q) in base_idx if p == path}
    final_qnames = {q for (p, q) in final_idx if p == path}

    # 行级 touched 符号（仅 PHYSICAL 关联；SEMANTIC/IMPACT 是推断，不参与）。
    touched: set[tuple[str, str]] = set()
    for m in repo.get_mappings_for_change(change.change_id):
        if m.mapping_type is not MappingType.PHYSICAL or m.target_symbol_id is None:
            continue
        sym = repo.get_symbol(m.target_symbol_id)
        if sym is None:
            continue
        touched.add((relative_path_from_node_id(sym.file_node_id), sym.qualified_name))

    added = [final_idx[k] for k in final_idx if k[0] == path and k[1] not in base_qnames]
    deleted = [base_idx[k] for k in base_idx if k[0] == path and k[1] not in final_qnames]
    modified = [
        final_idx[k]
        for k in touched
        if k[0] == path and k[1] in base_qnames and k in final_idx
    ]
    for group in (added, deleted, modified):
        group.sort(key=lambda s: (s.qualified_name, s.start_line or 0))
    return added, deleted, modified


def _symbol_index(repo, project_id: str, snapshot_id: str | None) -> dict[tuple[str, str], ProjectSymbol]:
    """把某快照的符号按 ``(relative_path, qualified_name)`` 建索引（快照无关键）。"""
    if not snapshot_id:
        return {}
    idx: dict[tuple[str, str], ProjectSymbol] = {}
    for s in repo.get_symbols(project_id, snapshot_id):
        idx[(relative_path_from_node_id(s.file_node_id), s.qualified_name)] = s
    return idx


def build_run_summary(repo, run_id: str) -> dict[str, Any]:
    """生成一次 Run 的程序确定性汇总（§10.21.5 第 1 部分）。

    不抛异常：任何失败都回落到 ``status="FAILED"`` 的最小结构，保证 Architecture
    Summary 视图即便汇总失败也不整页空白（§10.21.5）。
    """
    run = repo.get_run(run_id)
    overview = {
        "files_added": 0, "files_modified": 0, "files_deleted": 0,
        "classes_added": 0, "classes_modified": 0, "classes_deleted": 0,
        "methods_added": 0, "methods_modified": 0, "methods_deleted": 0,
    }
    empty = {
        "run_id": run_id,
        "status": "FAILED",
        "overview": overview,
        "modules": [],
        "key_changes": [],
        "risk_references": [],
        "generated_at": utcnow_iso(),
    }
    if run is None:
        return empty

    project_id = run.project_id
    try:
        changes = repo.get_changes(run_id)
        risks = repo.get_risks_for_run(run_id)
        base_idx = _symbol_index(repo, project_id, run.base_snapshot_id)
        final_idx = _symbol_index(repo, project_id, run.final_snapshot_id)

        # 风险索引：change / node / symbol → risk_id 列表。
        risks_by_change: dict[str, list[str]] = {}
        risks_by_node: dict[str, list[str]] = {}
        risks_by_symbol: dict[str, list[str]] = {}
        for r in risks:
            if r.change_id:
                risks_by_change.setdefault(r.change_id, []).append(r.risk_id)
            if r.node_id:
                risks_by_node.setdefault(r.node_id, []).append(r.risk_id)
            if r.symbol_id:
                risks_by_symbol.setdefault(r.symbol_id, []).append(r.risk_id)

        modules: dict[str, dict[str, Any]] = {}
        key_changes: list[dict[str, Any]] = []

        def _bump(bucket: str, kind: str) -> None:
            overview[f"{bucket}_{kind}"] += 1

        def _module_entry(name: str) -> dict[str, Any]:
            m = modules.get(name)
            if m is None:
                m = {
                    "name": name,
                    "files_added": 0, "files_modified": 0, "files_deleted": 0,
                    "classes_added": 0, "classes_modified": 0, "classes_deleted": 0,
                    "methods_added": 0, "methods_modified": 0, "methods_deleted": 0,
                    "change_ids": [],
                }
                modules[name] = m
            return m

        for ch in changes:
            path = relative_path_from_node_id(ch.node_id)
            if ch.change_type is ChangeType.ADDED:
                kind = "added"
                node_snap = run.final_snapshot_id
            elif ch.change_type is ChangeType.DELETED:
                kind = "deleted"
                node_snap = run.base_snapshot_id
            else:
                kind = "modified"
                node_snap = run.final_snapshot_id

            _bump("files", kind)
            mod = _module_entry(_module_name(path))
            mod[f"files_{kind}"] += 1
            mod["change_ids"].append(ch.change_id)

            # 文件级 ChangeSummary。
            file_risk_ids = _dedup(
                risks_by_change.get(ch.change_id, [])
                + risks_by_node.get(ch.node_id, [])
            )
            key_changes.append({
                "entity_id": node_id_for(node_snap, path),
                "entity_type": "FILE",
                "path": path,
                "name": posixpath.basename(path),
                "change_type": ch.change_type.value,
                "raw_change_count": 1,
                "change_ids": [ch.change_id],
                "risk_ids": file_risk_ids,
            })

            added, deleted, modified = _classify_change_symbols(
                repo, project_id, ch, base_idx, final_idx)
            for group, gkind in ((added, "added"), (deleted, "deleted"),
                                 (modified, "modified")):
                for sym in group:
                    bucket = "classes" if sym.symbol_type is SymbolType.CLASS else "methods"
                    _bump(bucket, gkind)
                    mod[f"{bucket}_{gkind}"] += 1
                    sym_risk_ids = _dedup(
                        risks_by_symbol.get(sym.symbol_id, [])
                        + risks_by_change.get(ch.change_id, [])
                    )
                    key_changes.append({
                        "entity_id": sym.symbol_id,
                        "entity_type": _entity_type_of(sym),
                        "path": relative_path_from_node_id(sym.file_node_id),
                        "name": sym.name,
                        "change_type": (
                            "ADDED" if gkind == "added"
                            else "DELETED" if gkind == "deleted" else "MODIFIED"
                        ),
                        "raw_change_count": 1,
                        "change_ids": [ch.change_id],
                        "risk_ids": sym_risk_ids,
                    })

        return {
            "run_id": run_id,
            "status": "COMPLETED",
            "overview": overview,
            "modules": sorted(modules.values(), key=lambda m: m["name"]),
            "key_changes": key_changes,
            "risk_references": sorted({r.risk_id for r in risks}),
            "generated_at": utcnow_iso(),
        }
    except Exception:  # 兜底：汇总失败不影响结构展示。
        empty["generated_at"] = utcnow_iso()
        return empty


def _dedup(items: list[str]) -> list[str]:
    """保序去重。"""
    seen: set[str] = set()
    out: list[str] = []
    for it in items:
        if it not in seen:
            seen.add(it)
            out.append(it)
    return out


def build_structure_diff(repo, run_id: str) -> dict[str, Any]:
    """Baseline↔Final 结构差异（§10.21.7 ``GET /runs/{id}/structure/diff``）。

    逐文件给出新增/删除/修改的符号，供 Architecture Diff 视图展示；复用
    ``build_run_summary`` 同一套快照无关匹配，避免跨快照错配。
    """
    run = repo.get_run(run_id)
    if run is None:
        return {"run_id": run_id, "base_snapshot_id": None,
                "final_snapshot_id": None, "changes": []}

    project_id = run.project_id
    base_idx = _symbol_index(repo, project_id, run.base_snapshot_id)
    final_idx = _symbol_index(repo, project_id, run.final_snapshot_id)

    out: list[dict[str, Any]] = []
    for ch in repo.get_changes(run_id):
        path = relative_path_from_node_id(ch.node_id)
        added, deleted, modified = _classify_change_symbols(
            repo, project_id, ch, base_idx, final_idx)
        out.append({
            "change_id": ch.change_id,
            "path": path,
            "change_type": ch.change_type.value,
            "node_id": ch.node_id,
            "lines_added": ch.lines_added,
            "lines_deleted": ch.lines_deleted,
            "symbols_added": [_sym_brief(s) for s in added],
            "symbols_deleted": [_sym_brief(s) for s in deleted],
            "symbols_modified": [_sym_brief(s) for s in modified],
        })
    return {
        "run_id": run_id,
        "base_snapshot_id": run.base_snapshot_id,
        "final_snapshot_id": run.final_snapshot_id,
        "changes": out,
    }


def _sym_brief(s: ProjectSymbol) -> dict[str, Any]:
    """符号摘要（供 diff 视图）：快照无关的定位 + 类型。"""
    return {
        "symbol_id": s.symbol_id,
        "name": s.name,
        "qualified_name": s.qualified_name,
        "symbol_type": s.symbol_type.value,
        "path": relative_path_from_node_id(s.file_node_id),
    }
