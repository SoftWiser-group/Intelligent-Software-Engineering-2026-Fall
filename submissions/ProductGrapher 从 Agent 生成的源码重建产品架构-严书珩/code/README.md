# 项目代码与复现说明

[ProductGrapher 最终版本](https://github.com/Ykujico55/ProductGrapher/tree/65a983419e5122b8a1ee64ef7de0fdd1dcaae24c) · [开发历史](https://github.com/Ykujico55/ProductGrapher/commits/65a983419e5122b8a1ee64ef7de0fdd1dcaae24c/) · [依赖清单](https://github.com/Ykujico55/ProductGrapher/blob/65a983419e5122b8a1ee64ef7de0fdd1dcaae24c/pyproject.toml)

本组使用独立公开仓库，命令行和 Python 包沿用 `how2trust` 这个名称。按[小组 README](../README.md) 检出固定版本。除第一节外，以下命令均在 **ProductGrapher 仓库根目录**执行。

需要 Python 3.10 及以上版本和 Git。项目没有需要另行安装的第三方运行时依赖。直接使用 `python -m how2trust` 即可。若要安装命令行入口，可在虚拟环境中执行 `python -m pip install .`，构建需要 setuptools 61 或更高版本。

## 1. 从归档数据复算第 7–9 页

在**课程仓库的本组目录**打开终端，向[复算脚本](check_results.py)传入已检出的 ProductGrapher 目录。例如，项目放在用户主目录时，可在 PowerShell 或 Bash 运行以下命令。

```sh
python -X utf8 code/check_results.py "$HOME/ProductGrapher"
```

脚本只读取固定版中两份 JSON，不调用模型。

- [缓存记录](https://github.com/Ykujico55/ProductGrapher/blob/65a983419e5122b8a1ee64ef7de0fdd1dcaae24c/docs/答辩/历史版本/How2Trust-答辩缓存实测.json)给出各阶段的请求数和字符数。GraphRAG 修改排序后的初读正文减少 98.64%，python-dotenv 调整条件顺序后全流程输入字符减少 71.91%。
- [评分记录](https://github.com/Ykujico55/ProductGrapher/blob/65a983419e5122b8a1ee64ef7de0fdd1dcaae24c/examples/graphrag-a398cc38/scores.json)保留每项判读、证据和完整权重树。脚本取 `criteria` 的 0/1 判断，按 `scoredRubrics` 中每层子项权重逐级计算均值。预期覆盖 48/56 项，加权得分 82.59/100。评分规则见[官方实现](https://github.com/FSoft-AI4Code/CodeWikiBench/blob/00f56b656b9fb8f23b87aecbfdcf19510e3e4f36/src/judge/judge.py)。

## 2. 重跑第 10 页的 PyCG 微基准

下载[固定版本的评测数据](https://github.com/vitsalis/pycg-evaluation-icse-2021/tree/ce37eb5668465b0c17371914e863d699826447ee/data/micro-benchmark)。本实验只用 `data/micro-benchmark`，无需下载宏基准子模块。

```sh
git clone https://github.com/vitsalis/pycg-evaluation-icse-2021.git ../pycg-evaluation
git -C ../pycg-evaluation checkout --detach ce37eb5668465b0c17371914e863d699826447ee
python tests/bench_pycg.py ../pycg-evaluation/data/micro-benchmark --json pycg-results.json
```

[评测脚本](https://github.com/Ykujico55/ProductGrapher/blob/65a983419e5122b8a1ee64ef7de0fdd1dcaae24c/tests/bench_pycg.py)逐例比较调用方与目标名称组成的去重集合。终端应显示 112 个用例，其中 69 个用例完全匹配。根目录的 `pycg-results.json` 可与[归档结果](../artifacts/pycg-results.json)逐例对照。`extra` 列出参考答案以外的预测，`missing` 列出漏掉的调用。

## 3. 运行回归测试

第 6、14、15 页的回归用例使用本地固定响应。下列命令分别检验调用条件变化后的缓存复用，以及业务归并所需的证据。

```sh
python -m unittest discover -s tests -p test_incremental_semantics.py -v
python -m unittest discover -s tests -p test_capability_domains.py -v
```

全量测试另含一个 SemArc 用例，它会逐字比较 Python 示例源码与已保存的架构图。Git 统一换行后，这个用例会报源码不一致。以下第一条命令在**新检出的副本**中还原该样例的换行格式，仅影响 `audit/terra-fulfillment/project` 下的四个 Python 文件。

```sh
python -c "from pathlib import Path; root=Path('audit/terra-fulfillment/project'); crlf={'__init__.py','store.py'}; [p.write_text(p.read_text(encoding='utf-8'), encoding='utf-8', newline='\r\n' if p.name in crlf else '\n') for p in root.rglob('*.py')]"
python -X utf8 -m unittest discover -s tests -v
```

本次复核使用 Windows 和 Python 3.12.14，196 项测试全部通过。其他平台会跳过 Windows 启动器测试。

## 4. 生成新的业务讲解（可选）

按[模型配置示例](https://github.com/Ykujico55/ProductGrapher/blob/65a983419e5122b8a1ee64ef7de0fdd1dcaae24c/README.md#模型可选)在本地创建 `providers.json`，用环境变量提供模型密钥。以下命令会把教务示例的代码片段发送给所选模型，生成讲解文件和可离线打开的业务图。

```sh
python -m how2trust export examples/school_demo --llm-config providers.json --with-semantics --semantics guide.json -o business.html
```

已归档的 GraphRAG 业务图可直接从 `examples/graphrag-a398cc38/workbench.html` 打开。重新生成的内容会受模型版本和响应影响。
