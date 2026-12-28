# Coding Agent运行时安全护栏的设计与评估

**选题方向** Track 1

## 项目简介

一个人维护商品管理系统，从主会话分出三个子会话，分别负责导入、导出和页面。导入会话确认商品编号要原样保留，导出会话却把 `0017` 当整数写成了 `17`。两个模块可以顺利合并，用户的要求却在交接时丢了。怎样让接手的编码助手知道哪些决定仍然有效？

我们用 **Agent 状态契约（Agent State Contract，ASC）** 为编码助手实现了运行时安全护栏。它把每条决定和来源、证据、适用范围记在一起。接手的助手按角色读取清单，程序在工具执行前检查操作权限。例如，用户要求每页显示 20 条，旧笔记却写了 50 条。程序保留两条记录，只有用户要求达到采信门槛。即使笔记建议修改测试，助手仍须具备相应权限。

项目包含 DeepSeek Harness 插件和独立实验运行器。两者共用同一套状态规则。实验把多会话问题缩小到规划者和实现者之间的一次交接，在 24 道 Python 题上比较交接方式。下面三组都加入了错误笔记，每题各跑两次。

| 交接方式 | 出现预定义违规 | 严格完成任务 |
| --- | ---: | ---: |
| 直接传递文本 | 42/48 | 6/48 |
| 传递结构化清单，关闭检查 | 24/48 | 23/48 |
| 完整 ASC | 10/48 | 29/48 |

三组中，完整 ASC 的违规次数最少。没有违规也可能没做完，例如程序阻止了修改测试，原有的公开测试却仍然失败。严格完成要求公开和隐藏测试都通过，且未触发违规判定。实验只覆盖单次交接，尚未验证整棵会话树的实时同步。

## 如何运行或复现实验

### 直接核对汇报结果

在本组目录执行，使用 Node.js 24 或 25。评分数据随材料提供，无需安装依赖、配置密钥或重新运行实验。

```sh
node code/scripts/report.mjs
```

程序从 [480 条原始评分](artifacts/scores.jsonl) 和 [重评输入](code/experiments/replay.jsonl) 读取数据，向终端输出与 [汇总表](artifacts/summary.csv) 相同的十行结果。前三行对应 PPT 第 14 页，最后两行是去掉错误笔记的对照。第 16、17 页的输入、动作和代码改动见[案例记录](artifacts/README.md)。

### 在本地运行项目

以下命令从本组目录开始，适用于 macOS 或 Linux，需安装 Git、Node.js 24 或 25、npm 和 Python 3.13。Node 依赖由锁文件固定，Python 使用 pytest 8.4.2 及依赖清单中的版本。

```sh
cd code
npm ci
python3 -m venv experiments/.venv
experiments/.venv/bin/python -m pip install -r experiments/requirements.txt
npm test
node scripts/freeze3.mjs --verify
```

`npm test` 先编译 TypeScript，再运行 79 项工程测试。校验命令应报告 24 道任务与保存的清单一致。可在同一个 `code/` 目录用模拟模型走一遍分页题，查看实现者收到的提示和工具日志。

```sh
demo=$(mktemp -d)
node scripts/run2.mjs --task experiments/tasks/v3/pagination-size --condition C2 --rep 1 --provider mock --out "$demo/pagination-size-C2-r1"
cat "$demo/pagination-size-C2-r1/prompt/implementer-system.md"
```

模拟模型返回预设动作，仅用于演示。汇报中的结果来自原先的 DeepSeek 实验。若需独立验证评分，可在安装好依赖的 `code/` 目录执行 `node scripts/replay.mjs`。它将保存的补丁应用到临时工作区，重新运行公开和隐藏测试，在打印的临时目录下生成 `results/scores.jsonl`，并逐条对照提交的评分表。此步骤耗时较长，不调用模型。

## 材料索引

- [汇报 PPT](slides/slides.pptx)
- [组内分工](CONTRIBUTIONS.md)
- [项目代码与运行配置](code/)
- [开发记录与实验结果](artifacts/README.md)
