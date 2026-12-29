# 智能体的上下文信息组织方法探究

**选题方向** Track 2　　**组长** 陈谦

## 项目简介

智能体连续浏览网页时，怎样在有限的上下文窗口中保留答题所需的证据？我们复现了 PACE，按语义相关度决定每段历史展示多少内容。在此基础上，我们设计了 DAG-PACE，让智能体在执行动作时标记用到的旧证据，后续检索时沿依赖关系找回这些证据。

在 WebWalkerQA 在线 20 题中，ReAct 答对 6 题，PACE 答对 11 题。另一次实验让三组在相同的 242 份网页中完成 15 题。PACE 和关闭 Anchor 的 DAG-PACE 都答对 9 题。加入依赖后，智能体多走 12 步，累计输入增加 36.0%，准确率持平。

## 如何运行或复现实验

在任意工作目录执行以下命令。离线示例使用 Python 3.9 及以上版本的标准库和仓库内的示例网页，无需 API 密钥。

```sh
git clone https://github.com/JonathanC6/ai4se-agent-context.git
cd ai4se-agent-context
git switch --detach 69be70b645c4f33b101b304807a99cef095f10fc
PYTHONPATH=PACE/src python3 -m pace demo --output PACE/results/demo.json
```

示例运行成功时，终端显示 `status` 为 `finished`、`exact_match` 为 `true`，并执行一次 Glimpse。完整记录写入 `PACE/results/demo.json`。

在项目根目录运行[离线复算命令](artifacts/README.md#离线复算)，可用两份逐题 CSV 核对汇报第 6、9 页的答对数、成功提交数、步数和累计输入。重新运行模型需 Python 3.12、本地 BGE-M3 INT8 和 Claude Sonnet 4.6 接口。依赖、历史网页要求和评测命令见[运行配置](code/README.md)。

## 材料索引

- [期末汇报 PPT](slides/slides.pptx)
- [组内分工](CONTRIBUTIONS.md)
- [项目代码与运行配置](code/README.md)
- [开发记录、逐题结果与失败案例](artifacts/README.md)
