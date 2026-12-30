"""S-ARC-001 模块循环依赖 与 S-ARC-003 公共接口删除/签名变化（§8.2 ARCHITECTURE）。

- S-ARC-001（mode=scan，base_capable=False）：在 Final 文件级依赖图上用 Tarjan SCC
  找出环（强连通分量 > 1 个节点即循环依赖）。依赖边基于 Final 内容重建，故不做
  Base 侧重扫。
- S-ARC-003（mode=diff）：直接跨 Base/Final 符号比较，删除→RESOLVED、签名变化→
  PERSISTENT；只统计公共符号（非下划线私有）。不经过比较器。
"""

from __future__ import annotations

from ies.l2.enums import SymbolType
from tr.l3.analysis.static.base import StaticAnalysisContext
from tr.l3.analysis.static.catalog import make_finding


class CircularDependencyDetector:
    rule_id = "S-ARC-001"
    mode = "scan"
    base_capable = False  # 依赖边基于 Final 内容重建，Base 侧不重扫

    def detect(self, ctx: StaticAnalysisContext) -> list:
        findings = []
        for component in self._strongly_connected(ctx.dependency_edges):
            if len(component) > 1:
                cycle = " -> ".join(component)
                findings.append(make_finding(
                    "S-ARC-001", scope=ctx.scope, file_path=component[0],
                    description=f"模块循环依赖：{cycle} -> {component[0]}",
                    detector=self.__class__.__name__,
                    recommendation="打破模块间循环依赖，恢复单向分层。",
                ))
        return findings

    @staticmethod
    def _strongly_connected(edges: list[tuple[str, str]]) -> list[list[str]]:
        adj: dict[str, list[str]] = {}
        for src, dst in edges:
            adj.setdefault(src, []).append(dst)
            adj.setdefault(dst, [])
        index = 0
        indices: dict[str, int] = {}
        lowlink: dict[str, int] = {}
        stack: list[str] = []
        on_stack: set[str] = set()
        result: list[list[str]] = []

        def strongconnect(v: str) -> None:
            nonlocal index
            indices[v] = index
            lowlink[v] = index
            index += 1
            stack.append(v)
            on_stack.add(v)
            for w in adj.get(v, []):
                if w not in indices:
                    strongconnect(w)
                    lowlink[v] = min(lowlink[v], lowlink[w])
                elif w in on_stack:
                    lowlink[v] = min(lowlink[v], indices[w])
            if lowlink[v] == indices[v]:
                comp: list[str] = []
                while True:
                    w = stack.pop()
                    on_stack.remove(w)
                    comp.append(w)
                    if w == v:
                        break
                result.append(comp)

        for v in list(adj):
            if v not in indices:
                strongconnect(v)
        return result


class PublicInterfaceChangeDetector:
    rule_id = "S-ARC-003"
    mode = "diff"

    def detect(self, ctx: StaticAnalysisContext) -> list:
        base = {s.qualified_name: s for s in ctx.base_symbols if self._is_public(s)}
        final = {s.qualified_name: s for s in ctx.final_symbols if self._is_public(s)}

        findings = []
        for qname, s in base.items():
            if qname not in final:
                findings.append(make_finding(
                    "S-ARC-003", scope=ctx.scope,
                    file_path=ctx.node_path.get(s.file_node_id),
                    symbol_id=s.symbol_id, start_line=s.start_line, end_line=s.end_line,
                    description=f"公共接口被删除：{qname}",
                    status="RESOLVED", detector=self.__class__.__name__,
                    recommendation="确认删除该公共接口是否破坏下游调用方。",
                ))
        for qname, s in final.items():
            b = base.get(qname)
            if b is not None and self._signature(b) != self._signature(s):
                findings.append(make_finding(
                    "S-ARC-003", scope=ctx.scope,
                    file_path=ctx.node_path.get(s.file_node_id),
                    symbol_id=s.symbol_id, start_line=s.start_line, end_line=s.end_line,
                    description=(
                        f"公共接口签名变化：{qname}（{self._signature(b)} → {self._signature(s)}）"
                    ),
                    status="PERSISTENT", detector=self.__class__.__name__,
                    recommendation="确认签名变化对下游调用方的影响。",
                ))
        return findings

    @staticmethod
    def _is_public(s) -> bool:
        return (
            s.symbol_type in (SymbolType.CLASS, SymbolType.FUNCTION, SymbolType.METHOD)
            and not s.name.startswith("_")
        )

    @staticmethod
    def _signature(s) -> str:
        return s.signature or f"{s.name}()"
