"""trajectory-reporter L3：信息整合 + 可视化 + 报告展示 + 原始证据查询。

已实现 P0–P6：

- ``reader/``      数据接入（``RunReader`` + ``TraceReader``，只读）；
- ``builders/``    项目结构 / 依赖 / 修改 / 统计 / 风险整理；
- ``pipeline/``    编排 Builder 组装 ``ReviewReport``；
- ``renderer/``    HTML / Markdown / SVG / Mermaid / Trace Explorer；
- ``export.py``    落盘完整报告集（§13.2「报告可导出 HTML 和 JSON」）。
"""
