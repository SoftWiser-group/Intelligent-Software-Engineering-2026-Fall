"""Java 解析器（正则 best-effort）。

只提取顶层声明（class/interface/enum/record → CLASS）与 import（依赖图）。
方法级结构（函数调用图 P2.3）不在本 cut 范围内。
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

_CLASS_RE = re.compile(
    r'\b(?:public\s+|private\s+|protected\s+|static\s+|final\s+|abstract\s+|'
    r'sealed\s+|non-sealed\s+)*(class|interface|enum|record)\s+([A-Za-z_$][\w$]*)')
_IMPORT_RE = re.compile(
    r'^\s*import\s+(?:static\s+)?([\w.]+)(?:\.\*)?\s*;', re.MULTILINE)


class JavaParser(LanguageParser):
    name = "regex_java"
    language = "java"
    extensions = (".java",)

    def parse(self, source: str) -> ParsedModule:
        symbols = [make_symbol(m.group(2), "CLASS", source, m.start(2))
                   for m in _CLASS_RE.finditer(source)]
        imports = [ImportSpec(target=m.group(1))
                   for m in _IMPORT_RE.finditer(source)]
        return ParsedModule(symbols=symbols, imports=imports)

    def resolve_import(self, spec: ImportSpec, from_path: str,
                       snapshot: WorkspaceSnapshot) -> str | None:
        # 包名 → 路径：com.foo.Bar → com/foo/Bar.java
        candidate = posixpath.normpath(spec.target.replace(".", "/") + ".java")
        return candidate if candidate in snapshot.files else None
