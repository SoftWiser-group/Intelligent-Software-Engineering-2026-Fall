"""SEMANTIC 映射（§5.6 三层识别之「业务归属」）。

把每条修改归属到它所在的业务模块（顶层目录 / 包），产出
``MappingRecord(mapping_type=SEMANTIC, relation_type=BELONGS_TO, method=RULE)``。

§2.2 已删除「Agent 修改目的 / 意图轨迹」，故 SEMANTIC 只保留「业务归属」这一
**确定性可判定**的部分：由目录 / 包名 / 命名约定推断业务模块，附结构路径证据
与置信度；不做「修改目的」这类意图推断。非 LLM（离线可复现），LLM 留作后续
可选增强（§5.6「LLM 辅助」）。
"""

from __future__ import annotations

from pathlib import PurePosixPath

from ies.l2.enums import (
    MappingMethod,
    MappingStatus,
    MappingType,
    NodeType,
)
from ies.l2.models import ChangeRecord, MappingRecord, ProjectNode
from ies.l2.structure import relative_path_from_node_id

REL_BELONGS_TO = "BELONGS_TO"

# 非业务目录段：这些路径段不代表业务模块，需跳过取下一段。
_NON_BUSINESS_SEGMENTS = {
    "src", "lib", "libs", "core", "common", "commons", "utils", "util",
    "helpers", "helper", "tests", "test", "docs", "doc", "examples",
    "example", "pkg", "package", "packages", "app", "main", "scripts",
    "tools", "vendor", "third_party", "node_modules", "dist", "build",
}

# 目录节点类型（业务模块可锚定到这些节点；MODULE/FILE 是文件节点，不在此列）。
_DIR_NODE_TYPES = {
    NodeType.ROOT,
    NodeType.DIRECTORY,
    NodeType.PACKAGE,
}


def _business_module(rel_path: str) -> tuple[str, str | None, float]:
    """从文件路径推断 ``(业务模块名, 业务目录相对路径, 置信度)``。

    确定性规则：取「第一个非业务目录段」作为业务模块；无业务目录段时退化到
    文件名（去掉扩展名）。置信度随路径结构是否明确变化——明确目录段 0.6，
    命名退化 0.3。
    """
    p = PurePosixPath(rel_path)
    parts = p.parts
    dirs = parts[:-1] if len(parts) > 1 else ()

    for i, seg in enumerate(dirs):
        if seg.lower() not in _NON_BUSINESS_SEGMENTS:
            module = seg
            business_dir = "/".join(dirs[: i + 1])
            return module, business_dir, 0.6

    return p.stem, None, 0.3


def map_semantics(
    changes: list[ChangeRecord],
    nodes: list[ProjectNode],
) -> list[MappingRecord]:
    """把每条修改归属到业务模块，产出 SEMANTIC 映射。

    target = 业务模块对应的目录 node（结构里有该目录节点时），否则退化到
    change 自身的文件 node。业务模块名与依据写进 ``rationale``，置信度随推断
    确定性变化；``mapping_status=INFERRED``（语义推断，非物理事实）。
    """
    dir_nodes: dict[str, str] = {
        n.relative_path: n.node_id
        for n in nodes
        if n.node_type in _DIR_NODE_TYPES
    }

    mappings: list[MappingRecord] = []
    for change in changes:
        rel_path = relative_path_from_node_id(change.node_id)
        module, business_dir, confidence = _business_module(rel_path)

        target_node_id = dir_nodes.get(business_dir) if business_dir else None
        if target_node_id is None:
            target_node_id = change.node_id

        mappings.append(
            MappingRecord(
                mapping_id=f"map:sem:{change.change_id}",
                project_id=change.project_id,
                source_change_id=change.change_id,
                target_node_id=target_node_id,
                mapping_type=MappingType.SEMANTIC,
                relation_type=REL_BELONGS_TO,
                mapping_status=MappingStatus.INFERRED,
                confidence=confidence,
                method=MappingMethod.RULE,
                rationale=(
                    f"业务模块归属：{module}"
                    f"（依据路径 {rel_path}"
                    f"{'，目录 ' + business_dir if business_dir else '，命名退化'}）"
                ),
            )
        )
    return mappings
