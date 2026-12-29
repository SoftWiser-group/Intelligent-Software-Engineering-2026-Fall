# 检索智能体的上下文压缩与纠偏

**选题方向** Track 2

## 项目简介

检索智能体反复换词搜索，仍可能收到同一批摘要。即使搜到了有用的文档，它也可能迟迟不打开正文。我们在 DeepSeek Harness 中实现了 `guided-v2` 插件。插件保留文档编号，压缩重复片段，并在检索停滞或只搜不读时，建议模型核对未读文档或换一个假设。压缩和提醒均由本地规则完成。

在 BrowseComp-Plus 的 120 道同题复测中，原版答对 61 题，改进版答对 65 题。按现有用量回执，作答模型总费用从 17.65 元降至 6.38 元，**节省 63.9%**。正确率差异未达到统计显著。另用 24 道开发题单独开关常规提醒，两组均答对 17 题，提醒本身的节费效果仍有不确定性。

## 如何运行或复现实验

项目源码和完整开发历史保存在[独立仓库的汇报版本](https://github.com/Passer1202/dsh-3d-plugin/tree/c1c069b01473f06efeaa10f0dfbe8f3b3d09ec3c)。以下命令从任意空目录开始，后续命令均在克隆出的项目根目录执行。复算使用 Python 3.12 标准库。匿名逐题数据已随仓库提供，无需下载语料、配置密钥或调用在线模型。

```sh
git clone https://github.com/Passer1202/dsh-3d-plugin.git
cd dsh-3d-plugin
git switch --detach c1c069b01473f06efeaa10f0dfbe8f3b3d09ec3c
python3 -B research/guided120/paper_tables.py
python3 -B research/guided120/paper_figures.py
```

第一条 Python 命令核对 120 题的答对数、节费率和 24 对消融结果，第二条核对 4 张图。两条命令都只读现有材料。可按[汇报页码索引](artifacts/README.md)对照逐题表和图表。

要在本地运行插件演示，请用 Node.js 24.22.3 在同一目录执行以下命令。演示使用预设响应，无需模型额度。原版与改进版送入会话的工具文本应分别为 54,252 和 21,309 字节。测试范围和复现限制见[代码说明](code/README.md)。

```sh
npm ci --ignore-scripts
node scripts/demo-guided-v2.js
```

## 材料索引

- [期末汇报 PPT，含讲稿](slides/slides.pptx)
- [组内分工](CONTRIBUTIONS.md)
- [项目代码与运行配置](code/README.md)
- [开发记录、逐题结果和失败案例](artifacts/README.md)
- [完整实验报告](https://github.com/Passer1202/dsh-3d-plugin/blob/c1c069b01473f06efeaa10f0dfbe8f3b3d09ec3c/实验报告.md)（[PDF](https://github.com/Passer1202/dsh-3d-plugin/blob/c1c069b01473f06efeaa10f0dfbe8f3b3d09ec3c/output/pdf/检索引导插件实验报告.pdf)）
