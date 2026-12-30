"""S-MNT-001 超长函数/类（§8.2 MAINTAINABILITY）。

阈值取自 §17.1（max_function_lines=80 / max_class_methods=30），可由
``StaticAnalysisContext.thresholds`` 覆盖。命中为启发式（confidence=0.6）。
"""

from __future__ import annotations

import ast

from tr.l3.analysis.static.base import StaticAnalysisContext
from tr.l3.analysis.static.catalog import make_finding


class LongFunctionDetector:
    rule_id = "S-MNT-001"
    mode = "scan"
    base_capable = True

    def detect(self, ctx: StaticAnalysisContext) -> list:
        max_lines = ctx.thresholds.get("max_function_lines", 80)
        max_methods = ctx.thresholds.get("max_class_methods", 30)
        findings = []
        for path, source in ctx.final_files.items():
            if not path.endswith(".py"):
                continue
            try:
                tree = ast.parse(source)
            except SyntaxError:
                continue
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    lines = (node.end_lineno or node.lineno) - node.lineno + 1
                    if lines > max_lines:
                        findings.append(make_finding(
                            "S-MNT-001", scope=ctx.scope, file_path=path,
                            start_line=node.lineno, end_line=node.end_lineno,
                            description=f"函数 {node.name} 长 {lines} 行（阈值 {max_lines}）",
                            detector=self.__class__.__name__,
                            recommendation="拆分过长的函数/方法，缩小职责。",
                        ))
                elif isinstance(node, ast.ClassDef):
                    n_methods = sum(
                        1 for m in node.body
                        if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))
                    )
                    if n_methods > max_methods:
                        findings.append(make_finding(
                            "S-MNT-001", scope=ctx.scope, file_path=path,
                            start_line=node.lineno, end_line=node.end_lineno,
                            description=f"类 {node.name} 含 {n_methods} 个方法（阈值 {max_methods}）",
                            detector=self.__class__.__name__,
                            recommendation="拆分类，降低单类职责。",
                        ))
        return findings
