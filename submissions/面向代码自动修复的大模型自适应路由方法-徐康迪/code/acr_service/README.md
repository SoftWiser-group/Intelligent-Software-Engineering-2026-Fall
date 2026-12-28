# ACR Service — 基于 Regret-Gated Cascade 的代码修复与自适应路由服务

`acr_service` 是面向生产环境的独立 FastAPI 服务与轻量 Python SDK，基于 BigCodeBench 弱起手多轮 CI 修复实验验证的 **Regret-Gated Cascade（L2-LR 双阈值门控级联）+ Clean-Handoff Rollback + OnlineRollingCalibration** 构建，对外提供：

1. **端到端托管修复接口**（`POST /v1/repair` 同步/SSE 流式，`POST/GET /v1/repair/jobs` 异步任务）：弱起手生成/接管 → 沙箱执行单元测试 → Regret 门控路由升级强模型或双失败早停；
2. **轻量纯路由决策接口**（`POST /v1/route/decide`、`POST /v1/route/feedback`）：零沙箱、毫秒级决策与反馈闭环，供 CI / IDE / Coding Agent 集成；
3. **校准与可观测性接口**（`GET /v1/artifacts`、`POST /v1/calibrate`、`GET /v1/metrics/summary`、`GET /health`）：按模型对隔离路由权重、5 折 OOF 离线标定热加载与成本节省账本统计。

---

## 默认路由模型 v2.0.0

默认模型对使用 Hard-148 训练的单头逻辑回归，参数来自 `results/course_router/frozen_router_params.json`。旧权重保留在 `artifacts/legacy/`，可用 `RegretGatedCascadeRouter(artifacts_dir=Path("acr_service/artifacts/legacy"))` 复现。各档位共享模型权重，只有默认档位做了以下对照。

Holdout-200 探索性离线回放中，原版通过 152 题，修正版通过 156 题，每千题成本从 3.4559 美元增至 3.5137 美元。回放从同一初稿独立运行强模型，只使用剩余轮数内的结果。实际接管还会受到弱模型修改和回滚提示的影响，修正版尚未做真实 API 评估。

### 离线校准

向 `POST /v1/calibrate` 同时提交 `tasks` 和 `steps` 时，服务按任务重算标签。第 r 轮仅在弱模型到最后仍失败，且强模型从初稿开始能在前 `max_rounds - r + 1` 次调用内通过时标为正例。例如，四轮上限下，强模型第三次才通过的任务在第二轮仍可升级获益，在第三轮已来不及。

初稿失败的每题须提供从第 1 轮到首次通过或预算耗尽的两条连续轨迹，以及每次弱修前的决策样本。缺轮、重复或通过后继续提供决策样本会返回 HTTP 400。响应中的 `labels_changed` 统计与传入 `y_regret_step` 不同的标签数，`label_source` 为 `remaining_budget`。仅传步骤或从账本读取时沿用已有标签，标为 `provided`，无法重建反事实轨迹。校准成功后，balanced 和 custom 默认继承模型的阈值、探测轮数和修复上限。

## 核心机制

- **17 维零 Token 特征 + L2-LR 双阈值门控**：仅利用 CI 报错诊断（错误大类、失败用例数、失败率、Traceback 深度、`task_func` 栈帧）与跨轮进展信号（`delta_failed_tests`、停滞轮次、错误转移），无需额外 LLM 评审 Token，Holdout-200 离线回放与原实验误差 `< 1e-6`。
- **Clean-Handoff Rollback**：弱模型首次升级强模型时严格判定 `strict_progress`：
  - 有实质进展：`keep_weak`（保留弱模型改后代码）；
  - 无实质进展：
    - `rollback_c0_with_notice`（默认，方案 A）：代码基底与主 CI 报错回滚到干净 Round 0（C0），仅附加精简回滚声明 + 弱模型上一轮清洗截断后 Traceback 尾段（≤ 350 字符）+ 单行尝试历史摘要，严格丢弃弱模型代码与解释文本（旧版模型在 Holdout-200 实测 Pass@1 **76.00%**，总成本 **3.20 USD/1k**，较全程强模型省 **46.0%**）。
    - `reset_clean_c0`（方案 B，`quality` 档默认）：连同弱模型失败历史一并清空，强模型从干净 C0 重启（旧版模型在 Holdout-200 实测 Pass@1 **76.50%**，较全程强模型省 **43.3%**）。
