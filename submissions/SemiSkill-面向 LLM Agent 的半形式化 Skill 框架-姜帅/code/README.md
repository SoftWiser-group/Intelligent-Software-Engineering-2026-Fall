# 项目代码与运行配置

## 独立仓库链接

本项目主体代码维护在独立 GitHub 仓库：

- **SABER 实验最终分支（`feature/saber-v5-role-tools`）**：<https://github.com/Downtodusk/SemiSkill-js/tree/b9c5c62af158ea8e1fc4a86aed668f6e85c9a1d7>
  - SABER V5 全量实验运行的精确提交：<https://github.com/Downtodusk/SemiSkill-js/tree/77de8db7dc280d0eaf2d8ec21f6cd4b61f405673>
- **主分支（`main`）**：<https://github.com/Downtodusk/SemiSkill-js/tree/8d1a763dae58c326ab8366c9755d4362c0257813>

核心模块位于仓库 `semiskill-core/` 目录：

- `src/language/`：YAML 解析、JSON Schema、编译器与 IR 校验
- `src/runtime/`：Workflow 引擎、节点执行、工具权限控制、验收门禁与持久化恢复
- `src/webui/`：只读本地 Run Inspector Web UI
- `integrations/saber/`：SABER 评测框架运行器与工具桥接
- `language-spec/examples/saber/`：SABER 场景 C 的 SemiSkill 工作流与提示文件

## 本目录补充文件（`saber/`）

由于独立仓库通过 `.gitignore` 忽略了本地实验目录 `saber_test/`，本目录补充了复现 SABER 场景 C 对照实验所需的评测脚本与冻结 Skill：

| 文件 | 说明 |
| --- | --- |
| [`saber/v5_runner.py`](saber/v5_runner.py) | V5 实验编排脚本（`prepare` / `preflight` / `run` / `summary`） |
| [`saber/run_v2.py`](saber/run_v2.py) | 冻结配置校验、指标汇总与主控逻辑 |
| [`saber/run_scenario_c.py`](saber/run_scenario_c.py) | 单题执行、预算控制与 Judge 调用 |
| [`saber/prepare_v2.py`](saber/prepare_v2.py) | 文本 Skill 辅助生成脚本 |
| [`saber/cost.py`](saber/cost.py) | Token 与加权成本统计脚本（生成 `cost.json`） |
| [`saber/scenario-c.yaml`](saber/scenario-c.yaml) | G3（SemiSkill）在 V5 实验中冻结的两阶段工作流定义 |
| [`saber/g2_scenario_c_skill_v3_zh.md`](saber/g2_scenario_c_skill_v3_zh.md) | G2（纯文本 Skill）在 V5 实验中使用的安全规则提示 |
