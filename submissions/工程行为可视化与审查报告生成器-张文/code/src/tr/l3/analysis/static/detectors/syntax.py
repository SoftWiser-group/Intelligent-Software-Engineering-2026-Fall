"""S-COR-001 语法/解析失败（§8.2 CORRECTNESS）。

对每个 ``.py`` 文件执行 ``ast.parse``；``SyntaxError`` 即确定性缺陷（confidence=1.0）。
读 ``final_files``（Base 侧重扫由引擎注入 Base 内容）。
"""

from __future__ import annotations

import ast

from tr.l3.analysis.static.base import StaticAnalysisContext
from tr.l3.analysis.static.catalog import make_finding


class SyntaxErrorDetector:
    rule_id = "S-COR-001"
    mode = "scan"
    base_capable = True

    def detect(self, ctx: StaticAnalysisContext) -> list:
        findings = []
        for path, source in ctx.final_files.items():
            if not path.endswith(".py"):
                continue
            try:
                ast.parse(source)
            except SyntaxError as exc:
                line = exc.lineno
                findings.append(make_finding(
                    "S-COR-001", scope=ctx.scope, file_path=path,
                    start_line=line, end_line=line,
                    description=f"{path}:{line or '?'} 语法错误：{exc.msg}",
                    detector=self.__class__.__name__,
                    recommendation="修复语法错误后再继续分析。",
                ))
        return findings
