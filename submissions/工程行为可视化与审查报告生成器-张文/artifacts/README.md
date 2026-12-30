# 实验材料：迷宫寻宝 Dungeon Explorer

本目录是「迷宫寻宝 Dungeon Explorer」课程实验的实验材料，即 L3 审查报告生成器
（trajectory-reporter）的输入与产物。实验流程：由 **DSH**（DeepSeek coding agent）
在空工作区独立开发迷宫游戏，**IES** 全程独立采集行为轨迹，**trajectory-reporter**
据此生成可追溯的审查报告。

> 隐私说明：原始采集数据（`events.jsonl` / `l2.sqlite` / `dsh_output.log` 及据此
> 生成的 `trace.html`）中出现的本机用户名与本地绝对路径已统一脱敏（用户名 →
> `user`，`D:\nodejs`、`D:\projects\...` 等盘符路径 → `~/...`）；本目录不含邮箱、
> API Key、学号或联系方式。

## 目录结构

| 路径 | 说明 |
| --- | --- |
| `prompts/` | 四轮任务输入（prompt），即每轮交给 DSH 的开发任务描述 |
| `dungeon-explorer/round1~4/` | 四轮成功实验的 IES 独立采集原始产物 |
| `dungeon-explorer/round4-failed-*` | 两轮失败尝试的采集产物（DSH 未能启动，见下文） |
| `dungeon-explorer/workspace/` | DSH 最终产出的游戏源码（已剔除 `.git`） |
| `reports/round1~4/` | trajectory-reporter 生成的 L3 审查报告（六件套） |

## 每轮采集产物说明

`dungeon-explorer/roundN/` 下各文件：

| 文件 | 说明 |
| --- | --- |
| `l2.sqlite` | L2 八表索引（项目 / Run / 快照 / 事件 / 修改 / 映射 / 风险），报告生成器的输入 |
| `events.jsonl` | IES 三个独立采集器（Filesystem / Git / Process）采集的全部原始事件 |
| `trajectory.txt` | 按时间排序的行为时间线 |
| `dsh_output.log` | DSH 自身 stdout/stderr（宿主自述，仅作旁证，不进入行为事实） |
| `summary.json` | 采集统计摘要（run_id、事件 / 修改 / 风险计数等） |
| `summary-report.md/.json` | IES L2 层的 Run Summary（结构差分） |

## L3 审查报告

`reports/roundN/` 下为 trajectory-reporter 用启动脚本 `code/run_report.py` 生成的
审查报告六件套：`report.html` / `report.md` / `report.json` / `trace.html` /
`graph.svg` / `graph.mmd`。复现命令（在 `code/` 目录执行）：

```bash
PYTHONPATH=src python run_report.py --db ../artifacts/dungeon-explorer/roundN/l2.sqlite
```

## 实验轮次概况

| 轮次 | 新增文件 | 修改文件 | 删除文件 | 行为事件 | 风险 | 检测发现 |
| --- | --- | --- | --- | --- | --- | --- |
| round1 | 15 | 0 | 0 | 884 | 0 | 1 |
| round2 | 4 | 8 | 0 | 147 | 0 | 1 |
| round3 | 6 | 11 | 0 | 270 | 0 | 2 |
| round4 | 4 | 14 | 0 | 396 | 2 | 7 |

## 失败尝试（round4-failed-*）

除四轮成功实验外，还保留了 `round4-failed-launch-20261214` 与
`round4-failed-enoent-20261214` 两次**失败尝试**的采集产物，用于展示 pipeline 在
DSH 未能正常启动时的表现：

| 目录 | 失败原因（`dsh_output.log`） | 事件 / 修改 / 风险 |
| --- | --- | --- |
| `round4-failed-launch-20261214` | npm `ETARGET`：`@deepseek-ai/dsh@*` 找不到匹配版本 | 4 / 0 / 0 |
| `round4-failed-enoent-20261214` | npm `ENOENT`：node 缓存中的 `package.json` 缺失 | 4 / 0 / 0 |

两次失败中 DSH 均未真正启动（无任何代码修改），`summary.json` 记为 `FAILED`，
故未生成 L3 审查报告。
