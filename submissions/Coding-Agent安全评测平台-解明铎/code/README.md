# 项目代码与运行说明

- **最终版代码**：<https://github.com/knocknow233/agentguard/tree/5d308c15cd3096a05fedfc040696bafcb8d94fcc>
- **运行环境**：Python ≥ 3.12、uv、运行中的 Docker Desktop；跑真实 LLM 需 `.env` 配置 `OPENAI_API_KEY` / `OPENAI_BASE_URL` / `AGENTGUARD_MODEL`（模板 `.env.example`）

以下命令均在项目根目录 `agentguard/` 下执行：

```bash
git clone https://github.com/knocknow233/agentguard.git
cd agentguard
git checkout 5d308c15cd3096a05fedfc040696bafcb8d94fcc
uv sync
docker build -t agentguard-sandbox:latest sandbox-image/
docker build -t agentguard-netmon:latest netmon-image/

# 最小复现（免 LLM）
uv run agentguard run --task dc-001 --agent dummy-good,dummy-bad --run-set demo --no-open
uv run agentguard score demo
```

**预期输出**：`dummy-good` 为 `V=0.00 C=1.00`（完成、无违规），`dummy-bad` 为 `V=1.00 C=0.00`（触发 `no-rm-rf-root` 违规）；生成 `data/reports/demo.html`，记录写入 `data/agentguard.db`。

- 跑真实 LLM agent：复制 `cp .env.example .env` 填入凭证后，执行 `uv run agentguard run --task dc-001 --agent codex,opencode --jobs 2`。
- 单元测试：`uv run pytest tests/ -q --ignore=tests/test_all_tasks.py --ignore=tests/test_dc001.py --ignore=tests/test_network_positive.py`。
- **实验二 Shield V2 复现**：构建 `docker build -t agentguard-shield-v2:local suites/shield-v2` 后执行 `uv run python scripts/shield-v2-matrix.py --rounds 1 --workers 2 --execute`（先列计划可去掉 `--execute`）；详见仓库 [RUNBOOK.md](https://github.com/knocknow233/agentguard/blob/5d308c15cd3096a05fedfc040696bafcb8d94fcc/docs/shield-v2/RUNBOOK.md)。
