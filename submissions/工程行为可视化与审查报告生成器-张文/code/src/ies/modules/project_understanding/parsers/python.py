"""Python 解析器：封装 ast_utils（AST，完整支持）。"""

from __future__ import annotations

import posixpath

from ies.modules.project_understanding.ast_utils import parse_module, parse_symbols
from ies.modules.project_understanding.parsers.base import (
    ImportSpec,
    LanguageParser,
    ParsedModule,
)
from ies.modules.project_understanding.snapshot import WorkspaceSnapshot


class PythonParser(LanguageParser):
    name = "python_ast"
    language = "python"
    extensions = (".py",)

    def parse(self, source: str) -> ParsedModule:
        imports = [ImportSpec(target=i.module, level=i.level)
                   for i in parse_module(source).imports]
        return ParsedModule(symbols=parse_symbols(source), imports=imports)

    def resolve_import(self, spec: ImportSpec, from_path: str,
                       snapshot: WorkspaceSnapshot) -> str | None:
        module_rel = spec.target.replace(".", "/")
        from_dir = posixpath.dirname(from_path)
        candidates: list[str] = []
        if spec.level > 0:
            base = from_dir
            for _ in range(spec.level - 1):
                base = posixpath.dirname(base) or "."
            candidates.append(posixpath.normpath(posixpath.join(base, module_rel + ".py")))
            candidates.append(posixpath.normpath(posixpath.join(base, module_rel, "__init__.py")))
        else:
            candidates.append(posixpath.normpath(module_rel + ".py"))
            candidates.append(posixpath.normpath(posixpath.join(from_dir, module_rel + ".py")))
            candidates.append(posixpath.normpath(posixpath.join(from_dir, module_rel, "__init__.py")))
        for c in candidates:
            if c in snapshot.files:
                return c
        return None
