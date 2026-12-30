"""Rust 解析器（正则 best-effort）。

提取 struct/enum/trait/type（→ CLASS）、fn（→ FUNCTION）与 use/mod 依赖。
``use`` 只解析 ``crate::``/``self::``/``super::`` 的本地路径，外部 crate 不解析。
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

_TYPE_RE = re.compile(r'\b(?:pub\s+)?(struct|enum|trait|type)\s+([A-Za-z_]\w*)')
_FUNC_RE = re.compile(
    r'\b(?:pub\s+)?(?:async\s+)?(?:unsafe\s+)?fn\s+([A-Za-z_]\w*)\s*[<\(]')
_USE_RE = re.compile(r'\buse\s+([\w:]+(?:::\w+)*);')
_MOD_RE = re.compile(r'\b(?:pub\s+)?mod\s+(\w+);')


class RustParser(LanguageParser):
    name = "regex_rust"
    language = "rust"
    extensions = (".rs",)

    def parse(self, source: str) -> ParsedModule:
        symbols: list = []
        for m in _TYPE_RE.finditer(source):
            symbols.append(make_symbol(m.group(2), "CLASS", source, m.start(2)))
        for m in _FUNC_RE.finditer(source):
            symbols.append(make_symbol(m.group(1), "FUNCTION", source, m.start(1)))
        imports: list[ImportSpec] = []
        for m in _MOD_RE.finditer(source):
            imports.append(ImportSpec(target=m.group(1), kind="mod"))
        for m in _USE_RE.finditer(source):
            imports.append(ImportSpec(target=m.group(1), kind="use"))
        return ParsedModule(symbols=symbols, imports=imports)

    def resolve_import(self, spec: ImportSpec, from_path: str,
                       snapshot: WorkspaceSnapshot) -> str | None:
        from_dir = posixpath.dirname(from_path)
        if spec.kind == "mod":
            for c in (posixpath.join(from_dir, spec.target + ".rs"),
                      posixpath.join(from_dir, spec.target, "mod.rs")):
                if c in snapshot.files:
                    return c
            return None
        target = spec.target
        base = ""
        if target.startswith("crate::"):
            rel = target[len("crate::"):]
        elif target.startswith("self::"):
            rel = target[len("self::"):]
            base = from_dir
        elif target.startswith("super::"):
            base = from_dir
            rel = target
            while rel.startswith("super::"):
                base = posixpath.dirname(base) or "."
                rel = rel[len("super::"):]
        else:
            return None  # 外部 crate
        mod_path = rel.replace("::", "/")
        candidates = [
            posixpath.normpath(posixpath.join(base, mod_path + ".rs")),
            posixpath.normpath(posixpath.join(base, mod_path, "mod.rs")),
        ]
        # 末段是条目而非模块（crate::models::User → 模块在 models）时，去掉末段再试。
        if "::" in rel:
            parent_mod = mod_path.rsplit("/", 1)[0]
            candidates.append(posixpath.normpath(posixpath.join(base, parent_mod + ".rs")))
            candidates.append(posixpath.normpath(posixpath.join(base, parent_mod, "mod.rs")))
        for c in candidates:
            if c in snapshot.files:
                return c
        return None
