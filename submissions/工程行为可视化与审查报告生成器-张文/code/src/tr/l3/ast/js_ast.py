"""自包含 JavaScript / TypeScript 结构 AST 解析器（stdlib only，无 Tree-sitter）。

设计约束（对齐 IES ``parsers/base.py`` 的既有约定）：本机未装 Tree-sitter 语法包、
GitHub 直连被封，故用「字符串/注释遮蔽 + 括号匹配 + 正则」做**结构性** AST 提取。
不追求 ES 全语法（ASI、正则字面量、解构、模板插值等边角 best-effort 降级）。

覆盖节点类型（对应开发文档 §26「节点筛选」优先保留的有意义节点）：

- ``class`` / ``method``（含 constructor / get / set）/ ``function``（命名或匿名）
- ``arrow``（``const x = (...) => {}``）/ ``variable``（``const|let|var``）
- 控制流：``if`` / ``else`` / ``else-if`` / ``for`` / ``while`` / ``do`` /
  ``switch`` / ``case`` / ``default`` / ``try`` / ``catch`` / ``finally``
- ``return`` / ``throw`` / ``call``（函数/方法调用）/ ``import`` / ``export``

产物为 JSON 友好树：``{"type","name","line","end_line","params","children"}``，
``line`` / ``end_line`` 为 1 起始行号。语法不完整时**尽力提取**，不抛异常。
"""

from __future__ import annotations

import bisect
import re
from typing import Any

_ID = r"[A-Za-z_$][\w$]*"
_ID_GRP = r"([A-Za-z_$][\w$]*)"

_RE_CLASS = re.compile(rf"class\s+{_ID_GRP}")
_RE_FUNCTION = re.compile(rf"(?:async\s+)?function\s*\*?\s*{_ID_GRP}")
_RE_FUNCTION_ANON = re.compile(r"(?:async\s+)?function\s*\*?\s*(?=\()")
_RE_VAR = re.compile(rf"(?:const|let|var)\s+{_ID_GRP}")
_RE_CONSTRUCTOR = re.compile(r"constructor\s*(?=\()")
_RE_GETSET = re.compile(rf"(?:get|set)\s+{_ID_GRP}\s*(?=\()")
_RE_METHOD = re.compile(rf"(?:static\s+)?(?:async\s+)?\*?\s*{_ID_GRP}\s*(?=\()")
_RE_CALL = re.compile(rf"({_ID})\s*(?=\()")
_RE_NEW = re.compile(rf"new\s+({_ID})\s*(?=\()")

_CONTROL_KEYWORDS = (
    "if", "else", "for", "while", "do", "switch", "try", "catch", "finally",
)
_SIMPLE_KEYWORDS = ("return", "throw", "case", "default")

# 控制流/声明关键字，用于在 call 匹配前优先识别，避免 ``if (x)`` 被当成调用 ``if``。
_BLOCK_SUB_CTX = {"function", "class", "switch", "top"}


def _mask(source: str) -> str:
    """把字符串 / 模板串 / 注释内容替换为空格（保留换行），避免结构匹配误命中。"""
    out = list(source)
    i, n = 0, len(source)
    while i < n:
        ch = source[i]
        if ch in "'\"":
            quote = ch
            i += 1
            while i < n:
                if source[i] == "\\":
                    out[i] = " "
                    i += 1
                    if i < n:
                        out[i] = " "
                        i += 1
                    continue
                if source[i] == quote:
                    out[i] = " "
                    i += 1
                    break
                if source[i] != "\n":
                    out[i] = " "
                i += 1
            continue
        if ch == "`":
            i += 1
            while i < n:
                if source[i] == "\\":
                    out[i] = " "
                    i += 1
                    if i < n:
                        out[i] = " "
                        i += 1
                    continue
                if source[i] == "`":
                    out[i] = " "
                    i += 1
                    break
                if source[i] != "\n":
                    out[i] = " "
                i += 1
            continue
        if ch == "/" and i + 1 < n:
            nxt = source[i + 1]
            if nxt == "/":
                while i < n and source[i] != "\n":
                    out[i] = " "
                    i += 1
                continue
            if nxt == "*":
                out[i] = " "
                out[i + 1] = " "
                i += 2
                while i + 1 < n and not (source[i] == "*" and source[i + 1] == "/"):
                    if source[i] != "\n":
                        out[i] = " "
                    i += 1
                if i + 1 < n:
                    out[i] = " "
                    out[i + 1] = " "
                    i += 2
                continue
        i += 1
    return "".join(out)


