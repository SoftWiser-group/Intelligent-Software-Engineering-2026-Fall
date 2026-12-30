"""C / C++ 解析器（正则 best-effort）。

提取类型声明（class/struct/enum/union → CLASS）与 ``#include`` 依赖。
C/C++ 函数定义用正则误判率高，本 cut 不提取（诚实标注「部分支持」）。
"""

from __future__ import annotations

import posixpath
import re

from ies.modules.project_understanding.parsers.base import (
    ImportSpec,
    LanguageParser,
    ParsedModule,
    make_symbol,
)
from ies.modules.project_understanding.snapshot import WorkspaceSnapshot

_TYPE_RE = re.compile(r'\b(?:class|struct|enum|union)\s+([A-Za-z_]\w*)')
_INCLUDE_RE = re.compile(
    r'^\s*#\s*include\s*([<"])([^>"]+)[>"]', re.MULTILINE)


class CCppParser(LanguageParser):
    name = "regex_c_cpp"
    language = "c"  # 仅作标注；实际语言由 scanner.CODE_EXTENSIONS 按后缀定
    extensions = (".c", ".h", ".cpp", ".hpp")

    def parse(self, source: str) -> ParsedModule:
        symbols = [make_symbol(m.group(1), "CLASS", source, m.start(1))
                   for m in _TYPE_RE.finditer(source)]
        imports: list[ImportSpec] = []
        for m in _INCLUDE_RE.finditer(source):
            kind = "include" if m.group(1) == '"' else "include_system"
            imports.append(ImportSpec(target=m.group(2), kind=kind))
        return ParsedModule(symbols=symbols, imports=imports)

    def resolve_import(self, spec: ImportSpec, from_path: str,
                       snapshot: WorkspaceSnapshot) -> str | None:
        if spec.kind != "include":
            return None  # <...> 系统头不在工作区
        from_dir = posixpath.dirname(from_path)
        rel = posixpath.normpath(posixpath.join(from_dir, spec.target))
        if rel in snapshot.files:
            return rel
        # 退回：按 basename 在工作区全量找（跨目录头文件）。
        base = posixpath.basename(spec.target)
        for p in snapshot.files:
            if posixpath.basename(p) == base:
                return p
        return None
