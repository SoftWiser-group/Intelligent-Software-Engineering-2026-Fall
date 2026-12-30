"""行为轨迹危险检测的上下文与协议（开发文档 §9，★ P4）。

与静态缺陷检测（§8）**完全独立**（冻结边界 B2）：输入是 events/changes/task_context，
证据来源是 L2_EVENT / L2_CHANGE，domain=AGENT_BEHAVIOR，永不与静态缺陷合并。

数据契约：:class:`BehaviorAnalysisContext` 是行为检测输入上下文，至少包含事件、
修改、任务上下文、Base 节点（用于「覆盖 Base 已存在文件」类规则）与阈值。

阈值（§17.2）不硬编码在检测器里，集中在此处的默认值，运行时可由 YAML 覆盖。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol

from tr.l3.models.finding import Finding

# §17.2 behavior_rules.yaml 默认阈值（初始值，需对照实验调参，非通用安全阈值）。
DEFAULT_THRESHOLDS: dict[str, Any] = {
    "bulk_delete": {"window_seconds": 30, "min_count": 5},
    "repeated_failure": {"window_seconds": 120, "min_count": 3},
    "abnormal_tool_burst": {"window_seconds": 60, "max_calls": 40},
    "unusual_file_burst": {"window_seconds": 60, "min_count": 10},
    "noop_loop": {"min_count": 3},
    "process_exit": {"allowed_codes": [0]},
}

# 生成产物路径片段：命中即视为「非用户文件」，B2-002 覆盖规则对这类文件不报警。
GENERATED_PATH_MARKERS = (
    "__pycache__", ".pyc", ".pyo", "node_modules", "/build/", "/dist/",
    ".egg-info", "/.git/", ".lock",
)


@dataclass
class BehaviorAnalysisContext:
    """行为检测输入上下文（§9）。纯数据，供各 B#-### 规则共享。"""

    # 范围标识：用于 finding_id 稳定哈希（§7.4），取 run_id。
    scope: str = ""
    workspace_root: str = ""

    # L2 行为事件 / 修改记录（只读）。
    events: list[Any] = field(default_factory=list)
    changes: list[Any] = field(default_factory=list)

    # 任务上下文（授权范围 / 受限路径），由调用方显式提供；None = 无约束上下文。
    task_context: Any | None = None

    # Base 快照节点（判断「Base 已存在」），与 node_id → relative_path 映射。
    base_nodes: list[Any] = field(default_factory=list)
    node_path: dict[str, str] = field(default_factory=dict)

    thresholds: dict[str, Any] = field(default_factory=lambda: dict(DEFAULT_THRESHOLDS))


@dataclass
class BehaviorAnalysisResult:
    """引擎产出：AGENT_BEHAVIOR 发现 + 每规则可用性状态。"""

    findings: list[Finding] = field(default_factory=list)
    data_status: dict[str, str] = field(default_factory=dict)


class BehaviorDetector(Protocol):
    """B#-### 规则检测器协议（§9.3）。"""

    rule_id: str

    def detect(self, context: BehaviorAnalysisContext) -> list[Finding]: ...
