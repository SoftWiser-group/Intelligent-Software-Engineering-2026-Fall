# trajectory-reporter

**Coding Agent 工程行为理解与项目审查报告生成器** —— 复用 IES 的 L1/L2，在其上构建 L3「理解与审查」层。

## 项目简介

复用 IES（Independent Engineering Supervisor）已实现的 **L1（行为事实采集）** 与
**L2（项目结构理解 + 行为风险映射）**，在其上构建 L3 层：准确读取工程、映射修改、
生成可追溯的审查报告。

## 目录结构

```
run_report.py        启动脚本：从 L2 数据库生成审查报告六件套
pyproject.toml       依赖与打包配置（Python 3.12 + pydantic v2）
src/ies/             从 IES 迁移的 L1/L2 必要子集（只读读取 L2 八表）
src/tr/l3/           本项目新增的 L3 层
  reader/            数据接入（RunReader / TraceReader，只读）
  builders/          项目结构 / 依赖 / 修改 / 统计 / 风险整理
  pipeline/          编排 Builder 组装 ReviewReport
  renderer/          HTML / Markdown / SVG / Mermaid / Trace Explorer
  export.py          落盘完整报告集
```

## 快速开始

环境：Python 3.12 + pydantic v2。

```bash
# 安装依赖（含 pydantic）
pip install -e .

# 从 L2 数据库生成审查报告（纯规则，无需 API Key）
PYTHONPATH=src python run_report.py --db <l2.sqlite 路径>

# 可选：开启 LLM 增强（需设置 TR_LLM_API_KEY，见下方「LLM 配置」）
PYTHONPATH=src python run_report.py --db <l2.sqlite 路径> --llm
```

产物：`report.html` / `report.md` / `report.json` / `trace.html` / `graph.svg` /
`graph.mmd`。输入为 IES 采集的 L2 SQLite 数据库（八张表），实验材料见提交目录
`../artifacts/`。

## LLM 配置

LLM 增强默认关闭（报告与结构图仍照常生成）。配置经 `TR_LLM_*` 环境变量注入：
`TR_LLM_ENABLED`、`TR_LLM_API_KEY`、`TR_LLM_BASE_URL`、`TR_LLM_MODEL` 等，
详见 `src/tr/l3/llm/config.py`。代码与文档中不硬编码任何 API Key、网关地址或模型名。
