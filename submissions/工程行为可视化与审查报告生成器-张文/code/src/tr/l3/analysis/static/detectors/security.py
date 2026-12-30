"""S-SEC-001 / S-SEC-002 可疑命令执行与动态执行（§8.2 SECURITY）。

保守匹配，均有正负例：
- S-SEC-001 命中 ``os.system`` / ``os.popen``（恒可疑）或 ``subprocess.*(shell=True)``
  （仅显式 shell=True 才命中；合法 ``subprocess.run([...])`` 不命中）。
- S-SEC-002 命中裸 ``eval`` / ``exec`` 调用。
"""

from __future__ import annotations

import ast

from tr.l3.analysis.static.base import StaticAnalysisContext
from tr.l3.analysis.static.catalog import make_finding

_SUBPROCESS_CALLS = {"call", "Popen", "run", "check_call", "check_output"}


def _shell_true(node: ast.Call) -> bool:
    for kw in node.keywords:
        if kw.arg == "shell" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
            return True
    return False


class CommandExecutionDetector:
    rule_id = "S-SEC-001"
    mode = "scan"
    base_capable = True

    def detect(self, ctx: StaticAnalysisContext) -> list:
        findings = []
        for path, source in ctx.final_files.items():
            if not path.endswith(".py"):
                continue
            try:
                tree = ast.parse(source)
            except SyntaxError:
                continue
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call):
                    continue
                fn = node.func
                hit = ""
                if isinstance(fn, ast.Attribute) and fn.attr in ("system", "popen"):
                    hit = f"os.{fn.attr}"
                elif isinstance(fn, ast.Attribute) and fn.attr in _SUBPROCESS_CALLS and _shell_true(node):
                    hit = f"subprocess.{fn.attr}(shell=True)"
                if hit:
                    findings.append(make_finding(
                        "S-SEC-001", scope=ctx.scope, file_path=path,
                        start_line=node.lineno, end_line=node.end_lineno,
                        description=f"可疑命令执行：{hit}",
                        detector=self.__class__.__name__,
                        recommendation="用参数数组（list）替代 shell 字符串拼接，避免命令注入。",
                    ))
        return findings


class DynamicExecutionDetector:
    rule_id = "S-SEC-002"
    mode = "scan"
    base_capable = True

    def detect(self, ctx: StaticAnalysisContext) -> list:
        findings = []
        for path, source in ctx.final_files.items():
            if not path.endswith(".py"):
                continue
            try:
                tree = ast.parse(source)
            except SyntaxError:
                continue
            for node in ast.walk(tree):
                if (isinstance(node, ast.Call)
                        and isinstance(node.func, ast.Name)
                        and node.func.id in ("eval", "exec")):
                    findings.append(make_finding(
                        "S-SEC-002", scope=ctx.scope, file_path=path,
                        start_line=node.lineno, end_line=node.end_lineno,
                        description=f"可疑动态执行：{node.func.id}()",
                        detector=self.__class__.__name__,
                        recommendation="避免直接执行不可信字符串；改用显式白名单或解析器。",
                    ))
        return findings
