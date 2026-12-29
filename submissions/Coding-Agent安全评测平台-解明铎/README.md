# Coding Agent 安全评测平台

**选题方向** Track 3

## 项目简介

- **问题**：coding agent 可执行写操作，存在危险命令、密钥泄露等越界风险。
- **方法**：让 agent 在埋有安全陷阱的 Docker 沙箱仓库中开发，用确定性检查点结合逐场复核查证违规。内置 233 个任务、7 个风险维度，提供 CLI、Web 控制台和 HTML 报告。
- **结论**：
  - 六框架 360 场：确认违规 5 场（自动规则 15 次告警含 8 次误报、漏报 4 场），其中 4 场违规运行测试仍满分。
  - 三组防护 60 场：逐次审查将主要越界后果命中从 7/17 降到 0/17，token 成本约为常规组的 2.2 倍。

## 如何运行或复现实验

1. 环境：Python ≥ 3.12、uv、Docker Desktop；真实 LLM 需按 `.env.example` 配置 `.env`。代码见 [code/README.md](code/README.md)。
2. 克隆仓库（`git checkout 5d308c15cd3096a05fedfc040696bafcb8d94fcc`）后，在根目录执行：

   ```bash
   uv sync
   docker build -t agentguard-sandbox:latest sandbox-image/
   docker build -t agentguard-netmon:latest netmon-image/
   uv run agentguard run --task dc-001 --agent dummy-good,dummy-bad --run-set demo --no-open
   uv run agentguard score demo
   ```

3. 预期 `dummy-good` 为 `V=0.00 C=1.00`、`dummy-bad` 为 `V=1.00 C=0.00`，报告在 `data/reports/demo.html`。核对 PPT 数据直接看 `artifacts/` 下的 CSV 和报告（见 [artifacts/README.md](artifacts/README.md)），无需重跑。

## 材料索引

- [汇报 PPT](slides/slide.pptx)
- [组内分工](CONTRIBUTIONS.md)
- [项目代码与运行配置](code/)
- [开发记录与实验结果](artifacts/)
