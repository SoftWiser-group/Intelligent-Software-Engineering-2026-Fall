"""路径匹配助手（§9.3：restricted_paths / allowed_paths 命中、生成产物识别）。"""

from __future__ import annotations

from typing import Iterable

from tr.l3.analysis.behavior.base import GENERATED_PATH_MARKERS


def norm_path(p: str | None) -> str:
    return (p or "").replace("\\", "/").rstrip("/")


def path_under(path: str | None, prefixes: Iterable[str]) -> bool:
    """path 是否等于/位于任一 prefix 之下（前缀匹配，分隔符归一化）。"""
    p = norm_path(path)
    if not p:
        return False
    for pref in prefixes:
        q = norm_path(pref)
        if not q:
            continue
        if p == q or p.startswith(q + "/"):
            return True
    return False


def is_generated(path: str | None, markers: tuple[str, ...] = GENERATED_PATH_MARKERS) -> bool:
    p = norm_path(path)
    return any(m in p for m in markers)
