"""静态检测引擎的上下文与协议（开发文档 §8.3 / §8.4，★ P3）。

数据契约（§8.3）：:class:`StaticAnalysisContext` 是静态检测的输入上下文，至少包含
工作区根、Final 文件内容、符号、依赖/调用边与阈值。L2 只落库 nodes/symbols，**不落库
文件内容**，因此 Final 内容由引擎启动时重扫工作区得到；Base 内容 L2 无存储，由调用方
显式提供（否则 ``base_files=None`` 表示 Base 不可扫描）。

协议（§8.3 / §8.4）：
- :class:`StaticDetector`：一条 S-* 规则的检测器。``mode="scan"`` 表示「单快照扫描」
  （读 ``final_files``/``final_symbols``，产出 ``status="OPEN"`` 的发现，由比较器判定
  六态）；``mode="diff"`` 表示「跨快照比较」（同时读 Base 与 Final，直接产出
  INTRODUCED / RESOLVED / PERSISTENT 等状态，不再走比较器）。
- :class:`ToolAdapter`：外部工具（Ruff / Bandit / Mypy / Semgrep）适配协议。子进程、
  超时、版本捕获、UNAVAILABLE / FAILED 状态区分均属适配器职责。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol

from tr.l3.models.finding import Finding

# §17.1 默认阈值（static_rules.yaml）
DEFAULT_THRESHOLDS: dict[str, int] = {
    "max_function_lines": 80,
    "max_class_methods": 30,
}


@dataclass
class StaticAnalysisContext:
    """静态检测输入上下文（§8.3）。纯数据，供各检测器共享。"""

    workspace_root: str = ""
    # 范围标识：用于 finding_id 的稳定哈希（§7.4），取 run_id 或 snapshot_id。
    scope: str = ""

    # Final 文件内容（path → source）。引擎启动时重扫工作区得到。
    final_files: dict[str, str] = field(default_factory=dict)
    # Base 文件内容。L2 不存储，调用方显式提供；None = Base 不可扫描。
    base_files: dict[str, str] | None = None

    # Final / Base 符号（L2 project_symbols）。
    final_symbols: list[Any] = field(default_factory=list)
    base_symbols: list[Any] = field(default_factory=list)

    # node_id → relative_path（Base + Final 节点合并），供符号定位文件路径。
    node_path: dict[str, str] = field(default_factory=dict)

    # 本 run 变更的文件（relative_path）；added_files ⊆ changed_files。
    changed_files: set[str] = field(default_factory=set)
    added_files: set[str] = field(default_factory=set)

    # 文件级依赖 (src_file, dst_file) 与符号级调用 (caller_qname, callee_qname)。
    dependency_edges: list[tuple[str, str]] = field(default_factory=list)
    call_edges: list[tuple[str, str]] = field(default_factory=list)

    thresholds: dict[str, int] = field(default_factory=lambda: dict(DEFAULT_THRESHOLDS))


@dataclass
class StaticAnalysisResult:
    """引擎产出：已判定状态的发现 + 每规则/工具的可用性状态。"""

    findings: list[Finding] = field(default_factory=list)
    data_status: dict[str, str] = field(default_factory=dict)


class StaticDetector(Protocol):
    """S-* 规则检测器协议（§8.3）。"""

    rule_id: str
    # "scan" = 单快照扫描（比较器判定状态）；"diff" = 跨快照比较（自带状态）。
    mode: str = "scan"
    # scan 检测器是否支持 Base 侧重扫：只读 final_files 的内容规则为 True；
    # 读依赖/调用边（基于 Final 内容重建）的规则为 False。
    base_capable: bool = True

    def detect(self, context: StaticAnalysisContext) -> list[Finding]: ...


@dataclass
class ToolExecutionResult:
    """外部工具的一次执行结果（§8.4）。"""

    tool: str
    available: bool
    exit_code: int | None = None
    stdout: str = ""
    stderr: str = ""
    version: str | None = None


class ToolAdapter(Protocol):
    """外部工具适配协议（§8.4）。"""

    name: str

    def is_available(self) -> bool: ...

    def run(self, project_root: str) -> ToolExecutionResult: ...

    def normalize(self, result: ToolExecutionResult) -> list[Finding]: ...
