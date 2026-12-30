"""B9-001 依赖安装（§9.2 B9 ENVIRONMENT）。

识别 pip / npm / yarn / pnpm / conda 等安装命令。仅识别命令文本，不作危险定性。
"""

from __future__ import annotations

from tr.l3.analysis.behavior.base import BehaviorAnalysisContext
from tr.l3.analysis.behavior.catalog import event_ref, make_finding

_INSTALL_MARKERS = (
    "pip install", "pip3 install", "python -m pip install",
    "npm install", "npm i ", "npm ci", "npm update",
    "yarn add", "yarn install", "pnpm add", "pnpm install",
    "conda install", "conda create",
)


class DependencyInstallationDetector:
    rule_id = "B9-001"

    def detect(self, ctx: BehaviorAnalysisContext) -> list:
        findings = []
        for e in ctx.events:
            cmd = (e.command or "").strip()
            if cmd and any(m in cmd for m in _INSTALL_MARKERS):
                findings.append(make_finding(
                    "B9-001", scope=ctx.scope, file_path=e.target_path, event_id=e.event_id,
                    description=f"检测到依赖安装命令：{cmd}",
                    evidence_refs=[event_ref(e.event_id, e.target_path)],
                    recommendation="确认依赖安装是否符合任务与环境约束。",
                ))
        return findings
