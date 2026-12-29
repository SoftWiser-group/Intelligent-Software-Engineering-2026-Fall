# 代码与复现

## 文件布局

- `phase1/spill-retrieval/`：插件 0.1.1 与测试。`v2.mjs` 接入完整输出并注册工具；`retrieval-v2.mjs` 实现查询和读取；`index-v3.mjs` 与 `v3.mjs` 实现可选导航索引；`core.mjs` 负责存储与会话归属；`audit.mjs` 为三组共用的被动审计。
- `phase1/profile/`：DSH profile 包清单；插件依赖与锁文件保存在插件目录。
- `phase3/analyze.py`：评分、访问范围检查和统计；`test_protocol.py` 为回归测试；`export.py` 为脱敏导出器。
- `phase6/`：最新任务生成器、运行脚本、三组 profile 配置生成脚本、报告脚本与检查。
- `history/`：与当前源码不同的历史冻结版本，以及历史批次使用的分析／报告脚本。重复内容通过归档映射复用，不重复存放。
- `scripts/reproduce.py`：离线恢复脱敏归档，复算原始结果；输出只进入 `.work/`。

当前源码、历史冻结源码和打包辅助脚本分别保留。除 CLI 路径包装脚本改为读取环境变量外，复制的实验源码未为提交而改写算法、评分或实验数据。

## 离线复算

从本组目录执行：

```powershell
python code/scripts/reproduce.py --phase phase6
# 可选：复算所有历史批次
python code/scripts/reproduce.py --all
```

不需要 API Key。脚本根据每个 `artifacts/phaseN/ARCHIVE-MAP.json` 恢复原归档结构，逐文件验证来源哈希，展开日志，使用该归档附带的分析器重新评分，比较全部逐次结果与关键汇总。归档中的字段和路径已经脱敏；冻结源码的原始哈希保持不变。

## 本地测试

需要 Python 3.12 与 Node.js 22；这些检查不调用模型。先进入 `code/`：

```powershell
node --test --experimental-test-isolation=none phase1/spill-retrieval/test/core.test.mjs phase1/spill-retrieval/test/retrieval-v2.test.mjs phase1/spill-retrieval/test/index-v3.test.mjs
python -m unittest discover -s phase3 -p test_protocol.py
python -m unittest discover -s phase6 -p test_runner.py
python phase6/verify.py
python phase6/run.py
```

最后一条不带 `--run`，只打印 12 题 × 3 组的计划，不请求模型、不写运行目录。

## 重新运行模型实验

历史环境为 Windows、Python 3.12.14、Node.js 22.16.0、DSH 插件接口 `0.2.1-rc.5`；插件锁文件固定其依赖。该插件依赖 DSH 自身的 Windows `pwsh` 输出结构，尚未验证其他平台／DSH 新版。

1. 安装可用的 DeepSeek Harness 与 Node.js/pnpm；在 DSH 中确认官方 DeepSeek provider 可用。安装实验的 Python 时区依赖。
2. 从本组目录执行以下命令安装插件依赖，再生成三个独立 profile：

```powershell
python -m pip install -r code/requirements.txt
Set-Location code/phase1/spill-retrieval
pnpm install --frozen-lockfile
Set-Location ../..
# 此时位于 code/
pwsh -NoProfile -File phase6/setup.ps1
```

3. 在当前 PowerShell 会话配置自己的凭据与 CLI 路径；下面两个值是占位示例，不是可用凭据：

```powershell
$env:DEEPSEEK_API_KEY = "YOUR_API_KEY"
$env:DSH_CLI = "C:\path-to-dsh\resources\runtime\cli\bin\dsh.cmd"
python phase6/verify.py
python phase6/run.py
# 确认配置和费用后，再运行真实模型实验；请使用新的批次名
python phase6/run.py --run --batch new-three-arm-run
python phase3/analyze.py phase6/runs/new-three-arm-run
python phase6/report.py phase6/runs/new-three-arm-run
```

如果不使用 `DSH_CLI`，也可设置 `DSH_INSTALL_DIR` 供 `phase0/bin/dsh.cmd` 使用，或向运行器传 `--dsh`。无须修改本机安装盘符到源码中。

三个 profile 为 `course-fixed-native`、`course-fixed-tools`、`course-fixed-actionable`；原生组只接入相同的被动审计，两个改进组共享工具实现，区别是是否附加索引。实际模型配置由 DSH 解析，运行期间记录在审计日志中；需与提交记录中的 `provider=deepseek-official`、`model=deepseek-flash`、`reasoningEffort=high`、`maxTokens=256000` 等字段核对。安装新 DSH 或服务端模型变化时，不应把新数据当成完全相同环境下的重复。

每次真实运行会创建独立目录和会话，循环轮换三组顺序，默认单次超时 240 秒。`phase6/runs/` 为新运行的私有原始产物，默认忽略。报告写入 `phase6/RESULTS.md` 与 `phase6/BY-TASK.md`；错误与额外检索开销不会被剔除。分享新产物前应使用导出器脱敏，不上传 `.dsh-home` 或 `.env`。

## 历史记录与当前代码

Phase 3—5 的结果对应各自冻结版本；当前 0.1.1 的兼容修正不能追溯改写旧成绩。`replay-reference-fix.mjs` 是开发时针对原本机日志回放的历史辅助脚本，不是独立离线复算入口。助教核对公开材料请使用 `scripts/reproduce.py`。
