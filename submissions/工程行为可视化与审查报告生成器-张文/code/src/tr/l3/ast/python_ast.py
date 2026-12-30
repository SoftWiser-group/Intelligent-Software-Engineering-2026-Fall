"""Python 源文件结构 AST 转换（stdlib ``ast``，产出与 JS 解析器一致的树 schema）。

与 ``js_ast.parse_javascript`` 对齐：节点 dict 统一为
``{"type","name","line","end_line","params","children"}``，根节点 ``type="program"``。
Python 无 ``switch``/``do``/``arrow``/``export`` 等节点类型，仅产出对应子集。
"""

from __future__ import annotations

import ast
from typing import Any


def _node(typ: str, name: str | None, line: int | None, end_line: int | None,
          params: list[str] | None = None,
          children: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    line = line or 1
    return {
        "type": typ,
        "name": name,
        "line": line,
        "end_line": end_line if end_line is not None else line,
        "params": params or [],
        "children": children or [],
    }


def _end(node: ast.AST) -> int | None:
    return getattr(node, "end_lineno", None)


def _call_name(expr: ast.expr) -> str | None:
    """提取调用表达式的可读名称（``foo()`` → foo，``x.bar()`` → bar）。"""
    if isinstance(expr, ast.Call):
        func = expr.func
        if isinstance(func, ast.Name):
            return func.id
        if isinstance(func, ast.Attribute):
            return func.attr
    return None


def _target_name(target: ast.expr) -> str | None:
    """提取赋值目标的可读名（``x`` → x，``self.x`` → x，``a[i]`` → a）。"""
    if isinstance(target, ast.Name):
        return target.id
    if isinstance(target, ast.Attribute):
        return target.attr
    if isinstance(target, ast.Subscript):
        return _target_name(target.value)
    return None


def _stmt(stmt: ast.stmt, ctx: str) -> dict[str, Any] | None:
    typ = type(stmt)

    if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
        kind = "method" if ctx == "class" else "function"
        params = [a.arg for a in stmt.args.args]
        return _node(kind, stmt.name, stmt.lineno, _end(stmt), params,
                     _stmts(stmt.body, "function"))

    if isinstance(stmt, ast.ClassDef):
        return _node("class", stmt.name, stmt.lineno, _end(stmt),
                     children=_stmts(stmt.body, "class"))

    if isinstance(stmt, ast.If):
        children = _stmts(stmt.body, ctx)
        if stmt.orelse:
            alt = _orelse(stmt.orelse, ctx)
            if alt:
                children.append(alt)
        return _node("if", None, stmt.lineno, _end(stmt), children=children)

    if isinstance(stmt, (ast.For, ast.AsyncFor)):
        return _node("for", None, stmt.lineno, _end(stmt),
                     children=_stmts(stmt.body, ctx))

    if isinstance(stmt, ast.While):
        return _node("while", None, stmt.lineno, _end(stmt),
                     children=_stmts(stmt.body, ctx))

    if isinstance(stmt, ast.Try):
        children = _stmts(stmt.body, ctx)
        for h in stmt.handlers:
            children.append(_node(
                "catch", (h.name if h.name else getattr(h.type, "id", None)),
                h.lineno, _end(h), children=_stmts(h.body, ctx),
            ))
        if stmt.finalbody:
            last = max((s.lineno for s in stmt.finalbody if s.lineno), default=stmt.lineno)
            end = max((_end(s) for s in stmt.finalbody if _end(s)), default=_end(stmt))
            children.append(_node("finally", None, last, end,
                                  children=_stmts(stmt.finalbody, ctx)))
        return _node("try", None, stmt.lineno, _end(stmt), children=children)

    if isinstance(stmt, ast.Return):
        return _node("return", None, stmt.lineno, _end(stmt))

    if isinstance(stmt, ast.Raise):
        return _node("throw", None, stmt.lineno, _end(stmt))

    if isinstance(stmt, ast.Import):
        name = stmt.names[0].name if stmt.names else None
        return _node("import", name, stmt.lineno, _end(stmt))

    if isinstance(stmt, ast.ImportFrom):
        return _node("import", stmt.module or "?", stmt.lineno, _end(stmt))

    if isinstance(stmt, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
        if isinstance(stmt, ast.Assign):
            name = _target_name(stmt.targets[0]) if stmt.targets else None
        elif isinstance(stmt, ast.AnnAssign):
            name = _target_name(stmt.target)
        else:
            name = _target_name(stmt.target)
        return _node("variable", name, stmt.lineno, _end(stmt))

    if isinstance(stmt, ast.Expr):
        name = _call_name(stmt.value)
        if name is not None:
            return _node("call", name, stmt.lineno, _end(stmt))
        return None

    return None


def _orelse(orelse: list[ast.stmt], ctx: str) -> dict[str, Any] | None:
    """把 ``else:`` / ``elif:`` 分支折叠为 ``else`` 或 ``else-if`` 节点。"""
    if not orelse:
        return None
    first = orelse[0]
    if isinstance(first, ast.If):
        # elif → else-if
        node = _stmt(first, ctx)
        if node is not None:
            node["type"] = "else-if"
        return node
    # 普通 else 块
    line = min((s.lineno for s in orelse if s.lineno), default=None)
    end = max((_end(s) for s in orelse if _end(s)), default=None)
    return _node("else", None, line, end, children=_stmts(orelse, ctx))


def _stmts(body: list[ast.stmt], ctx: str,
           out: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    if out is None:
        out = []
    for s in body:
        node = _stmt(s, ctx)
        if node is not None:
            out.append(node)
    return out


def parse_python(source: str) -> dict[str, Any]:
    """解析 Python 源文件，返回结构 AST 树（根节点 ``type="program"``）。"""
    tree = ast.parse(source)
    end_line = source.count("\n") + 1
    root = _node("program", None, 1, end_line, children=_stmts(tree.body, "top"))
    return root