- **新模型对冷启动保护**：若请求的 `(weak_model, strong_model)` 尚无专属权重，自动加载默认权重 `qwen3-coder-flash__deepseek-v4-pro.json` 作为 Warm-Start 先验，在前 20 题（可由 `ACR_COLD_START_SAFE_TASKS` 配置）强制 `effective_tau_stop = 0.0` 防误杀，并自动启用 `OnlineRollingCalibration` 增量重拟合与滚动阈值校准。
- **双失败早停诊断出口**：触发 `early_stop_dualfail` 时返回结构化 `handoff_diagnosis`（错误大类、失败用例摘要、停滞原因、预估 Regret 概率、人工介入建议）。

---

## 策略档位 (`config/presets.yaml`)

| 档位 (`preset`) | `k` | `lambda_fp` | `probe_rounds` | `max_rounds` | `tau_escalate` | `tau_stop` | `handoff_policy` | 说明 |
|---|---:|---:|---:|---:|---:|---:|---|---|
| `economy` | 1.2 | 0.50 | 1 | 3 | 0.52 | 0.34 | `rollback_c0_with_notice` | 省钱与双失败拦截优先（开启在线校准） |
| `balanced`（默认） | 2.0 | 0.28 | 1 | 4 | 0.40 | 0.3167 | `rollback_c0_with_notice` | 按剩余修复轮数校准 |
| `quality` | 5.0 | 0.12 | 1 | 4 | 0.30 | 0.0 | `reset_clean_c0` | 精度优先，关闭早停 |
| `custom` | 可覆盖 | 可覆盖 | 可覆盖（支持 `0`） | 可覆盖 | 可覆盖 | 可覆盖 | 可覆盖 | 支持请求级覆盖全部阈值与 `max_budget_usd` |

---

## 快速启动

### 1. 环境变量配置

服务默认读取仓库根目录 `.env` 或进程环境变量（参考根目录 `.env.example`）：

```bash
# 模型 API 凭证（仅调用 /v1/repair 托管修复时需要；纯路由 /v1/route/* 零 LLM 调用）
QWEN_API_KEY=...
QWEN_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
QWEN_MODEL=qwen3-coder-flash

DEEPSEEK_API_KEY=...
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-v4-pro
DEEPSEEK_THINKING=disabled

# 可选：启用服务级 API Key 鉴权（未设置时不鉴权；/health 与 /docs 始终放行）
# ACR_API_KEY=your-service-secret

# 可选：自定义 SQLite 账本路径与冷启动安全期题数
# ACR_DB_PATH=acr_service/storage/acr_ledger.db
# ACR_COLD_START_SAFE_TASKS=20
```

### 2. 本地启动（Uvicorn）

在仓库根目录 `d:\adaptive-code-review` 下执行：

```powershell
D:\adaptive-code-review\.venv\python.exe -m uvicorn acr_service.api.app:app --host 127.0.0.1 --port 8000
```

启动后访问 OpenAPI 文档：`http://127.0.0.1:8000/docs`

### 3. Docker 构建与运行

```bash
docker build -t acr-service:latest ./acr_service
docker run -d --name acr-service -p 8000:8000 --env-file .env acr-service:latest
```

---

## API 接口清单

| 方法与路径 | 功能 |
|---|---|
| `GET /health` | 健康检查（返回已加载模型对数量与默认模型对） |
| `POST /v1/repair` | 端到端托管修复（`stream=false` 同步返回，`stream=true` SSE 流式推送） |
| `POST /v1/repair/jobs` | 异步提交托管修复任务（返回 `202` 与 `job_id`） |
| `GET /v1/repair/jobs/{job_id}` | 查询异步任务状态与结果 |
| `POST /v1/route/decide` | 轻量零沙箱纯路由决策（支持 raw `unittest`/`pytest` 输出或结构化诊断） |
| `POST /v1/route/feedback` | 回传真实执行结果与费用，写入账本并触发 `OnlineRollingCalibration` |
| `GET /v1/artifacts` | 查看所有已加载的模型对权重版本与阈值元数据 |
| `POST /v1/calibrate` | 执行 5 折任务级 OOF 网格搜索，生成并热加载指定模型对的 `router.json` |
| `GET /v1/metrics/summary` | 聚合统计通过率、总成本、对比全程强模型估算节省率、强模型路由率与平均时延 |

