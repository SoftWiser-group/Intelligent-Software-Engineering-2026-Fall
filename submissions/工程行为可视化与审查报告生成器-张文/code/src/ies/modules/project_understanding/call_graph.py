"""符号级调用图（P2.3）。

从工作区快照用 Python AST 提取函数/方法调用边，输出可查询的调用图
（``callers_of`` / ``callees_of`` / ``transitive_callers_of``）。非 Python
语言不做调用边提取，仅在图上标注「未覆盖语言」（§9.4 边界：允许未知/不完整）。
图不建表，作为分析产物经 ``to_dict`` 序列化（扩 ``dependency_graph.json`` 或
snapshot manifest）。
"""

from __future__ import annotations

from ies.modules.project_understanding.ast_utils import parse_calls
from ies.modules.project_understanding.parsers import get_parser, language_for
from ies.modules.project_understanding.snapshot import WorkspaceSnapshot


class CallGraph:
    """符号级调用图（有向，caller -> callee，二者均为 qualified_name）。"""

    def __init__(self, root: str = ""):
        self.root = root
        self._callees: dict[str, set[str]] = {}
        self._callers: dict[str, set[str]] = {}
        self.uncertain_languages: set[str] = set()

    def add_edge(self, caller: str, callee: str) -> None:
        if caller == callee:
            return
        self._callees.setdefault(caller, set()).add(callee)
        self._callers.setdefault(callee, set()).add(caller)

    @property
    def nodes(self) -> set[str]:
        return set(self._callees) | set(self._callers)

    @property
    def edges(self) -> list[tuple[str, str]]:
        result: list[tuple[str, str]] = []
        for src in sorted(self._callees):
            for dst in sorted(self._callees[src]):
                result.append((src, dst))
        return result

    def callees_of(self, symbol: str) -> set[str]:
        return set(self._callees.get(symbol, ()))

    def callers_of(self, symbol: str) -> set[str]:
        return set(self._callers.get(symbol, ()))

    def transitive_callers_of(self, symbol: str) -> set[str]:
        """symbol 的（传递）调用方闭包（不含 symbol 自身）。"""
        seen: set[str] = set()
        stack = [symbol]
        while stack:
            n = stack.pop()
            for caller in self._callers.get(n, ()):
                if caller not in seen:
                    seen.add(caller)
                    stack.append(caller)
        return seen

    def is_empty(self) -> bool:
        return not self._callees

    def to_dict(self) -> dict:
        return {
            "root": self.root,
            "nodes": sorted(self.nodes),
            "edges": [list(e) for e in self.edges],
            "uncertain_languages": sorted(self.uncertain_languages),
        }


def _resolve(callee: str, qnames: set[str], name_index: dict[str, set[str]]) -> str:
    """把原始调用名归一化到符号 qualified_name（best-effort）。

    ``Class.method`` / 顶层函数名直接命中；跨模块 ``util.foo`` 之类退回按
    末段名字在全局符号表里唯一匹配。歧义时保留原始名（外部库 / 多义符号）。
    """
    if callee in qnames:
        return callee
    name = callee.rsplit(".", 1)[-1]
    matches = name_index.get(name, set())
    if len(matches) == 1:
        return next(iter(matches))
    return callee


def build_call_graph(snapshot: WorkspaceSnapshot) -> CallGraph:
    """从工作区快照构建符号级调用图（仅 Python；其余语言标注未覆盖）。"""
    graph = CallGraph(root=snapshot.root)

    qnames: set[str] = set()
    name_index: dict[str, set[str]] = {}
    python_files: list[str] = []
    for path, content in snapshot.files.items():
        parser = get_parser(path)
        if parser is None:
            continue
        if parser.name != "python_ast":
            lang = language_for(path)
            if lang:
                graph.uncertain_languages.add(lang)
            continue
        python_files.append(path)
        for sym in parser.parse(content).symbols:
            qnames.add(sym.qualified_name)
            name_index.setdefault(sym.name, set()).add(sym.qualified_name)

    for path in python_files:
        content = snapshot.files[path]
        for edge in parse_calls(content):
            graph.add_edge(edge.caller, _resolve(edge.callee, qnames, name_index))

    return graph
