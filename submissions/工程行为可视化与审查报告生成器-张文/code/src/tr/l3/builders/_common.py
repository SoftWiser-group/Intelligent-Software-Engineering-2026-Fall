"""Builders 共享的小工具（只读、确定性）。"""

from __future__ import annotations

from ies.l2.enums import ChangeType, NodeType

# IES ChangeType → L3 操作类型（§6.2）。
_OP_BY_CHANGE_TYPE = {
    ChangeType.ADDED: "CREATE",
    ChangeType.MODIFIED: "MODIFY",
    ChangeType.DELETED: "DELETE",
    ChangeType.RENAMED: "UNKNOWN",
}


def operation_of(change_type: ChangeType) -> str:
    """文件修改类型 → 报告操作类型（CREATE / MODIFY / DELETE / UNKNOWN）。"""
    return _OP_BY_CHANGE_TYPE.get(change_type, "UNKNOWN")


def root_name(nodes, fallback: str) -> str:
    """取结构树的根模块名：ROOT 节点名，为空回退到项目名。"""
    for n in nodes:
        if n.node_type == NodeType.ROOT:
            return n.name or fallback
    return fallback


def module_label(relative_path: str, root: str) -> str:
    """文件的模块归属（第一版，§6.1 放宽策略）。

    - 有子目录：取顶层目录；
    - 根目录文件：取文件主名（无子目录的项目按文件归类，避免全部塌缩到根模块）。
    """
    if "/" in relative_path:
        return relative_path.split("/")[0]
    if not relative_path:
        return root
    return relative_path.rsplit(".", 1)[0] if "." in relative_path else relative_path


# 五态状态词汇（§8.3 扩展）：added 增 / modified 改 / deleted 删 / related 相关 /
# unchanged 未改动。颜色语义见 graph_renderer 与 html_renderer 的色板。
STATUS_ADDED = "added"
STATUS_MODIFIED = "modified"
STATUS_DELETED = "deleted"
STATUS_RELATED = "related"
STATUS_UNCHANGED = "unchanged"


def compute_module_status(
    base_nodes: list,
    final_nodes: list,
    changes: list,
    root: str,
) -> dict[str, str]:
    """把 base/final 快照 + 变更记录折算成**模块级**文件态（增/改/删/未改动）。

    纯函数、只读、确定性：模块 = ``module_label`` 得到的顶层目录（或根文件主名）。
    - ``deleted``：模块在 base 有文件、final 无文件；
    - ``added``：模块在 final 有文件、base 无文件；
    - ``modified``：模块在 base 与 final 均有文件，且本轮有变更活动；
    - ``unchanged``：模块在 base 与 final 均有文件，且本轮无变更活动。

    ``related`` 不在此处产生（它是符号级 IMPACT 关联，由调用方用子节点状态覆盖）。

    ``changes`` 为 :class:`~ies.l2.models.ChangeRecord` 列表；删除文件的 ``node_id``
    不在 final 快照里，故用 base+final 合并节点表解析路径。
    """
    base_modules = {module_label(n.relative_path, root) for n in base_nodes}
    final_modules = {module_label(n.relative_path, root) for n in final_nodes}

    node_by_id = {n.node_id: n for n in base_nodes}
    node_by_id.update({n.node_id: n for n in final_nodes})

    changed_modules: set[str] = set()
    for c in changes:
        n = node_by_id.get(c.node_id)
        if n is not None:
            changed_modules.add(module_label(n.relative_path, root))

    statuses: dict[str, str] = {}
    for m in base_modules | final_modules:
        if m in base_modules and m not in final_modules:
            statuses[m] = STATUS_DELETED
        elif m in final_modules and m not in base_modules:
            statuses[m] = STATUS_ADDED
        elif m in changed_modules:
            statuses[m] = STATUS_MODIFIED
        else:
            statuses[m] = STATUS_UNCHANGED
    return statuses


def semantic_module_status(
    member_ids: list[str],
    nodes: list[dict],
    file_ops: dict[str, set[str]],
) -> str:
    """从 LLM 语义模块的成员推导五态状态（增/改/删/相关/未改动）。

    输入 ``nodes`` 为 ProjectGraph 的 dict 节点（含 ``id`` / ``status`` / ``file``），
    ``file_ops`` 为文件 → 本轮操作集合（CREATE/MODIFY/DELETE，由变更明细聚合）。

    优先级：``added``（全部成员文件均为本轮新增）＞ ``modified``（任一成员 modified）
    ＞ ``related``（任一成员 related）＞ ``unchanged``。``deleted`` 不适用于语义模块
    （LLM 只见最终快照，被删模块自然不再出现，红色仅出现在文件模块回退图上）。
    """
    member_set = set(member_ids)
    member_nodes = [n for n in nodes if n["id"] in member_set]
    if not member_nodes:
        return STATUS_UNCHANGED

    statuses = {n.get("status") for n in member_nodes}
    files = {n.get("file") for n in member_nodes if n.get("file")}

    if files and all(file_ops.get(f) == {"CREATE"} for f in files):
        return STATUS_ADDED
    if STATUS_MODIFIED in statuses:
        return STATUS_MODIFIED
    if STATUS_RELATED in statuses:
        return STATUS_RELATED
    return STATUS_UNCHANGED
