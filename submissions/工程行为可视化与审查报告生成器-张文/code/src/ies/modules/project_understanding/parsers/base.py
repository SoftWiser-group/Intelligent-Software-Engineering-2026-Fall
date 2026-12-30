"""多语言解析器协议（P2）。

设计文档 §5.13.2 阶段 B 要求结构与符号提取用 Tree-sitter + AST，但本机未装
Tree-sitter 语法包（且 GitHub 直连被封）。P2 先用**无依赖的正则 best-effort
解析器**落地多语言结构/依赖提取，通过 :class:`LanguageParser` 协议隔离实现，
后续可无缝换 Tree-sitter 而不动上层（structure / dependency_graph /
l2.structure）。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol

from ies.modules.project_understanding.ast_utils import SymbolInfo
from ies.modules.project_understanding.snapshot import WorkspaceSnapshot


@dataclass
class ImportSpec:
    """一条跨语言的导入目标（供依赖图解析为工作区文件）。

    ``kind`` 取值：``module``（需语言相关解析）、``relative``（JS 相对路径）、
    ``path``（相对路径）、``include``（C 本地头）、``include_system``（C 系统头）、
    ``use``/``mod``（Rust）。``level`` 仅 Python 相对导入使用，其余语言忽略。
    """

    target: str
    kind: str = "module"
    level: int = 0


@dataclass
class ParsedModule:
    """一个源文件解析出的符号 + 导入。"""

    symbols: list[SymbolInfo] = field(default_factory=list)
    imports: list[ImportSpec] = field(default_factory=list)


def line_of(source: str, pos: int) -> int:
    """把字符偏移换算成 1 起始行号。"""
    return source.count("\n", 0, pos) + 1


def make_symbol(name: str, kind: str, source: str, start: int,
                signature: str | None = None) -> SymbolInfo:
    """用正则命中位置构造一条 :class:`SymbolInfo`。

    正则解析器不追踪括号闭合，因此 ``end_line``/``end_col`` 只作命中位置近似，
    不做精确范围。``kind`` 只可能 ``CLASS`` / ``FUNCTION``（方法级结构属
    P2.3 函数调用图，不在本 cut 范围）。
    """
    line = line_of(source, start)
    last_nl = source.rfind("\n", 0, start)
    start_col = start - (last_nl + 1)
    return SymbolInfo(
        name=name,
        kind=kind,
        qualified_name=name,
        start_line=line,
        end_line=line,
        start_col=start_col,
        end_col=start_col + len(name),
        signature=signature,
        parent_qualified_name=None,
    )


class LanguageParser(Protocol):
    """单语言解析器接口。"""

    name: str                 # 解析器名（落 project_symbols.parser_name）
    language: str             # 语言名（与 scanner.CODE_EXTENSIONS 一致，仅作标注）
    extensions: tuple[str, ...]

    def parse(self, source: str) -> ParsedModule: ...

    def resolve_import(self, spec: ImportSpec, from_path: str,
                       snapshot: WorkspaceSnapshot) -> str | None: ...
