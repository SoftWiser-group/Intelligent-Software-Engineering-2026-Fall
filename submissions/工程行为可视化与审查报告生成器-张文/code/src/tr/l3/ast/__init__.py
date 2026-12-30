"""文件级 AST 解析（L3 结构图展示用，只读、确定性、无第三方依赖）。"""

from __future__ import annotations

from tr.l3.ast.js_ast import parse_javascript
from tr.l3.ast.python_ast import parse_python

__all__ = ["parse_javascript", "parse_python", "parse_source", "source_language"]

# 支持的文件扩展名 → 语言标签（仅对「可确定性解析」的语言产出 AST）。
_JS_EXTS = ("js", "jsx", "mjs", "cjs", "ts", "tsx")
_PY_EXTS = ("py", "pyi")


def source_language(relative_path: str) -> str | None:
    """按扩展名返回可解析的语言标签（不可解析返回 None）。"""
    if "." not in relative_path:
        return None
    ext = relative_path.rsplit(".", 1)[-1].lower()
    if ext in _JS_EXTS:
        return "javascript"
    if ext in _PY_EXTS:
        return "python"
    return None


def parse_source(relative_path: str, source: str):
    """按文件扩展名分派解析器，返回结构 AST 树（``type="program"``）；不支持返回 None。"""
    if "." not in relative_path:
        return None
    ext = relative_path.rsplit(".", 1)[-1].lower()
    if ext in _JS_EXTS:
        return parse_javascript(source)
    if ext in _PY_EXTS:
        return parse_python(source)
    return None
