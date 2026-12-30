"""M1 依赖图：从工作区快照解析各语言 import，构建可查询的依赖关系。

依赖图回答 M2 工程合理性规则的关键问题：「目标文件是否是被授权文件的
（传递）依赖？」——若是，则修改它是必要联动而非越权。

import 的解析由各语言解析器（``parsers`` 注册表）负责：Python 用 AST、
其余语言用正则 best-effort。
"""

from ies.modules.project_understanding.parsers import get_parser
from ies.modules.project_understanding.snapshot import WorkspaceSnapshot


class DependencyGraph:
    """文件级依赖图（有向，src -> dst 表示 src import dst）。"""

    def __init__(self, root: str = ""):
        self.root = root
        self._adj: dict[str, set[str]] = {}
        self._rev: dict[str, set[str]] = {}

    def add_edge(self, src: str, dst: str) -> None:
        if src == dst:
            return
        self._adj.setdefault(src, set()).add(dst)
        self._rev.setdefault(dst, set()).add(src)

    @property
    def nodes(self) -> set[str]:
        return set(self._adj) | set(self._rev)

    @property
    def edges(self) -> list[tuple[str, str]]:
        result: list[tuple[str, str]] = []
        for src in sorted(self._adj):
            for dst in sorted(self._adj[src]):
                result.append((src, dst))
        return result

    def dependencies_of(self, node: str) -> set[str]:
        return set(self._adj.get(node, ()))

    def dependents_of(self, node: str) -> set[str]:
        return set(self._rev.get(node, ()))

    def transitive_dependencies_of(self, node: str) -> set[str]:
        """node 的（传递）依赖闭包。"""
        seen: set[str] = set()
        stack = [node]
        while stack:
            n = stack.pop()
            for dep in self._adj.get(n, ()):
                if dep not in seen:
                    seen.add(dep)
                    stack.append(dep)
        return seen

    def is_dependency(self, candidate: str, roots: list[str]) -> bool:
        """candidate 是否是任一 root 的（传递）依赖。"""
        for root in roots:
            if root not in self._adj:
                continue
            if candidate in self.transitive_dependencies_of(root):
                return True
        return False

    def is_empty(self) -> bool:
        return not self._adj

    def to_dict(self) -> dict:
        return {
            "root": self.root,
            "nodes": sorted(self.nodes),
            "edges": [list(e) for e in self.edges],
        }


def build_dependency_graph(snapshot: WorkspaceSnapshot) -> DependencyGraph:
    """从工作区快照构建文件级依赖图（跨语言，由解析器各自解析 import）。"""
    graph = DependencyGraph(root=snapshot.root)
    for path, content in snapshot.files.items():
        parser = get_parser(path)
        if parser is None:
            continue
        for spec in parser.parse(content).imports:
            resolved = parser.resolve_import(spec, path, snapshot)
            if resolved:
                graph.add_edge(path, resolved)
    return graph
