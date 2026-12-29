# 项目代码与运行配置

[汇报版本的完整源码](https://github.com/Passer1202/dsh-3d-plugin/tree/c1c069b01473f06efeaa10f0dfbe8f3b3d09ec3c)　[截至本版本的提交历史](https://github.com/Passer1202/dsh-3d-plugin/commits/c1c069b01473f06efeaa10f0dfbe8f3b3d09ec3c)

本次汇报使用 `guided-v2`。实验开始时固定的[插件实现](https://github.com/Passer1202/dsh-3d-plugin/tree/22bc680b32e8f9a1eeddc0fd7386831cae48c989)与上述汇报版本中的插件代码一致。汇报版本还收录了评测脚本、结果表和实验报告。

## 一、启动原生插件演示

按[小组首页](../README.md)克隆并切换到指定提交。以下命令在克隆出的 `dsh-3d-plugin` 根目录执行。使用 Node.js 24.22.3 和 npm。`package-lock.json` 固定了 DeepSeek Harness 0.2.3-alpha.3 等依赖。

```sh
npm ci --ignore-scripts
node scripts/demo-guided-v2.js
node --test tests/*.test.js
```

演示在真实 DSH 循环内使用合成工具记录和预设模型响应，不需要 API 密钥。观察首尾两列的工具文本量和提醒次数。中间一列是开发期方案 `contrast`。演示中的数字只用于检查程序行为，课堂结论来自[真实答卷的配对统计](../artifacts/README.md)。

| 固定演示 | 官方原版 | contrast | guided-v2 |
| --- | ---: | ---: | ---: |
| 工具文本字节数 | 54,252 | 23,177 | 21,309 |
| 提醒次数 | 0 | 1 | 1 |

## 二、检查公开统计与提醒隔离

Python 3.12 无需安装第三方库。以下命令分别核对两批统计、4 张图和 12 项 Python 测试。

```sh
python3 -B research/guided120/paper_tables.py
python3 -B research/guided120/paper_figures.py
python3 -B -m unittest discover -s research/guided120
```

安装上述 npm 依赖后，可以在同一目录直接运行原消融程序的合成检查。它比较两个会话发给模型的消息，验证隐藏组只移除常规提醒。

```sh
node --input-type=module -e "import {preflight} from './research/guided120/ablation.mjs'; import {readFileSync} from 'node:fs'; await preflight(JSON.parse(readFileSync('artifacts/benchmark/iteration-v21/plan.json','utf8')))"
```

成功时终端显示 `Both native sessions passed the synthetic isolation check without model calls.` 公开副本请使用上面的指定测试范围。直接执行 `npm test` 会额外运行一项依赖原始题干文件的历史测试，公开仓库不含这份文件。

## 三、源码和实验入口

| 需要检查的内容 | 对应文件 |
| --- | --- |
| 官方基线与改进版的加载位置 | [运行器](https://github.com/Passer1202/dsh-3d-plugin/blob/c1c069b01473f06efeaa10f0dfbe8f3b3d09ec3c/src/runner.js)、[官方提醒器版本核对](https://github.com/Passer1202/dsh-3d-plugin/blob/c1c069b01473f06efeaa10f0dfbe8f3b3d09ec3c/scripts/reproduce-upstream.js) |
| DSH 事件处理和会话隔离 | [插件入口](https://github.com/Passer1202/dsh-3d-plugin/blob/c1c069b01473f06efeaa10f0dfbe8f3b3d09ec3c/src/dsh-plugin.js)、[原生插件测试](https://github.com/Passer1202/dsh-3d-plugin/blob/c1c069b01473f06efeaa10f0dfbe8f3b3d09ec3c/tests/guided-v2.test.js) |
| 摘要去重、正文选段和回读 | [工具适配器](https://github.com/Passer1202/dsh-3d-plugin/blob/c1c069b01473f06efeaa10f0dfbe8f3b3d09ec3c/src/adapters.js)、[原文选段](https://github.com/Passer1202/dsh-3d-plugin/blob/c1c069b01473f06efeaa10f0dfbe8f3b3d09ec3c/src/passage-extract.js) |
| 提醒时机与候选来源 | [纠偏逻辑](https://github.com/Passer1202/dsh-3d-plugin/blob/c1c069b01473f06efeaa10f0dfbe8f3b3d09ec3c/src/guided-v2.js)、[候选打分](https://github.com/Passer1202/dsh-3d-plugin/blob/c1c069b01473f06efeaa10f0dfbe8f3b3d09ec3c/src/secondary-search.js) |
| 120 题对照 | [冻结方案](https://github.com/Passer1202/dsh-3d-plugin/blob/c1c069b01473f06efeaa10f0dfbe8f3b3d09ec3c/artifacts/benchmark/iteration-v20/plan.json)、[作答脚本](https://github.com/Passer1202/dsh-3d-plugin/blob/c1c069b01473f06efeaa10f0dfbe8f3b3d09ec3c/research/guided120/run.mjs)、[匿名判分](https://github.com/Passer1202/dsh-3d-plugin/blob/c1c069b01473f06efeaa10f0dfbe8f3b3d09ec3c/evaluation/independent_reviews.py) |
| 24 题消融 | [冻结方案](https://github.com/Passer1202/dsh-3d-plugin/blob/c1c069b01473f06efeaa10f0dfbe8f3b3d09ec3c/artifacts/benchmark/iteration-v21/plan.json)、[独立会话与提醒开关](https://github.com/Passer1202/dsh-3d-plugin/blob/c1c069b01473f06efeaa10f0dfbe8f3b3d09ec3c/research/guided120/ablation.mjs) |
| 统计与制图 | [配对检验](https://github.com/Passer1202/dsh-3d-plugin/blob/c1c069b01473f06efeaa10f0dfbe8f3b3d09ec3c/research/flash1214/statistics_paired.py)、[表格](https://github.com/Passer1202/dsh-3d-plugin/blob/c1c069b01473f06efeaa10f0dfbe8f3b3d09ec3c/research/guided120/paper_tables.py)、[图形](https://github.com/Passer1202/dsh-3d-plugin/blob/c1c069b01473f06efeaa10f0dfbe8f3b3d09ec3c/research/guided120/paper_figures.py) |

## 四、复现范围

公开命令可演示插件、核对匿名结果和复算费用。重新生成模型答卷还需按[数据与索引准备说明](https://github.com/Passer1202/dsh-3d-plugin/blob/c1c069b01473f06efeaa10f0dfbe8f3b3d09ec3c/evaluation/README.md)在本地准备 BrowseComp-Plus、固定 BM25 索引、Java 21 和检索环境，并另行申请付费模型访问。具体题号、模型和预算以两批冻结方案为准。历史版本的服务端模型不保证持续可用。原始题库、标准答案、逐轮轨迹、评审映射和密钥均不随课程材料分发。
