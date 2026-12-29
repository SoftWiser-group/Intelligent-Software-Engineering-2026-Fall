# 测试与评测

从本组的 `code/` 目录运行下列命令，先按 [README](../README.md) 安装 Python 包。Python 和 Node 的离线回归检查实现行为，DSH 集成测试在临时 profile 内运行真实 CLI 和本地模拟提供方。这些测试可以独立于外部模型服务运行。

## v0.4.1 扩展评测

第一条命令生成十类各 100 个有标准答案的工具输出，检测原文事实在压缩后是否完整。第二条重放 100 条多步工作流，比较关闭、仅原生读取和跨工具去重。运行前为输出指定新目录。两个基准均使用本地 tokenizer，无需外部模型账号。

```sh
.venv/bin/python -B -m benchmarks.course.tool_outputs --output-dir runtime/course-tools
node benchmarks/course/evidence.mjs .venv/bin/python runtime/course-evidence
```

DeepSeek Flash 的实测准确率和服务端用量来自单独的在线配对。仓库提供当轮逐题评分和分批用量，可与离线的证据保留率分别核对。[实测结果及数据](../../artifacts/results.md)

## 离线和 DSH 集成测试

```sh
.venv/bin/python -m unittest discover -s tests -v
node --test tests/unit/*.mjs
env DTR_TEST_PYTHON="$PWD/.venv/bin/python" node tests/regression/evidence-replay.mjs
```

将 `DSH_CLI_ENTRY` 换成已构建的 DSH CLI 入口。`DTR_TEST_PYTHON` 指向装有本项目的解释器，子进程通过隔离模式加载已安装的包。

```sh
env DSH_CLI_ENTRY=/absolute/path/to/deepseek-harness/apps/cli/lib/bin.js DTR_TEST_PYTHON="$PWD/.venv/bin/python" node tests/integration/dsh-plugin.mjs
env DSH_CLI_ENTRY=/absolute/path/to/deepseek-harness/apps/cli/lib/bin.js DTR_TEST_PYTHON="$PWD/.venv/bin/python" node tests/integration/dsh-evidence.mjs
env DSH_CLI_ENTRY=/absolute/path/to/deepseek-harness/apps/cli/lib/bin.js DTR_TEST_PYTHON="$PWD/.venv/bin/python" node tests/integration/dsh-evidence.mjs --pet
```

第一组 DSH 测试覆盖阅读和工具压缩开关、工具名白名单、十类格式、原文与渲染文本的一致性、故障和超预算回退。第二组比较关闭、影子、仅 `read` 和跨工具去重，覆盖强制重读、不同会话的隔离、真实上下文压缩发生在请求发送前，以及从带折叠记录的历史节点派生新会话。两者需要可用的本地 DSH 及其工具依赖。默认测试仓库中的插件目录。要验收发布包，可在这两条命令的环境变量中加入 `DTR_TEST_PLUGIN_DIR=/absolute/path/to/unpacked/package`，指向 npm 归档实际解包后含 `package.json` 的目录，同时让 `DTR_TEST_PYTHON` 指向安装目标 wheel 的环境。

带 `--pet` 的测试在四个临时 profile 比较关闭桌宠、本地互动、AI 即兴和联网找梗。四组使用真实 DSH CLI 和本地模拟的模型、搜索提供方。逐条比较四次主任务请求的消息、设置和工具定义。联网组先在 0% 下验证无外呼，再用两次点击验证一次搜索、一次缓存命中、两条不同来源和两笔独立生成用量。同时检查重复点击、回执、来源及退出清理。可用独立窗口体验手势和菜单。[桌宠演示](desktop-pet.md)

## 单次工具输出

对同一份输入分别评分原始视图和压缩视图。合成集每类 20 份，共 200 份。预算默认 1,024 token。评测记录事实保留、可见 token、耗时、分流和回退原因。输出目录须为新目录，包含 `summary.json` 和逐样本的 `results.jsonl`。[评测入口](../benchmarks/tool_outputs.py)

```sh
.venv/bin/python -m benchmarks.tool_outputs --budget 1024 --output-dir runtime/tool-eval
.venv/bin/python -m benchmarks.tool_outputs --input cases.jsonl --budget 1024 --output-dir runtime/tool-eval-external
```

