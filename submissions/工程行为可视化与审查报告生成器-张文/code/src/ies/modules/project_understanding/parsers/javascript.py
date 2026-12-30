"""JavaScript / TypeScript 解析器（正则 best-effort）。

提取 class / interface / type（→ CLASS）、function / 箭头函数（→ FUNCTION）
与 import / require 依赖。裸模块说明符（node_modules）不解析进工作区。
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
    r'\b(?:export\s+)?(?:default\s+)?(?:abstract\s+)?class\s+([A-Za-z_$][\w$]*)')
_FUNC_RE = re.compile(
    r'\b(?:export\s+)?(?:default\s+)?(?:async\s+)?function\s+\*?\s*([A-Za-z_$][\w$]*)')
_ARROW_RE = re.compile(
    r'\b(?:export\s+)?(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s*)?'
    r'(?:\([^)]*\)|[A-Za-z_$][\w$]*)\s*=>')
_TS_TYPE_RE = re.compile(
    r'\b(?:export\s+)?(?:declare\s+)?(?:interface|type)\s+([A-Za-z_$][\w$]*)')
_IMPORT_RE = re.compile(
    r'\bimport\s+(?:[\w\s{},*]+\s+from\s+)?["\']([^"\']+)["\']')
_DYN_IMPORT_RE = re.compile(
    r'\bimport\s*\(\s*["\']([^"\']+)["\']\s*\)')
_REQUIRE_RE = re.compile(
    r'\brequire\s*\(\s*["\']([^"\']+)["\']\s*\)')

_EXT_CANDIDATES = (".ts", ".tsx", ".js", ".jsx")


class _JSBase(LanguageParser):
    extensions = (".js", ".jsx")

    def parse(self, source: str) -> ParsedModule:
        symbols: list = []
        for m in _CLASS_RE.finditer(source):
            symbols.append(make_symbol(m.group(1), "CLASS", source, m.start(1)))
        for m in _TS_TYPE_RE.finditer(source):
            symbols.append(make_symbol(m.group(1), "CLASS", source, m.start(1)))
        for m in _FUNC_RE.finditer(source):
            symbols.append(make_symbol(m.group(1), "FUNCTION", source, m.start(1)))
        for m in _ARROW_RE.finditer(source):
            symbols.append(make_symbol(m.group(1), "FUNCTION", source, m.start(1)))
        imports: list[ImportSpec] = []
        for m in _IMPORT_RE.finditer(source):
            imports.append(_spec_for(m.group(1)))
        for m in _DYN_IMPORT_RE.finditer(source):
            imports.append(_spec_for(m.group(1)))
        for m in _REQUIRE_RE.finditer(source):
            imports.append(_spec_for(m.group(1)))
        return ParsedModule(symbols=symbols, imports=imports)

    def resolve_import(self, spec: ImportSpec, from_path: str,
                       snapshot: WorkspaceSnapshot) -> str | None:
        return _resolve(spec, from_path, snapshot)


class JavaScriptParser(_JSBase):
    name = "regex_javascript"
    language = "javascript"


class TypeScriptParser(_JSBase):
    name = "regex_typescript"
    language = "typescript"
    extensions = (".ts", ".tsx")


def _spec_for(target: str) -> ImportSpec:
    if target.startswith(("./", "../")):
        return ImportSpec(target=target, kind="relative")
    return ImportSpec(target=target, kind="module")


def _resolve(spec: ImportSpec, from_path: str,
             snapshot: WorkspaceSnapshot) -> str | None:
    if spec.kind != "relative":
        return None  # node_modules / 裸模块说明符不在工作区
    base = posixpath.normpath(posixpath.join(
        posixpath.dirname(from_path), spec.target))
    candidates = [base]
    for ext in _EXT_CANDIDATES:
        candidates.append(base + ext)
        candidates.append(posixpath.join(base, "index" + ext))
    for c in candidates:
        if c in snapshot.files:
            return c
    return None
