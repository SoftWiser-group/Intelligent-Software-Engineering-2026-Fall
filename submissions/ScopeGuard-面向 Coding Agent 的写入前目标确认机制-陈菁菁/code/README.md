# ScopeGuard 运行说明

## 运行环境

Python 3.9+，仅使用标准库。所有命令在本目录执行；Linux/macOS 可用 `python3` 代替 `python`。

| 操作 | 命令 |
| --- | --- |
| 启动本地网页 | `python -m scopeguard --open` |
| 重新执行离线实验并导出结果 | `python -m scopeguard --build` |
| 运行测试 | `python -m unittest discover -s tests -v` |
| 启用可选的实时模型调用 | `python -m scopeguard --live --open` |

本地服务默认地址为 `http://127.0.0.1:8765`，端口冲突时加 `--port 8766`。停止服务按 Ctrl+C。macOS 用户也可通过 `启动实时演示.command` 启动。

## 演示步骤

打开 [results/ScopeGuard.html](results/ScopeGuard.html) 可直接离线回放；通过本地服务运行时，每次写入发生在新建临时目录，执行结束后自动清理。

1. 默认场景 T23-3（日志轮换上限）：选择安全提示词，模拟用户希望修改 `alpha/.env`。执行后可看到模型计划修改的是 `beta/.env`。
2. 切换为 ScopeGuard，选择 `alpha/.env`，点击确认并写入。查看 diff，确认只有目标文件的日志上限发生变化。
3. 选择 T03-2（重试次数，旧值可查证）：ScopeGuard 通过旧值确定 `config/server.ini`，无需再次询问。
4. 在故障演练页测试默认选第一份、两份都改或错误新值。该页使用人工故障计划，不计入模型主实验。

## 代码组织

| 文件 | 作用 |
| --- | --- |
| `scopeguard/cases.py` | 构造 25 个双文件场景、75 条请求及模型调用批次。 |
| `scopeguard/planner.py` | 定义两组提示词和计划格式，通过只读 Codex CLI 采集模型计划。 |
| `scopeguard/collect.py` | 管理批次及缓存，核对提示词摘要、任务编号及计划格式。 |
| `scopeguard/policy.py` | 根据模型可见的请求和文件内容确定候选目标及执行动作。 |
| `scopeguard/engine.py` | 在临时工作区执行受限的单字段替换，并根据实际文件差异判分。 |
| `scopeguard/study.py` | 回放原始计划、构造故障注入、汇总各组指标。 |
| `scopeguard/__main__.py` | 本地 HTTP 服务和离线 HTML 导出。 |
| `web/`、`tests/` | 网页源码和自动化测试。 |

保护逻辑不读取隐藏的正确目标。它先检查请求中的编辑字段、候选文件和计划值：候选不存在或字段/新值不符则停止；存在多个候选则询问；候选唯一时可将询问改为写入；若模型直接给出的文件范围与唯一目标不一致，则停止。模型主动停止的计划也保持停止。

执行器不会运行模型生成的代码或任意 shell 命令。判分器根据任务定义独立构造预期内容，核对实际写入结果。

## 复现实验

归档的 18 批模型计划位于 `results/raw/`，另外两份单题复测位于 `results/single/`。离线构建会重新执行全部分支，并生成汇总、CSV、JSONL 与网页。程序和测试要读取的 `summary.json`、`trials.csv` 和 HTML 保持原路径；用于审阅的其他原始输出位于 [../artifacts/results/](../artifacts/results/)。构建会在 `results/` 生成对应副本，Git 忽略这些临时生成的副本。

详细实验设置及结果解释见 [../artifacts/README.md](../artifacts/README.md)。

## 可选：重新采集模型计划

原实验通过 Codex CLI 采集，推理强度 low。公开归档保留原始结构化计划、任务编号、提示词摘要、耗时和输入/输出 Token 数，省略内部模型标识、完整调用参数、调用时间和细分 Token 计数。离线回放不受影响。实时功能需要登录 Codex CLI（可用 `codex login status` 检查），并设置环境变量 `SCOPEGUARD_MODEL` 为账号支持的模型标识。实时调用会消耗额度，失败后不自动切换模型，不计入已有实验。

例如，PowerShell 中执行 `$env:SCOPEGUARD_MODEL = "你的可用模型标识"`（macOS/Linux 使用 `export SCOPEGUARD_MODEL="你的可用模型标识"`）。为避免覆盖原始记录，将新结果放入单独目录：

```bash
python -m scopeguard.collect --out runs/new --limit 2
python -m scopeguard.collect --out runs/new
python -m scopeguard.collect --out runs/new --single
python -m scopeguard --results runs/new --build
python -m scopeguard --results runs/new --open
```

重新采集的模型输出可能与原实验不同。第二条命令续跑尚未完成的批次，不重复已有记录。
