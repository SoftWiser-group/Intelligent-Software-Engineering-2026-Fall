"""M1 静态分析工具：用 Python ``ast`` 提取模块结构（类/函数/import）。

设计文档 §2.1 强调：图表不应交给 LLM 自由绘制，而要用 AST / 静态分析提取
真实代码结构。本模块是 M1 结构分析与依赖图共用的 AST 解析入口。
"""

import ast
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Import:
    """一条 import：module 名与相对层级（level=0 为绝对导入）。"""

    module: str
    level: int = 0


@dataclass
class ModuleSymbols:
    """一个 Python 模块的顶层符号与全部 import。"""

    classes: list[str] = field(default_factory=list)
    functions: list[str] = field(default_factory=list)
    imports: list[Import] = field(default_factory=list)


def parse_module(source: str) -> ModuleSymbols:
    """解析源文件，返回顶层类/函数与全部 import。语法错误时返回空结构。"""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return ModuleSymbols()

    classes: list[str] = []
    functions: list[str] = []
    imports: list[Import] = []

    # import 可能出现在任何作用域，遍历整棵树
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.append(Import(alias.name, 0))
        elif isinstance(node, ast.ImportFrom):
            imports.append(Import(node.module or "", node.level))

    # 顶层类/函数代表模块对外提供的符号
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            classes.append(node.name)
        elif isinstance(node, ast.FunctionDef):
            functions.append(node.name)

    return ModuleSymbols(classes=classes, functions=functions, imports=imports)


@dataclass
class SymbolInfo:
    """单个代码符号（类 / 函数 / 方法），带位置、签名与归属。

    相比 :class:`ModuleSymbols`（仅顶层类/函数名），本结构用于 L2 持久化
    到 ``project_symbols`` 表：``kind`` 取值 ``CLASS`` / ``FUNCTION`` /
    ``METHOD``；``qualified_name`` 用点号表示归属（类方法为 ``Class.method``，
    顶层函数为其函数名）；``parent_qualified_name`` 仅方法/嵌套类非空，指向
    其父符号（方法指向所属类）。
    """

    name: str
    kind: str  # CLASS / FUNCTION / METHOD
    qualified_name: str
    start_line: int
    end_line: int
    start_col: int
    end_col: int
    signature: str | None = None
    parent_qualified_name: str | None = None


def _signature(node: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
    """返回 ``name(args) -> return`` 形式的紧凑签名。"""
    args = ast.unparse(node.args)
    ret = f" -> {ast.unparse(node.returns)}" if node.returns else ""
    return f"{node.name}({args}){ret}"


def parse_symbols(source: str) -> list[SymbolInfo]:
    """解析源文件，返回带位置与归属的符号列表。

    顶层 ``class`` → CLASS、顶层 ``def``/``async def`` → FUNCTION、类内
    ``def``/``async def`` → METHOD（``parent_qualified_name`` 指向所属类）。
    语法错误时返回空列表（与 :func:`parse_module` 行为一致）。
    """
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return []

    symbols: list[SymbolInfo] = []

    def _make(node: ast.FunctionDef | ast.AsyncFunctionDef, kind: str,
              qualified_name: str, parent: str | None) -> SymbolInfo:
        return SymbolInfo(
            name=node.name,
            kind=kind,
            qualified_name=qualified_name,
            start_line=node.lineno,
            end_line=node.end_lineno or node.lineno,
            start_col=node.col_offset,
            end_col=node.end_col_offset or node.col_offset,
            signature=_signature(node),
            parent_qualified_name=parent,
        )

    def visit_class(cls: ast.ClassDef, parent: str | None) -> None:
        qualified = f"{parent}.{cls.name}" if parent else cls.name
        symbols.append(SymbolInfo(
            name=cls.name,
            kind="CLASS",
            qualified_name=qualified,
            start_line=cls.lineno,
            end_line=cls.end_lineno or cls.lineno,
            start_col=cls.col_offset,
            end_col=cls.end_col_offset or cls.col_offset,
            parent_qualified_name=parent,
        ))
        for sub in cls.body:
            if isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef)):
                symbols.append(
                    _make(sub, "METHOD", f"{qualified}.{sub.name}", qualified))
            elif isinstance(sub, ast.ClassDef):
                visit_class(sub, qualified)

    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            visit_class(node, None)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            symbols.append(_make(node, "FUNCTION", node.name, None))

    return symbols


