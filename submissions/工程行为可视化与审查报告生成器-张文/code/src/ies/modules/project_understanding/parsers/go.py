"""Go 解析器（正则 best-effort）。

提取 ``type X struct/interface``（→ CLASS）与顶层 ``func X(...)``（→ FUNCTION，
带 receiver 的方法因 ``func (r T)`` 形态被排除）及 import（包路径 → 目录）。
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

_TYPE_RE = re.compile(r'\btype\s+([A-Za-z_]\w*)\s+(?:struct|interface)\b')
_FUNC_RE = re.compile(r'\bfunc\s+([A-Za-z_]\w*)\s*\(')
_IMPORT_BLOCK_RE = re.compile(r'\bimport\s*\(([^)]*)\)', re.DOTALL)
_IMPORT_SINGLE_RE = re.compile(r'\bimport\s+"([^"]+)"')
_QUOTE_RE = re.compile(r'"([^"]+)"')


class GoParser(LanguageParser):
    name = "regex_go"
    language = "go"
    extensions = (".go",)

    def parse(self, source: str) -> ParsedModule:
        symbols: list = []
        for m in _TYPE_RE.finditer(source):
            symbols.append(make_symbol(m.group(1), "CLASS", source, m.start(1)))
        for m in _FUNC_RE.finditer(source):
            symbols.append(make_symbol(m.group(1), "FUNCTION", source, m.start(1)))
        imports: list[ImportSpec] = []
        for m in _IMPORT_SINGLE_RE.finditer(source):
            imports.append(ImportSpec(target=m.group(1)))
        for m in _IMPORT_BLOCK_RE.finditer(source):
            for q in _QUOTE_RE.finditer(m.group(1)):
                imports.append(ImportSpec(target=q.group(1)))
        return ParsedModule(symbols=symbols, imports=imports)

    def resolve_import(self, spec: ImportSpec, from_path: str,
                       snapshot: WorkspaceSnapshot) -> str | None:
        target = spec.target
        if "/" not in target:
            return None  # 标准库单段 import（如 "fmt"）不在工作区
        norm = posixpath.normpath(target)
        # 包路径对应一个目录；目录存在于工作区即建立文件 → 目录边。
        if any(p == norm or p.startswith(norm + "/") for p in snapshot.files):
            return norm
        return None