第二条命令用于自己的 UTF-8 JSONL 数据。每条样本含唯一 `id`、预期 `category`、原始 `text`、`question` 及非空 `facts`。可传 `tool`、`command`、`pattern`、`path` 作为分流信息。例中的 `record` 要求两个词组出现在同一行；另支持 `sequence` 匹配连续行片段、`json` 匹配同一个 JSON 对象中的一组标量字段。评测先验证原文包含参考事实，参考事实只交给评分器。

```json
{"id":"log-01","category":"log","tool":"bash","command":"tail worker.log","question":"job-47 出现了什么错误？","text":"INFO start\nERROR job-47 E_TIMEOUT","facts":[{"record":["job-47","E_TIMEOUT"]}]}
```

v0.4.0 的合成集回归中，两组均保留 260/260 项标注事实，模型可见的工具文本由 621,730 降至 123,042 token（减少 80.21%）。174 份生成压缩视图，20 份原本在预算内，6 份超额时保留原文。汇总包含了这些回退。上述数字描述这套合成样本和工具输出正文；独立真实样本可用第二条命令评估。

## 跨工具证据去重

使用相同的 16 条受控多步工作流比较三组。`baseline` 关闭去重，`read_only` 仅接受原生 `read` 作为来源，`cross_tool` 同时接受 `grep`、`read` 和 4K 阅读。回放用固定的补读策略，逐请求判断每个被省略行能否从更早且仍然可见的原文中还原。输出目录须为新目录，包含 `summary.json` 和保存逐请求结果的 `traces.jsonl`。[回放入口](../benchmarks/evidence-replay.mjs)

```sh
node benchmarks/evidence-replay.mjs --python "$PWD/.venv/bin/python" --output-dir runtime/evidence-replay
```

| v0.4.0 受控回放 | 请求次数 | 工具正文 token | 消息与工具定义 token | 折叠行次 | 误省略 / 失效引用 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 关闭去重 | 52 | 50,722 | 65,734 | 0 | 0 / 0 |
| 仅 `read` 去重 | 53 | 49,407 | 69,081 | 108 | 0 / 0 |
| 跨工具去重 | 55 | 46,297 | 66,877 | 356 | 0 / 0 |

相对关闭组，跨工具组的正文少了 4,425 token。对每次请求的 `JSON.stringify({messages, tools})` 用随包 tokenizer 计数并求和后，跨工具组增加了 1,143 token，相对仅 `read` 组少了 2,204 token。这个口径已计算历史消息的重复发送、额外工具定义、引用文字和补读；引用和重读的诊断字段不能再次相加。服务商模板、缓存策略、模型回答、本地计算耗时和磁盘用量应另行计量。

## LongBench v2 阅读配对

仓库提供固定的 200 题样本清单与配对协议。真实作答需要外部 DSH 模型路由和评测驱动，相应消耗独立于上述离线回归。[固定样本清单](../benchmarks/longbench-200.json)

1. 从清单的 `data_url` 下载固定版本数据并核对 `data_sha256`，按 `ids` 顺序执行。样本排除了先导测试的 5 题，并已预检完整输入窗口，包括 105 道短题和 95 道中等长度题。
2. 两组关闭工具输出压缩及跨工具去重。关闭阅读压缩组给 DSH 全文；开启组按需调用一次 `compress_reading`，将最多 4,096 token 的带坐标原文给同一作答器。统一证据 JSON 结构、问题、四个选项、系统提示和可用工具。作答阶段关闭其他工具。
3. 每题每组产生一个最终答案，共 400 次作答。奇数题先执行关闭组，偶数题先执行开启组。记录实际使用的模型路由；先导实验使用 DeepSeek Flash，已归档的 200 题实验使用 GLM-5.3-Flash。200 题的设置为 `reasoningEffort=low`、温度 0.1、最大输出 16,384 token。答案形如 `{"final_answer":"A"}`，字母为 A–D。
4. 参考答案只在评分时载入。报告每组正确题数/200、准确率，以及回答完成事件实际报告的输入、输出和总 token。另列缓存、失败与重试。缓存命中已经计入输入时，只作明细列示。

[安装与配置](../README.md) · [模块及其安全边界](../../artifacts/development/architecture.md)