---

## 调用示例

### `curl` 示例

```bash
# 1. 健康检查
curl -s http://127.0.0.1:8000/health

# 2. 纯路由决策（零沙箱毫秒级）
curl -s -X POST http://127.0.0.1:8000/v1/route/decide \
  -H "Content-Type: application/json" \
  -d '{
    "task_id": "demo-001",
    "round_idx": 2,
    "preset": "balanced",
    "history": [
      {"round_idx": 0, "passed": false, "error_category": "AssertionError", "tests_run": 5, "failed_tests_count": 2, "raw_error_len": 320, "traceback_depth": 1, "has_task_func_frame": 1},
      {"round_idx": 1, "passed": false, "error_category": "AssertionError", "tests_run": 5, "failed_tests_count": 2, "raw_error_len": 320, "traceback_depth": 1, "has_task_func_frame": 1, "code_changed": 1}
    ]
  }'

# 3. 回传反馈并查询成本节省账本
curl -s -X POST http://127.0.0.1:8000/v1/route/feedback \
  -H "Content-Type: application/json" \
  -d '{
    "task_id": "demo-001",
    "round_idx": 2,
    "action_taken": "escalate_strong",
    "passed": true,
    "cost_usd": 0.0021,
    "estimated_full_strong_usd": 0.0055,
    "latency_sec": 4.2,
    "weak_calls": 1,
    "strong_calls": 1
  }'

curl -s http://127.0.0.1:8000/v1/metrics/summary
```

### Python SDK 示例 (`acr_service/sdk/client.py`)

```python
from acr_service.sdk.client import ACRClient

with ACRClient("http://127.0.0.1:8000") as client:
    print(client.health())

    # 1. 纯路由决策
    decision = client.decide(
        task_id="sdk-demo-1",
        round_idx=2,
        preset="balanced",
        history=[
            {
                "round_idx": 0,
                "passed": False,
                "error_category": "AssertionError",
                "tests_run": 5,
                "failed_tests_count": 2,
                "raw_error_len": 280,
                "traceback_depth": 1,
                "has_task_func_frame": 1,
            },
            {
                "round_idx": 1,
                "passed": False,
                "error_category": "AssertionError",
                "tests_run": 5,
                "failed_tests_count": 2,
                "raw_error_len": 280,
                "traceback_depth": 1,
                "has_task_func_frame": 1,
                "code_changed": 1,
            },
        ],
    )
    print("Action:", decision["action"], "| Handoff:", decision["handoff_mode"])

    # 2. 回传反馈
    fb = client.feedback(
        task_id="sdk-demo-1",
        decision_id=decision["decision_id"],
        round_idx=2,
        action_taken=decision["action"],
        passed=True,
        cost_usd=0.0018,
        estimated_full_strong_usd=0.0052,
        latency_sec=3.8,
        weak_calls=1,
        strong_calls=1,
    )
    print("Feedback recorded:", fb["recorded"])

    # 3. 端到端托管修复（若 initial_code 已通过则 0 API 调用直接早退）
    res = client.repair(
        task_id="sdk-repair-1",
        task_prompt="Write task_func(x) returning x * 2.",
        test_code="import unittest\nclass TestCases(unittest.TestCase):\n    def test_ok(self):\n        self.assertEqual(task_func(3), 6)\n",
        initial_code="def task_func(x):\n    return x * 2\n",
    )
    print("Repair passed:", res["passed"], "| Reason:", res["stopped_reason"])
    print("Metrics summary:", client.metrics())
```

---

## 测试运行

```powershell
D:\adaptive-code-review\.venv\python.exe -m pytest -v -o cache_dir=acr_service/.pytest_cache acr_service/tests/
```
