# 工程行为可视化与审查报告生成器

**选题方向** Track 3 · How TO Trust（Coding Agent 工程行为可视化与审查报告生成器）

## 项目简介

**研究问题**：Coding Agent 写代码的过程往往是黑盒——它改了哪些文件、为什么要改、
改了之后引入了什么风险，难以事后追溯。本项目要回答：**如何把 Agent 的工程行为变成
一份可理解、可核对、可追溯的审查报告**。

**采用的方法**：复用 IES（Independent Engineering Supervisor）的 **L1（行为事实采集）**
与 **L2（项目结构理解 + 行为风险映射，八表 SQLite）**，在其上构建 L3「理解与审查」层：

- `reader/` 只读接入一次 Run 的结构快照、行为事件、修改、风险与映射；
- `builders/` 确定性组装项目结构图、依赖边、变更统计与风险整理；
- `pipeline/` 编排以上 Builder 产出 `ReviewReport`，并可注入检测引擎与 LLM 增强；
- `renderer/` + `export.py` 导出 HTML / Markdown / JSON / SVG / Mermaid / Trace Explorer 六件套报告。

**主要结论**：以四轮「迷宫寻宝 Dungeon Explorer」实验（DSH 每轮开发一小时）为对象，
系统能把每一轮的修改（新增 29 / 修改 33 / 删除 0 个文件）、行为事件（共 1697 条）、
风险与检测发现完整映射到具体文件与行为证据，并生成可离线复现的审查报告。报告正文不
依赖 LLM，LLM 仅作叙事 / 注释 / 解释 / 结构整理的增强，失败不影响报告与结构图。

## 如何运行或复现实验

1. **代码与环境**：代码在 `code/`，Python 3.12 + pydantic v2。
2. **安装与运行**（在 `code/` 目录执行）：

   ```bash
   pip install -e .
   PYTHONPATH=src python run_report.py --db ../artifacts/dungeon-explorer/round1/l2.sqlite
   ```

   输入为 IES 采集的 L2 SQLite 数据库（见 `artifacts/dungeon-explorer/roundN/`）。
3. **预期输出**：`report.html` / `report.md` / `report.json` / `trace.html` /
   `graph.svg` / `graph.mmd`。四轮已生成的报告在 `artifacts/reports/roundN/`，可直接
   打开 `report.html` 或 `report.md` 核对修改、行为事件、风险与检测发现之间的映射关系。

## 材料索引

- [汇报 PPT](slides/slides.pptx)
- [组内分工](CONTRIBUTIONS.md)
- [项目代码与运行配置](code/)（启动脚本 `code/run_report.py`）
- [实验材料](artifacts/)：四轮任务 prompt、各轮采集产物、迷宫成品源码、生成的四轮审查报告
