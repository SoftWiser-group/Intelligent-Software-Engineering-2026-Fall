# 项目代码与运行配置

[汇报所用的完整代码版本](https://github.com/JonathanC6/ai4se-agent-context/tree/69be70b645c4f33b101b304807a99cef095f10fc) · [开发历史](https://github.com/JonathanC6/ai4se-agent-context/commits/69be70b645c4f33b101b304807a99cef095f10fc/)

| 方法 | 实现 |
| --- | --- |
| ReAct、PACE | [完整历史基线](https://github.com/JonathanC6/ai4se-agent-context/blob/69be70b645c4f33b101b304807a99cef095f10fc/PACE/benchmarks/paper_pilot.py)、[记忆存储与上下文组织](https://github.com/JonathanC6/ai4se-agent-context/tree/69be70b645c4f33b101b304807a99cef095f10fc/PACE/src/pace) |
| DAG-PACE | [依赖回溯、锚点保护与版本替代](https://github.com/JonathanC6/ai4se-agent-context/blob/69be70b645c4f33b101b304807a99cef095f10fc/DAG-PACE/src/dag_pace/strategy.py) |
| 评测 | [题单准备、检索、运行与评分](https://github.com/JonathanC6/ai4se-agent-context/tree/69be70b645c4f33b101b304807a99cef095f10fc/PACE/benchmarks/course)、[本地输入计数](https://github.com/JonathanC6/ai4se-agent-context/blob/69be70b645c4f33b101b304807a99cef095f10fc/PACE/benchmarks/usage_meter.py) |

## 安装与测试

按[小组说明](../README.md)切换到固定版本后，从 `ai4se-agent-context/` 根目录执行。使用 macOS 或 Linux、Python 3.12 和支持 FTS5 的 SQLite。

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install numpy==2.5.5 tokenizers==0.22.2 onnxruntime==1.32.0 -r PACE/requirements-reader.txt
export PYTHONPATH=PACE:PACE/src:DAG-PACE/src:PACE-v2/src
.venv/bin/python -m unittest discover -s PACE/tests
.venv/bin/python -m unittest discover -s DAG-PACE/tests
```

## 运行第 9 页的 WebWalkerQA 对照

三组共用 Claude Sonnet 4.6，每题最多 24 步，每次动作输入最多 6,000 token。PACE 和 DAG-PACE 均在全文达到窗口预算的 90% 后开始分档。DAG 组关闭 Anchor，保留依赖回溯和版本替代。

在同一终端设置环境变量 `PACE_API_KEY` 和 `PRIOR_ROOT`。前者为 Labhuan 凭据，后者为历史项目根目录，其中应有 `PACE/.cache/webwalkerqa/main.jsonl` 和 `PACE/.cache/research-web-v1/pages/`。原实验的 242 份网页保存在实验机器上，使用其他缓存会改变检索范围。公开的逐题表可用于[离线复算](../artifacts/README.md#离线复算)。

```sh
model_url=https://huggingface.co/Xenova/bge-m3/resolve/4de13258303883538bd53b696b452bf8099f0858
mkdir -p PACE/.cache/bge-m3-pilot
curl -fL "$model_url/tokenizer.json" -o PACE/.cache/bge-m3-pilot/tokenizer.json
curl -fL "$model_url/onnx/sentence_transformers_int8.onnx" -o PACE/.cache/bge-m3-pilot/sentence_transformers_int8.onnx
.venv/bin/python -m benchmarks.course.prepare web --assets assets --prior "${PRIOR_ROOT:?请指定历史项目根目录}"
.venv/bin/python -m benchmarks.course.run web --assets assets --out course-results --jobs 2
.venv/bin/python -m benchmarks.course.report --assets assets --out course-results
```

汇总结果写入 `course-results/course-summary.md`，逐题结果写入 `course-results/course-scores.csv`。第 6 页在线 20 题使用多轮实测记录，题目来源及补测条件见[在线实验复盘](https://github.com/JonathanC6/ai4se-agent-context/blob/69be70b645c4f33b101b304807a99cef095f10fc/docs/课程汇报/WebWalkerQA二十题复盘.md)。另两项基准的语料准备和授权要求见[三项实验说明](https://github.com/JonathanC6/ai4se-agent-context/blob/69be70b645c4f33b101b304807a99cef095f10fc/docs/课程汇报/实验说明.md)。
