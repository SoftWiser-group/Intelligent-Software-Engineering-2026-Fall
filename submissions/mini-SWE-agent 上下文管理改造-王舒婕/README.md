# mini-SWE-agent 上下文管理改造

**选题方向** Track 2

## 项目简介

Coding Agent 在调试时会反复尝试已经失败的路径，也会把早期失败证据埋进不断变长的对话里。本组在 mini-SWE-agent 上增加两个查询前组件：

1. **经验组件**：只在当前实例内维护错题本，记录报错签名、已尝试命令和结案状态，并把提示插回下一轮查询。
2. **上下文淘汰组件**：超过估计长度阈值后，把可淘汰的已结案失败或过期环境探测换成短摘要，必要时截断更早的工具输出；原始轨迹仍完整保存。

在 SWE-bench Lite 同一批 300 题、同一模型与限额下，原版基线官方解决 188 题（62.67%），联合组件解决 210 题（70.00%）；累计提示 token 下降 21.1%，估算费用从 37.27 美元降到 29.95 美元。两组各跑一次，尚无消融实验，组件的独立贡献还不能从这次对照里拆开。

## 如何运行或复现实验

代码目录只包含本组组件、测试和评测配置，**不包含** mini-SWE-agent 上游源码、Docker 镜像和 300 题完整轨迹。完整复现需要：

- Python 3.12.x、Git、Docker（Linux 容器）
- 官方 [SWE-agent/mini-swe-agent](https://github.com/SWE-agent/mini-swe-agent)，评测固定为 [2.4.6 / `04d809ceab9df28f9adaed044884180159172930`](https://github.com/SWE-agent/mini-swe-agent/tree/04d809ceab9df28f9adaed044884180159172930)
- 依赖见 `code/requirements.txt`：`mini-swe-agent==2.4.6`、`litellm==1.108.1`、`mcp==2.3.0`、`swebench==5.0.2`
- DeepSeek API（模型名 `openai/deepseek-v4-flash`），密钥放在环境变量 `DEEPSEEK_API_KEY` 或 `OPENAI_API_KEY`，不要写入仓库
- SWE-bench Lite test 数据（官方评测器可从 Hugging Face 拉取，或使用本地冻结 JSON/JSONL）

### 1. 组件单测（不调用模型、不拉镜像）

从官方仓库检出评测所用提交后，以 editable 方式安装，再运行组件测试：

```bash
git clone https://github.com/SWE-agent/mini-swe-agent.git
cd mini-swe-agent
git checkout 04d809ceab9df28f9adaed044884180159172930
pip install -e .
# 将本组 code/ 放到 scripts/ 旁，或加入 PYTHONPATH 后执行：
cd <本组 code 目录>
pytest tests
```

淘汰组件的离线回放（不调用模型）。参数 `baseline_run` 须指向含 `<instance_id>/<instance_id>.traj.json` 的目录，例如网盘 `baseline/trajectories/`：

```bash
python Replay-ContextEviction.py path/to/baseline/trajectories --output replay-12000 --token-budget 12000
```

默认读取同目录的 `context_replay_cases.json`。本组已跑结果在 `artifacts/context-eviction-replay/`。

### 2. 联合组件 300 题评测（需要 Docker 与 API）

单题步数上限 100、费用上限 0.50 美元，配置覆盖见 `code/config/deepseek.yaml`。生成入口为 `Component-Agent.py`，评测仍用官方 SWE-bench 评测器，不要改评分逻辑。本组汇报使用的官方判定表是：

- 基线：`artifacts/grades-baseline.json`（188/300）
- 联合版：`artifacts/grades-ours.json`（210/300）

对照说明见 `artifacts/实验评估.md`。300 题完整轨迹不放入本仓库，下载：[https://box.nju.edu.cn/d/660950c878b741299e96/](https://box.nju.edu.cn/d/660950c878b741299e96/)（`baseline/` 为基线，`output/` 为联合版 ours）。PPT 样例也在 `artifacts/trajectory-samples/`：

- 基线：`trajectory-samples/baseline/astropy__astropy-14182.traj.json`
- 联合版：`trajectory-samples/ours/sympy__sympy-24066.traj.json`（第 24 次查询估计 token 23092 → 18643）

### 3. 如何核对汇报结论

| PPT 结论 | 核对材料 |
| --- | --- |
| 官方解决 188 → 210 | `artifacts/grades-baseline.json`、`artifacts/grades-ours.json` 中 `resolved` 字段计数 |
| 提示 token −21.1%、费用 −19.6% | 两份 `grades.json` 的 `prompt_tokens`、`estimated_cost_usd` 求和 |
| 触顶 26 → 6 | `exit_status == LimitsExceeded` |
| 配对 169 / 41 / 19 / 71 | 同一 `instance_id` 两边 `resolved` 交叉表 |
| 淘汰组件默认预算回放降幅 6.34% | `artifacts/context-eviction-replay/budget-12000/metrics.json` |

## 材料索引

- [汇报 PPT](slides/slides.pptx)
- [组内分工](CONTRIBUTIONS.md)
- [项目代码与运行配置](code/)
- [开发记录与实验结果](artifacts/)
- [300 题完整轨迹（baseline / output）](https://box.nju.edu.cn/d/660950c878b741299e96/)
- [mini-SWE-agent 评测所用提交](https://github.com/SWE-agent/mini-swe-agent/tree/04d809ceab9df28f9adaed044884180159172930)
