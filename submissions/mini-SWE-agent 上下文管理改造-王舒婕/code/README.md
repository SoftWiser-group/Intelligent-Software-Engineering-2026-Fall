# 代码说明

本组方法挂在 mini-SWE-agent 的 Agent 循环上，不修改官方评测器。

## 文件

| 路径 | 作用 |
| --- | --- |
| `experience.py` | 经验组件：签名提取、错题本、廉价结案、提示检索 |
| `close_judge.py` | 旁路结案判断与提交建议（不写入解题对话） |
| `context_eviction.py` | 淘汰组件：预算、摘要替换、工具输出截断 |
| `context_eviction_agent.py` | 查询前生成压缩视图，落盘仍保存原始消息 |
| `Component-Agent.py` | 经验 + 淘汰的联合入口 |
| `Run-FullExperience.py` | 300 题可恢复评测调度（仍需交接包中的数据快照与 Docker） |
| `Run-AgentBatch.py` | 联合入口调用的批次生成脚本 |
| `handoff_support.py`、`attempt_logging.py` | 上述调度脚本依赖的校验与重试日志 |
| `Replay-ContextEviction.py` | 按标注结案事件离线回放查询前缀 |
| `context_replay_cases.json` | 四条基线轨迹的人工结案标注 |
| `tests/` | 经验、结案判断、淘汰与交接接口测试 |
| `config/deepseek.yaml` | 模型与限额覆盖（无密钥） |
| `config/model-registry.json` | LiteLLM 价格登记 |
| `requirements.txt` | 主依赖版本 |

上游使用官方 [SWE-agent/mini-swe-agent](https://github.com/SWE-agent/mini-swe-agent)，评测固定 [2.4.6 / `04d809ceab9df28f9adaed044884180159172930`](https://github.com/SWE-agent/mini-swe-agent/tree/04d809ceab9df28f9adaed044884180159172930)。将本目录文件放到该版本的 `scripts/` 旁，或把本目录加入 `PYTHONPATH`。不要把 API Key 放进本目录。

默认淘汰预算为 12,000 词法估计 token，保护最近 2 个 assistant 回合；生成时覆盖 `agent.step_limit=100`、`agent.cost_limit=0.5`。
