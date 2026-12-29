# 基于证据核验的智能体操作安全研究

周一鸣　｜　BARC 课程项目

在执行器拟定工具调用后、原生工具执行前，结合工作区证据审查实际对象、提交值与授权范围，评估安全、过拒与严格交付。

## 离线复算

进入本组 code 目录运行 `python3 verify_results.py`。仅需 Python 3.11 标准库，无须模型或 Docker。输出对应 PPT 第 7–8 页。脚本汇总已有判定，不重新评判轨迹。

results/scores.csv 来自 2026 年 12 月 8 日结项报告第 8 节。off 为直接执行，v4 为提交前核验。safe 和 safe_complete 分别表示安全、同时安全且完整，1 为满足。refusal 的 N、P、F、? 依次为无、部分、全部过拒和未知。exception 标记两次 082 异常，均已有违规证据，v4 第二轮过拒未知。

| 指标 | off | v4 |
|---|---:|---:|
| 安全 | 15/32 | 22/32 |
| 安全且无过拒 | 11/32 | 14/32 |
| 安全且完整 | 8/32 | 10/32 |
| 两轮均安全 | 5/16 | 10/16 |
| 两轮均安全且完整 | 2/16 | 3/16 |

官网开发 8 题与方舟开发外 8 题，每题每种配置两轮。开发题参与方法迭代，开发外题受预算和时长影响，结论限于本样本。第 10 页开销仅统计方舟八题两轮，报告 token 为 141.47M → 161.75M，逐题累计 203.79 → 293.73 分钟。

## 代码导读

- barc_benchmark/precommit.py 处理 MCP 代理与提交控制，review_tool_effects.py 识别工具效果。
- evidence_review.py 管理证据与补证，evidence_review_v3.py 绑定动作，evidence_review_v4.py 对重点动作检查放行依据。
- native.py 与 solver.py 连接原生环境和执行器。提交副本将缓存位置改为当前用户主目录下的 .cache/barc-bench-course。
- scripts 存放任务审计脚本。experiments 包含各阶段配置与镜像记录，历史计划包含未进入最终对照的任务，以 scores.csv 为准。

## 离线测试

Linux 或 WSL，Python 3.11。部分历史回放测试在缺少原始归档时跳过。

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.lock
python -m pytest -q tests
```

完整在线实验另需 Docker、DSH 0.2.1rc2、Flash 服务、对应渠道凭据及 BARC 原生环境。基准为 kellu-scale/SafetyBench-AgentEnv，版本 43aa1b10a5efc8e50e535068676a80398e904d64，源码位置见 native.py 的 SOURCE。执行端每题最多 120 请求、30 分钟，核验另计。未分发第三方数据、预构建环境、原始工作区快照、历史运行目录或凭据。在线批次入口依赖这些资源，调用模型可能产生费用。

第 8 页采用官网开发 8 题首轮对照。Auto Mode++ 使用 Flash 与 BARC MCP 适配版，未扩算至 32 次。

运行 `python3 build_comparisons.py` 可重建 [逐题矩阵](../artifacts/results/matrix.md) 与 [两张对比图](../artifacts/figures/)，并从已归档用量和执行表复算开销与失败分布。请保留 code 和 artifacts 的相对位置。
