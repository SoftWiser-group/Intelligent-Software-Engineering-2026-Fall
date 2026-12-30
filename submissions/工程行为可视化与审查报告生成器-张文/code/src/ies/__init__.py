"""IES 迁移子集 —— trajectory-reporter 复用层（L1/L2）。

本包是从 IES（Independent Engineering Supervisor，独立工程监督系统）**迁移
过来的 L1/L2 必要子集**，作为 trajectory-reporter（简化版 L3：Coding Agent
工程行为理解与项目审查报告生成器）的复用基础。

迁移范围（仅依赖 pydantic + 标准库，可离线运行）：

- ``ies.core``          L1 统一数据协议（Event / Evidence / EvidenceGap / TaskContext / 枚举）。
- ``ies.ingestion``     L1 三个独立采集器（Filesystem / Git / Process）+ 归一化 + 事件总线。
- ``ies.l2``            L2 八表 SQLite + 结构持久化 + 修改 / 映射 / 影响 / 风险 / 汇总。
- ``ies.modules.project_understanding``  项目结构理解（AST / 依赖图 / 调用图 / 扫描器 / Mermaid）。
- ``ies.tracing``       行为轨迹重建（replay）。

未迁移：``api``（FastAPI）、``engine``、``experiments``、``adapters``、
``modules.operational_monitoring``、``supervision``、``intervention``、
``storage``、``evidence``、``reporting``（详见《开发文档.md》§L1/L2 复用说明）。
"""

__version__ = "0.1.0"

__all__: list[str] = []