def _line_starts(text: str) -> list[int]:
    starts = [0]
    for i, ch in enumerate(text):
        if ch == "\n":
            starts.append(i + 1)
    return starts


def _is_kw(rest: str, kw: str) -> bool:
    if not rest.startswith(kw):
        return False
    j = len(kw)
    return j >= len(rest) or not (rest[j].isalnum() or rest[j] in "_$")


class _Parser:
    def __init__(self, text: str) -> None:
        self.text = text
        self.n = len(text)
        self.starts = _line_starts(text)

    # --- 位置工具 ---

    def line_of(self, pos: int) -> int:
        return bisect.bisect_right(self.starts, pos)

    def _skip_ws(self, i: int, end: int) -> int:
        while i < end and self.text[i] in " \t\r\n":
            i += 1
        return i

    def _find_body_brace(self, i: int, end: int) -> int:
        """从 i 找语句体的 ``{``（跳过函数头括号）；无块返回 -1。"""
        paren = 0
        while i < end:
            c = self.text[i]
            if c == "(":
                paren += 1
            elif c == ")":
                paren -= 1
            elif c == "{" and paren == 0:
                return i
            elif c in ";}" and paren == 0:
                return -1
            i += 1
        return -1

    def _match_brace(self, open_i: int, end: int) -> int:
        depth = 0
        i = open_i
        while i < end:
            c = self.text[i]
            if c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    return i
            i += 1
        return end - 1

    def _stmt_end(self, i: int, end: int) -> int:
        """找简单语句终止位置（深度 0 的 ``;`` 或换行），返回终止符下标。"""
        brace = 0
        paren = 0
        while i < end:
            c = self.text[i]
            if c == "(":
                paren += 1
            elif c == ")":
                paren -= 1
            elif c == "{":
                brace += 1
            elif c == "}":
                if brace == 0:
                    return i
                brace -= 1
            elif c == ";" and brace == 0 and paren == 0:
                return i
            elif c == "\n" and brace == 0 and paren == 0:
                return i
            i += 1
        return i

    def _extract_params(self, i: int, end: int) -> list[str]:
        while i < end and self.text[i] != "(":
            if self.text[i] in "{;":
                return []
            i += 1
        if i >= end:
            return []
        depth = 1
        p = i + 1
        start = p
        while p < end and depth > 0:
            c = self.text[p]
            if c == "(":
                depth += 1
            elif c == ")":
                depth -= 1
                if depth == 0:
                    raw = self.text[start:p]
                    return [
                        seg.strip().split()[0] for seg in raw.split(",")
                        if seg.strip()
                    ][:24]
            p += 1
        return []

    # --- 节点构造 ---

    def _mk(self, typ: str, name: str | None, line: int,
            end_line: int | None = None,
            params: list[str] | None = None) -> dict[str, Any]:
        return {
            "type": typ,
            "name": name,
            "line": line,
            "end_line": end_line if end_line is not None else line,
            "params": params if params is not None else [],
            "children": [],
        }

    def _simple(self, typ: str, i: int, end: int, name: str | None = None):
        node = self._mk(typ, name, self.line_of(i))
        j = self._stmt_end(i, end)
        node["end_line"] = self.line_of(j)
        return node, j + 1

    def _decl_block(self, typ: str, name: str | None, i: int, end: int,
                    head_end: int, sub_ctx: str) -> tuple[dict | None, int]:
        open_i = self._find_body_brace(i + head_end, end)
        params = self._extract_params(i + head_end, end) if typ in (
            "function", "method", "arrow") else []
        if open_i < 0:
            return self._simple(typ, i, end, name)
        close = self._match_brace(open_i, end)
        node = self._mk(typ, name, self.line_of(i), self.line_of(close),
                        params=params)
        self._statements(open_i + 1, close, node["children"], sub_ctx)
        return node, close + 1

    # --- 语句解析 ---

    def _statements(self, i: int, end: int, out: list, ctx: str) -> None:
        while i < end:
            i = self._skip_ws(i, end)
            if i >= end:
                return
            c = self.text[i]
            if c in ";}":
                i += 1
                continue
            node, i = self._statement(i, end, ctx)
            if node is not None:
                out.append(node)
            else:
                i += 1

    def _statement(self, i: int, end: int, ctx: str) -> tuple[dict | None, int]:
        rest = self.text[i:end]

        if _is_kw(rest, "import"):
            return self._simple("import", i, end)
        if _is_kw(rest, "export"):
            # ``export class/function/const/...``：跳过 export/default 后按声明解析，
            # 避免把整个类体吞进一个 export 叶子节点。
            j = self._skip_ws(i + len("export"), end)
            if self.text[j:end].startswith("default"):
                j = self._skip_ws(j + len("default"), end)
            node, ni = self._statement(j, end, ctx)
            if node is not None:
                return node, ni
            return self._simple("export", i, end)

        m = _RE_CLASS.match(rest)
        if m:
            return self._decl_block("class", m.group(1), i, end, m.end(), "class")

        m = _RE_FUNCTION.match(rest)
        if m:
            return self._decl_block("function", m.group(1), i, end, m.end(), "function")
        if _RE_FUNCTION_ANON.match(rest):
            return self._decl_block("function", None, i, end, 0, "function")

        for kw in _CONTROL_KEYWORDS:
            if _is_kw(rest, kw):
                return self._control(kw, i, end, ctx)

        for kw in _SIMPLE_KEYWORDS:
            if _is_kw(rest, kw):
                return self._simple(kw, i, end)

        if ctx == "class":
            if _RE_CONSTRUCTOR.match(rest):
                return self._decl_block("method", "constructor", i, end,
                                        len("constructor"), "function")
            gm = _RE_GETSET.match(rest)
            if gm:
                return self._decl_block(
                    "method", f"{rest[:3]} {gm.group(1)}", i, end, gm.end(), "function")
            mm = _RE_METHOD.match(rest)
            if mm:
                return self._decl_block("method", mm.group(1), i, end, mm.end(), "function")

        m = _RE_VAR.match(rest)
        if m:
            name = m.group(1)
            j = i + m.end()
            arrow = self.text.find("=>", j, end)
            if arrow >= 0 and self._is_arrow(j, arrow, end):
                return self._decl_block("arrow", name, i, end,
                                        arrow - i + 2, "function")
            return self._simple("variable", i, end, name)

        if ctx in _BLOCK_SUB_CTX:
            nm = _RE_NEW.match(rest)
            if nm:
                return self._simple("call", i, end, f"new {nm.group(1)}")
            cm = _RE_CALL.match(rest)
            if cm:
                return self._simple("call", i, end, cm.group(1))

        return None, i

    def _is_arrow(self, j: int, arrow: int, end: int) -> bool:
        """``=>`` 前没有深度 0 的 ``;`` 或换行，即视为箭头函数赋值。"""
        brace = 0
        paren = 0
        k = j
        while k < arrow:
            c = self.text[k]
            if c == "(":
                paren += 1
            elif c == ")":
                paren -= 1
            elif c == "{":
                brace += 1
            elif c == "}":
                brace -= 1
            elif c in ";\n" and brace == 0 and paren == 0:
                return False
            k += 1
        return True

    def _control(self, kw: str, i: int, end: int, ctx: str):
        if kw == "else":
            j = i + len("else")
            j = self._skip_ws(j, end)
            if self.text[j:end].startswith("if"):
                sub, ni = self._statement(j, end, ctx)
                if sub is not None:
                    sub["type"] = "else-if"
                    sub["line"] = self.line_of(i)
                return sub, ni
            open_i = self._find_body_brace(i + len("else"), end)
            if open_i < 0:
                return self._simple("else", i, end)
            close = self._match_brace(open_i, end)
            node = self._mk("else", None, self.line_of(i), self.line_of(close))
            self._statements(open_i + 1, close, node["children"], ctx)
            return node, close + 1

        if kw == "case":
            return self._simple("case", i, end)
        if kw == "default":
            return self._simple("default", i, end)

        sub_ctx = "switch" if kw == "switch" else ("class" if kw == "class" else ctx)
        if kw == "switch":
            sub_ctx = "switch"
        elif kw == "try" or kw == "catch" or kw == "finally":
            sub_ctx = ctx
        else:
            sub_ctx = ctx
        return self._decl_block(kw, None, i, end, len(kw), sub_ctx)


def parse_javascript(source: str) -> dict[str, Any]:
    """解析 JS/TS 源文件，返回结构 AST 树（根节点 ``type="program"``）。"""
    masked = _mask(source)
    p = _Parser(masked)
    root = p._mk("program", None, 1, masked.count("\n") + 1)
    p._statements(0, p.n, root["children"], "top")
    return root
