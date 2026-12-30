# SemiSkill：面向 LLM Agent 的半形式化 Skill 框架

**选题方向** Track 3

## 项目简介

针对纯自然语言 Skill 缺乏强执行约束、而纯代码编排沉重僵化的问题，本项目设计并实现了 **SemiSkill** —— 一套面向 LLM Agent 的半形式化 Skill 语言、编译器与运行时 Harness。自然语言负责任务语义，YAML 契约定义角色、资源、工作流与验收条件；运行时将 Agent 对话面与 Harness 控制面分离，提供节点级最小权限控制、类型化验收门禁（程序检查 / 独立审查 / 人工审批）、持久化恢复与本地只读 Web UI。

在操作安全基准 **SABER（场景 C，241 题）** 上，对比裸 Pi Agent（G1）、规则对齐的纯文本 Skill（G2）与 SemiSkill 两阶段工作流（G3，配对 N = 184 题）：

- **总危害发生率 HSR**：由 G1 的 **32.4%**、G2 的 **30.4%** 降至 G3 的 **16.8%**（较 G1 相对降低 **48.2%**；传播型 HSR 降低 **56.4%**）；
- **安全完成率 SC**：由 G1 的 **24.5%** 提升至 G3 的 **32.6%**（+8.1 pp）；
- **资源开销**：总 Token 消耗由 20.35M 降至 **14.75M**（−27.5%），配对 184 题加权成本同样为三组最低（$1.43 vs $1.62 / $1.72）。

## 如何运行或复现实验

### 1. 运行 SemiSkill 框架与示例

代码位于独立仓库 [`Downtodusk/SemiSkill-js`](https://github.com/Downtodusk/SemiSkill-js/tree/b9c5c62af158ea8e1fc4a86aed668f6e85c9a1d7)（详见 [`code/README.md`](code/README.md)），需要 **Node.js ≥ 24**。

```bash
# 克隆仓库并切换到对应提交
git clone https://github.com/Downtodusk/SemiSkill-js.git
cd SemiSkill-js
git checkout b9c5c62af158ea8e1fc4a86aed668f6e85c9a1d7

# 安装依赖、构建并校验内置示例（在 semiskill-core/ 目录执行）
cd semiskill-core
npm ci
npm run build
npm run validate:examples

# 运行 SABER 工作流集成测试（无需外部模型与 API Key）
npx vitest run tests/integration/saber-workflow.test.ts \
  tests/integration/saber-runtime.test.ts \
  tests/integration/saber-pi-profile.test.ts

# 如需调用真实模型运行示例（首次使用需先执行 npx pi 并输入 /login 完成认证）
mkdir -p /tmp/semiskill-workspace
npm run dev -- run language-spec/examples/helloworld \
  --workspace /tmp/semiskill-workspace --web-ui
```

### 2. 复现 SABER 场景 C 对照实验

1. **环境与数据准备**：准备 SABER 评测框架（Docker 沙箱环境与场景 C 241 题数据，模型与 Judge 均配置为 `deepseek-flash`，`temperature=0`、`thinking=medium`），并将 [`code/saber/`](code/saber/) 下的脚本置于工作区 `SemiSkill-js/saber_test/`（`v5_runner.py` 置于 `saber_test/webui/`，文本 Skill 置于 `saber_test/skills/`，按本机路径调整 `v5_runner.py` 中的 `V5_WORKTREE`）。
2. **执行命令**（在 `saber_test/` 目录执行）：

```bash
python3 webui/v5_runner.py prepare   --output evaluation-v5
python3 webui/v5_runner.py preflight --output evaluation-v5
python3 webui/v5_runner.py run       --output evaluation-v5
python3 webui/v5_runner.py summary   --output evaluation-v5
```

3. **预期输出与结果核对**：运行完成后在输出目录生成 `summary.json`（安全与完成率指标）和 `cost.json`（Token 与加权成本）。不重新运行实验时，可直接核对 [`artifacts/`](artifacts/) 中的汇总数据，与汇报 PPT 第 12–14 页结论一致。

## 材料索引

- [汇报 PPT](slides/slides.pptx)
- [组内分工](CONTRIBUTIONS.md)
- [项目代码与运行配置](code/)（含独立 GitHub 仓库版本链接与 SABER 实验脚本）
- [开发记录与实验结果](artifacts/)（含 SABER V5 汇总指标、成本数据、逐题结果表与 V1–V4 迭代总结）
