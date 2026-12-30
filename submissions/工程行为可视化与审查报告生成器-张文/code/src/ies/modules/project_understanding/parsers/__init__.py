"""多语言解析器注册表（P2）。

把「扩展名 → 语言」与「扩展名 → 解析器」分开：语言由
``scanner.CODE_EXTENSIONS`` 决定（含未实现解析器的语言），解析器只覆盖已实现
的语言。未实现解析器的代码文件在 L2 结构里标 ``parser_status="UNSUPPORTED"``，
不被误认为「没有结构」（§5.13.2 阶段 B 的「不把未解析文件误认为没有结构」）。
"""

from __future__ import annotations

from pathlib import Path

from ies.modules.project_understanding.parsers.base import LanguageParser
from ies.modules.project_understanding.parsers.c_cpp import CCppParser
from ies.modules.project_understanding.parsers.go import GoParser
from ies.modules.project_understanding.parsers.java import JavaParser
from ies.modules.project_understanding.parsers.javascript import (
    JavaScriptParser,
    TypeScriptParser,
)
from ies.modules.project_understanding.parsers.python import PythonParser
from ies.modules.project_understanding.parsers.rust import RustParser
from ies.modules.project_understanding.scanner import CODE_EXTENSIONS
from ies.modules.project_understanding.snapshot import WorkspaceSnapshot

_PARSERS: tuple[LanguageParser, ...] = (
    PythonParser(),
    JavaParser(),
    JavaScriptParser(),
    TypeScriptParser(),
    GoParser(),
    CCppParser(),
    RustParser(),
)

PARSER_BY_EXT: dict[str, LanguageParser] = {}
for _p in _PARSERS:
    for _ext in _p.extensions:
        PARSER_BY_EXT[_ext] = _p


def language_for(path: str) -> str | None:
    """返回代码文件的语言名（依据 scanner.CODE_EXTENSIONS）；非代码文件返回 None。"""
    return CODE_EXTENSIONS.get(Path(path).suffix)


def get_parser(path: str) -> LanguageParser | None:
    """返回处理该文件的解析器；未实现解析器的语言返回 None。"""
    return PARSER_BY_EXT.get(Path(path).suffix)


def unsupported_code_files(snapshot: WorkspaceSnapshot) -> list[str]:
    """返回「代码文件但尚无解析器」的文件路径列表（排序）。"""
    return sorted(
        p for p in snapshot.files
        if language_for(p) is not None and get_parser(p) is None
    )


__all__ = [
    "LanguageParser",
    "PARSER_BY_EXT",
    "language_for",
    "get_parser",
    "unsupported_code_files",
]
