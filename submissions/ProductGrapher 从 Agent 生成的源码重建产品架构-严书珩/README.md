# ProductGrapher 从 Agent 生成的源码重建产品架构

**选题方向** Track 3

## 项目简介

ProductGrapher 帮助用户核对编程 Agent 生成的代码是否符合业务需求。它通过静态分析提取 Python 代码的调用关系，再用大模型解释业务逻辑，并将讲解关联到源码行。在 GraphRAG 实验中，生成的业务图覆盖了 CodeWikiBench 56 项要求中的 48 项，加权得分为 82.59/100。

## 如何运行或复现实验

1. [项目源码](https://github.com/Ykujico55/ProductGrapher/tree/65a983419e5122b8a1ee64ef7de0fdd1dcaae24c)自带教务管理示例。准备 Git 和 Python 3.10 及以上版本即可，无需额外下载数据。
2. 在课程仓库外的工作目录执行以下命令。示例可直接运行，如需安装命令行工具，可在项目根目录执行 `python -m pip install .`。

   ```bash
   git clone https://github.com/Ykujico55/ProductGrapher.git
   cd ProductGrapher
   git checkout --detach 65a983419e5122b8a1ee64ef7de0fdd1dcaae24c
   python -m how2trust export examples/school_demo -o school.html --json school.json
   ```

3. 用浏览器打开项目根目录下的 `school.html` 查看选课流程和对应源码。`school.json` 保存图中数据。按[实验记录](artifacts/README.md)中的 PPT 页码核对缓存、业务讲解和调用关系的评测结果。

## 材料索引

- [汇报 PPT](slides/slides.pptx)
- [组内分工](CONTRIBUTIONS.md)
- [项目代码与运行配置](code/)
- [开发记录与实验结果](artifacts/)（[GraphRAG 评分明细](https://github.com/Ykujico55/ProductGrapher/blob/65a983419e5122b8a1ee64ef7de0fdd1dcaae24c/examples/graphrag-a398cc38/scores.json)、[PyCG 逐例结果](artifacts/pycg-results.json)）
