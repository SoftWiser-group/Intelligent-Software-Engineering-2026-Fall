"""构建产物过滤（只读、派生视图层）。

IES L2 采集器的默认排除集合（.git / node_modules / target / __pycache__）不含前端
构建产物：Next.js 的 ``.next/`` 目录、TypeScript 增量缓存的 ``*.tsbuildinfo`` 等会在
运行期间生成，进入快照 / 修改记录 / 行为事件，把 L3 的结构图与 LLM 任务（图注释、
结构图整理）撑爆，并产生「批量删除 / 高频文件变化」等假警报。

本模块提供统一的只读过滤：**只影响 L3 读入后的派生视图**，不修改 L1/L2 原始数据。
过滤目标是「构建时生成、通常被 .gitignore 的产物」，不含任何人工判定的源码。
"""

from __future__ import annotations

from typing import Iterable, Sequence

# 路径中任一目录段命中即视为构建产物（与 IES DEFAULT_EXCLUDE 对齐并补充前端产物）。
_ARTIFACT_SEGMENTS = frozenset({".next", "node_modules", "__pycache__", "target"})
# 以这些后缀结尾的文件视为构建产物。
_ARTIFACT_SUFFIXES = (".tsbuildinfo", ".eslintcache")


def is_build_artifact(rel_path: str | None) -> bool:
    """判断一个仓库相对路径是否属于构建产物。

    ``rel_path`` 为 ``None`` / 空串（未归因到文件）时返回 ``False``，保守保留。
    """
    if not rel_path:
        return False
    p = rel_path.replace("\\", "/")
    segments = [s for s in p.split("/") if s]
    if any(s in _ARTIFACT_SEGMENTS for s in segments):
        return True
    return p.endswith(_ARTIFACT_SUFFIXES)


def artifact_node_ids(nodes: Sequence) -> set[str]:
    """从节点列表里取出相对路径命中构建产物的 ``node_id`` 集合。"""
    return {
        n.node_id for n in nodes
        if is_build_artifact(getattr(n, "relative_path", None))
    }


def filter_nodes(nodes: Sequence, artifact_ids: set[str]) -> list:
    return [n for n in nodes if n.node_id not in artifact_ids]


def filter_symbols(symbols: Sequence, artifact_ids: set[str]) -> list:
    """符号无直接路径，按 ``file_node_id`` 归属的文件是否为产物过滤。"""
    return [s for s in symbols if s.file_node_id not in artifact_ids]


def filter_changes(changes: Sequence, artifact_ids: set[str]) -> list:
    return [c for c in changes if c.node_id not in artifact_ids]


def filter_events(events: Sequence) -> list:
    return [
        e for e in events
        if not is_build_artifact(getattr(e, "target_path", None))
    ]


def filter_risks(risks: Sequence, artifact_ids: set[str]) -> list:
    return [r for r in risks if getattr(r, "node_id", None) not in artifact_ids]


def filter_mappings(
    mappings: Sequence,
    *,
    dropped_change_ids: set[str],
    dropped_event_ids: set[str],
    dropped_symbol_ids: set[str],
) -> list:
    """丢弃来源（修改/事件）或目标符号命中构建产物的映射，避免虚标 modified。"""
    return [
        m for m in mappings
        if m.source_change_id not in dropped_change_ids
        and m.source_event_id not in dropped_event_ids
        and m.target_symbol_id not in dropped_symbol_ids
    ]