@dataclass(frozen=True)
class SyntaxIssue:
    """一个 Python 源文件的语法错误诊断（§5.13.2 阶段 C 的显式记录）。"""

    line: int | None
    col: int | None
    msg: str


def syntax_error(source: str) -> SyntaxIssue | None:
    """返回源文件的语法错误诊断；无错误返回 ``None``。

    与 :func:`parse_module` / :func:`parse_symbols`（语法错误时**静默**返回
    空结构）相反，本函数把解析失败**显式**暴露出来——阶段 C 要求「有语法错误
    的文件不能从项目结构中消失」，因此结构层要用它给节点打
    ``parser_status="FAILED"`` 并把错误写进节点 metadata。
    """
    try:
        ast.parse(source)
    except SyntaxError as e:
        return SyntaxIssue(
            line=getattr(e, "lineno", None),
            col=getattr(e, "offset", None),
            msg=getattr(e, "msg", None) or str(e),
        )
    return None


@dataclass
class CallEdge:
    """一条符号级调用边（caller 调用 callee，二者均为 qualified_name）。"""

    caller: str
    callee: str


def _dotted_name(node: ast.AST) -> str | None:
    """把 ``os.path.join`` 之类的 Attribute 链还原为点号字符串。"""
    parts: list[str] = []
    cur = node
    while isinstance(cur, ast.Attribute):
        parts.append(cur.attr)
        cur = cur.value
    if isinstance(cur, ast.Name):
        parts.append(cur.id)
        return ".".join(reversed(parts))
    return None


def _resolve_callee(func: ast.AST, current_class: str | None) -> str | None:
    """把调用目标还原为 qualified_name（best-effort）。

    - 裸名 ``foo`` → ``foo``
    - ``self.m`` / ``cls.m`` → ``Class.m``（需当前类上下文）
    - ``Class.m`` / ``module.func`` → 点号链原样返回
    """
    if isinstance(func, ast.Name):
        return func.id
    if isinstance(func, ast.Attribute):
        if isinstance(func.value, ast.Name) and func.value.id in ("self", "cls"):
            return f"{current_class}.{func.attr}" if current_class else func.attr
        return _dotted_name(func)
    return None


class _CallCollector(ast.NodeVisitor):
    """遍历 AST，收集「最内层函数/方法」对每个 ``ast.Call`` 的调用边。"""

    def __init__(self) -> None:
        self.edges: list[CallEdge] = []
        self._class: list[str] = []
        self._func: list[str] = []

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        qname = f"{self._class[-1]}.{node.name}" if self._class else node.name
        self._class.append(qname)
        self.generic_visit(node)
        self._class.pop()

    def _visit_func(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        cls = self._class[-1] if self._class else None
        qname = f"{cls}.{node.name}" if cls else node.name
        self._func.append(qname)
        self.generic_visit(node)
        self._func.pop()

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._visit_func(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._visit_func(node)

    def visit_Call(self, node: ast.Call) -> None:
        if self._func:
            caller = self._func[-1]
            callee = _resolve_callee(
                node.func, self._class[-1] if self._class else None
            )
            if callee:
                self.edges.append(CallEdge(caller=caller, callee=callee))
        self.generic_visit(node)


def parse_calls(source: str) -> list[CallEdge]:
    """提取函数/方法调用边（P2.3 符号级调用图输入）。语法错误时返回空列表。"""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return []
    collector = _CallCollector()
    collector.visit(tree)
    return collector.edges
