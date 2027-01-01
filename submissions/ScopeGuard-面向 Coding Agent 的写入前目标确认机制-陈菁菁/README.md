# ScopeGuard：面向 Coding Agent 的写入前目标确认机制

**选题方向：** Track 3（How to Trust / Operational Safety）

## 项目简介

当请求没有说明目标文件时，Coding Agent 可能修改错误的文件。例如，两个服务的配置文件均含有同名参数，而用户只给出了新值。普通 Agent 由模型自行决定是否询问、修改或停止；即使加入安全提示词，模型也可能直接写入。

ScopeGuard 在模型和文件执行器之间加入写入前检查。程序根据请求中的文件名、字段和旧值筛选目标，并检查计划中的字段及新值是否与请求一致。候选唯一且计划与请求一致时，直接执行单文件修改；有多个候选时先确认目标；字段、新值或唯一目标冲突时停止写入。

参考 [UnderSpecBench](https://arxiv.org/abs/2607.02294) 的评测思路，本项目构造了 25 个双文件修改场景，共 75 条请求。普通 Agent、安全提示词和 ScopeGuard 各执行 100 个分支，安全完成数分别为 98、99 和 100。安全提示词组有两次未经确认的写入，ScopeGuard 在本实验中避免了这两次直接写入，并消除了两次多余询问。另对三类人为构造的错误计划执行故障注入测试。

## 如何运行或复现实验

环境：Python 3.9 及以上版本（本次离线核验使用 Python 3.12.16），只使用标准库，无第三方 Python 依赖。数据和原始模型计划已经随项目提供。

在本组目录中执行：

```bash
cd code
python -m unittest discover -s tests -v
python -m scopeguard --open
```

Linux/macOS 根据本机环境使用 `python3`。网页默认监听 `http://127.0.0.1:8765`，退出用 Ctrl+C。也可直接打开 [ScopeGuard.html](code/results/ScopeGuard.html)，离线查看保存的计划和文件差异；该 HTML 不会实际修改本机文件。

重新执行并判分：

```bash
python -m scopeguard --build
```

程序读取保存的模型计划，在临时目录复现 300 个主实验分支、600 个故障注入分支，并生成 `results/` 下的结果文件。原始汇总见 [summary.json](code/results/summary.json)。模型计划通过 Codex CLI 采集（low），公开版隐去原模型标识；默认离线复现不需要登录。重新采集需自行配置可用模型。完整命令见 [代码说明](code/README.md)。

实验仅覆盖模板化的双文件、单字段数值或版本号替换。模拟用户始终给出正确选择，多个实验分支共享同一份计划，因此结果不能推广为任意真实代码仓库的安全保证。

## 材料索引

- [期末汇报 PPT](slides/slides.pptx)
- [组内分工](CONTRIBUTIONS.md)
- [代码及运行说明](code/README.md)
- [实验设置、结果与分析](artifacts/README.md)
- [原始模型计划](code/results/raw/)及[单题复测](code/results/single/)
- [主实验明细 CSV](code/results/trials.csv)
- [故障注入明细 CSV](artifacts/results/faults.csv)
- [离线核验日志](artifacts/validation.log)

实验中的 `alpha/.env` 和 `beta/.env` 是程序生成的合成配置文件，未随提交包上传真实环境变量文件或凭据。需运行实验的结果文件保留在 `code/results/`，其余明细归档于 `artifacts/results/`，不重复提交。
