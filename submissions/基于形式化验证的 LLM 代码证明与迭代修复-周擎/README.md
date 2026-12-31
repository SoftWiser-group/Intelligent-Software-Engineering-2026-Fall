# 基于形式化验证的 LLM 代码证明与迭代修复

**选题方向** Track 3

本项目评测大语言模型生成 C 代码、功能规约和程序证明的能力，附 [100 道样例题](code/data/)。当 Boogie 验证失败时，系统把失败位置和相关变量值反馈给模型，帮助它修复证明。


[汇报 PPT](slides/slides.pptx) · [组内分工](CONTRIBUTIONS.md) · [项目代码](code/) · [开发记录与实验结果](artifacts/)

<details>
<summary>运行示例与数据来源</summary>

从本组目录运行以下命令，验证整数平方根的独立 Boogie 证明。需安装 Python 3.11，并将 Boogie 3.5.6（.NET 8）和 Z3 4.16.0 加入 PATH。

```bash
cd code
python3.11 -m pip install -r requirements.txt
python3.11 evaluate.py standalone lc69 --run --output /tmp/ise-lc69
```

模型评测需设置环境变量 `BASE_URL`、`API_KEY` 和 `MODEL`，将 `standalone` 换为 `code`、`spec`、`proof` 或 `repair`，每次指定新的输出目录。`code` 另需 Docker 和 `gcc:14` 镜像。

</details>
