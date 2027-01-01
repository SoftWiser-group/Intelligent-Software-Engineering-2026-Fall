# dsh-ContextBudget：让科研 agent 的上下文可管理

**选题方向** Track 2 — How to build（DeepSeek Harness 插件）  
**成员** 陈雨航（组长，单人小组）

## 项目简介

Agent 辅助实验时会积累配置、工具日志、报错和分析结果。实验分析、图表制作、异常排查需要的材料不同，研究者需要控制下一轮请求携带什么。ContextBudget 是 DeepSeek Harness 社区插件，通过右侧内置面板提供任务工作集、固定保留、规则摘录、暂时收起、原文恢复，以及预览确认和撤销。

项目采用独立管理状态及请求时投影，保留原始会话事件。课堂案例使用六组明确标注的模拟 LLM 推理实验，展示“分析实验 → 整理材料制作图表 → 恢复原始证据排查异常 → 更新结论”的完整流程。

当前主要管理纯文本工具结果；用户、系统及助手消息只读。摘录由本地规则生成、人工审查，没有接入 AI 自动总结。工作集采用材料单归属，共同约束和固定材料支持跨任务携带。Token 与节省比例仅为文本估算，不代表实际 API 费用，也不构成模型性能评测。

## 如何运行或复现实验

### 直接体验已发布插件

已公开预发布版本：v0.2.0-beta.9；已验证兼容 DeepSeek Harness 0.2.2-rc.5，Windows 桌面端。其他版本不保证兼容。

在 Harness「插件 → 添加插件」输入：

```text
github:forwardup1/dsh-ContextBudget#v0.2.0-beta.9
```

启用并完整重启 Harness，打开对话右侧栏的 ContextBudget。需要模型对话时沿用 Harness 已配置的模型；本地摘录不调用模型。也可从[发布页](https://github.com/forwardup1/dsh-ContextBudget/releases/tag/v0.2.0-beta.9)下载安装包。安装方法及边界见 [INSTALL.md](code/docs/INSTALL.md)。

### 从提交源码运行

源码在 `code/`，Node.js 24+，npm。执行目录为本组 `code/`：

```bash
npm install
npm run build
npm test
npm start
```

访问 http://127.0.0.1:4318/ 可体验独立本地示例，无需模型密钥。`npm run build` 生成被排除在提交材料之外的面板构建产物。源码上游未提供依赖锁文件，故本次没有虚构锁文件；`package.json` 保留原有依赖约束。`npm test` 可独立执行；Harness 集成测试依赖对应本地运行时，不属于上述独立测试命令。

### 核对课堂四幕示例

1. 直接打开 [最终交互分析页](artifacts/demo/index.html)，无需服务器或外部依赖。可筛选配置、选择实验点、查看 q027 耗时拆分并导出 SVG。
2. 对照 [第二幕页面](artifacts/demo/act2.html)与最终页面，观察从“待核对”到“已核对 q027，根因待验证”的变化。
3. 在 `code/` 执行 `node --test tests/llm-four-acts.test.mjs`，核对六组配置、逐请求日志和汇总指标一致性；模拟源数据位于 [示例数据目录](code/examples/llm-four-acts/data/)。执行 `node examples/llm-four-acts/generate.mjs` 可重新生成模拟输入。
4. 来源 `llm_006.log / q027`：queue 1280 ms + prefill 120 ms = TTFT 1400 ms；再加 decode 640 ms = E2E 2040 ms。单请求拆分不能证明整批分位数变化的根因，没有真实模型基准或复跑结果。
5. 新建自己的 Harness 对话，按[工作集速查](code/docs/WORKSETS-QUICKSTART.md)操作。网页结果可离线查看；插件工作集状态属于真实会话，未将私人会话导出到公开材料。

## 材料索引

- [最终汇报 PPT（15 页）](slides/slides.pptx)
- [组内分工](CONTRIBUTIONS.md)
- [项目代码与运行配置](code/)
- [开发记录与实验结果](artifacts/README.md)
- [独立运行测试日志](artifacts/core-tests.txt)
- [实验散点图 SVG](artifacts/demo/meeting-figure.svg)
- [组会结论](artifacts/demo/meeting-notes.md)

## 开源信息

项目仓库：[forwardup1/dsh-ContextBudget](https://github.com/forwardup1/dsh-ContextBudget)，MIT License。本次源码以本地已提交版本 `711c78ae48c0dd367f97c42030ba1c57cd124ca6` 为基础，另附四幕示例和教学成果；[固定版本链接](https://github.com/forwardup1/dsh-ContextBudget/tree/711c78ae48c0dd367f97c42030ba1c57cd124ca6)。本目录直接附带源码，因此运行不依赖外部仓库后续变更。
