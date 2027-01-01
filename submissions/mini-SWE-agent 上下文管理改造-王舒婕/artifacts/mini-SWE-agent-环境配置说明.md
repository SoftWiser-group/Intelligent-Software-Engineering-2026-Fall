# mini-SWE-agent 环境配置说明

更新日期：2026-11-06。组员1环境搭建工作记录；单题试跑、10题基线及完整300题基线均已完成。

已验证：mini-SWE-agent 2.4.6 安装成功、初始依赖检查通过；Docker Desktop 4.98.0 / Docker CLI 29.9.2 已安装，Linux 引擎正常，`hello-world` 容器执行成功；Docker 的 `docker_data.vhdx` 和 `ext4.vhdx` 已实际创建于 E 盘；DeepSeek 官方 API 模型列表查询成功，返回 `deepseek-flash` 和 `deepseek-v4-pro`。

## 目录与版本

工作根目录：`<解压目录>`。Python 解释器使用本机已有的 Python 3.12.6；虚拟环境与本项目新增的大型数据放 E 盘。

| 路径 | 用途 |
| --- | --- |
| `.venv` | Python 虚拟环境，mini-swe-agent 固定为 2.4.6 |
| `mini-swe-agent` | 上游源码，已以 editable 方式安装，后续修改此处即可开发组件 |
| `Docker` | Docker Desktop 安装目标，安装后需验证 |
| `docker-data` | Docker WSL 磁盘目标，启动后需验证 |
| `cache\pip` | Python 下载缓存 |
| `cache\huggingface` | 数据集缓存 |
| `cache\installers` | Docker 安装程序 |
| `cache\temp` | 加载项目环境之后的临时文件 |
| `config` | Agent 配置、价格登记、加密凭据 |
| `runs` | 补丁、完整轨迹与运行日志 |
| `scripts` | 项目环境、密钥配置与单题试跑脚本 |
| `logs` | 安装及验证记录 |

Windows、原有 Python、Docker 的部分系统配置和日志仍可能在 C 盘；不迁移既有 Codex WSL 发行版。

## 使用方法

宿主机必须安装Git程序（GitPython不是Git程序的替代品），并能运行`git --version`。安装脚本会提前检查。交接包不需要携带`.git`历史：基线来源和完整性通过`SOURCE_COMMIT.txt`与`config/source-manifest.json`验证。

加载项目环境后可先运行`& $env:AGENT_PYTHON scripts/Check-Handoff.py`，检查Git、源码和本地数据快照。数据准备默认直接读取包内冻结JSON/JSONL，不要求已有Hugging Face缓存，也不需要联网下载数据集。模型API、Docker镜像及依赖下载仍需要网络。

先在自己的 PowerShell 窗口保存密钥：

```powershell
# 仅当前窗口有效，不修改系统或用户长期策略
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
powershell -NoProfile -ExecutionPolicy Bypass -File "<解压目录>\scripts\Set-DeepSeekKey.ps1"
```

密钥隐藏输入，使用 Windows DPAPI 加密到 `config\deepseek-key.dpapi`。只能由同一 Windows 用户解密使用，不要分享该文件。脚本不会把密钥写入 YAML。

然后加载项目环境，并检查 API：

```powershell
. "<解压目录>\scripts\Enter-Environment.ps1"
& $env:AGENT_PYTHON scripts\Check-Api.py
```

该 API 检查仅获取可用模型列表，不进行模型生成。检查输出保存在 `logs\api-models.json`。

Docker 引擎可用之后进行单题生成试跑：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "<解压目录>\scripts\Run-Pilot.ps1"
```

试跑使用 SWE-bench Lite 的 test 集第一题，1 个 worker、最多 30 步、4096 最大输出 token、非思考模式，单题费用估算上限 0.5 美元。步数和费用限制在模型调用之间检查，因此费用可能超出一个请求的金额；这不是服务商侧硬性扣费上限。

## 模型与成本记录

用户选择 DeepSeek 官方 API，地址 `https://api.deepseek.com`。当前配置保留请求名称 `deepseek-v4-flash`，通过 LiteLLM 的 OpenAI 兼容接口调用。

2026-11-06 查询官方说明：旧的 `deepseek-v4-flash` 请求会由 DeepSeek-V4.1-Flash-1017 提供服务。正式报告必须同时记录请求模型名、API 返回的模型名、运行日期及官方别名说明，不能将结果标为原始 V4 Flash 的独立成绩。

自定义成本登记采用当前 Flash 高峰期、缓存未命中的输入价格 $0.30 / 百万 token，输出 $1.20 / 百万 token。Agent 内成本是保守估算；实际扣费、缓存命中与非高峰折扣以官方账单为准。正式实验前需要复查价格。

## 从试跑到正式基线

1. 验证 Docker 为 Linux 容器后端，确认虚拟磁盘实际位于 E 盘。
2. 配置密钥，验证 API 连通性和工具调用兼容性。
3. 跑通单题生成，并使用官方 SWE-bench 评测工具执行补丁测试。
4. 再进行小样本实验，确认预算，固定实例 ID 列表、模型、参数、版本和评测方式。
5. 正式基线使用原始 Agent，不加入错题本和上下文淘汰组件。与组件实验使用相同样本和配置。
6. 保存每题 `*.traj.json`、`preds.json`、日志及官方评测结果。生成成功、提交补丁均不代表任务已解决；解决率必须来自实际测试。

建议统计：解决率、错误/失败数量、每题步数、输入/输出 token、耗时、估算与账单费用。将环境失败与任务修复失败分开记录。

## 复现安装

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "<解压目录>\scripts\Setup.ps1"
```

安装后的本机依赖快照写入被Git忽略的`config/requirements-local-windows.txt`。已入库的`config/requirements-lock-windows.txt`保留历史基线快照，安装不重写；二者都不是跨平台通用锁文件。

Docker Desktop 4.98.0 安装包使用 winget 官方清单提供的下载地址，安装前验证 SHA-256：

`cd6273d9eaa4f07fa7593fc6813d37e1004381cebc3f26047a2554fa5db24388`

安装参数使用 `--user --backend=wsl-2 --installation-dir="<解压目录>\Docker" --wsl-default-data-root="<解压目录>\docker-data"`。是否成功以实际验证记录为准。

## 当前遇到的问题

- 初始未发现 Docker CLI，需安装 Docker Desktop 并启动 Linux 引擎。
- 中途调整存储位置：停止 C 盘安装准备，在 E 盘重建虚拟环境，不直接移动 venv。C 盘残留的临时副本已弃用，可自行删除；正式运行使用项目解压目录。
- WSL 已安装，检测版本为 2.5.9.0；现有 `Codex-ConWeave` 发行版不改动。
- 用户已在本机配置 API 凭据，官方模型列表接口连通性检查成功。
- 首次单题试跑下载数据和题目镜像成功，但 LiteLLM 在模型调用前报告缺少 `mcp`；已停止该次运行并补装依赖，不作为模型失败成绩。
- Windows Hugging Face 缓存不支持当前权限下的符号链接，退化为普通文件缓存；缓存仍位于 E 盘，可能多占空间，不影响正常下载。
- 官方评测器在 Windows 默认写入 CRLF，导致 Linux 中脚本及补丁执行异常。增加 `scripts/Evaluate-Run.py`，仅在当前进程将文件写入默认换行设为 LF；不改评分逻辑。使用新 run ID 重新评测后，该题 `resolved=true`，2 个 FAIL_TO_PASS 与 13 个 PASS_TO_PASS 测试通过。首次无效的“未解决”结果不计入成绩。

## 300题运行中的问题

事故1：containerd并发拉取共享镜像层时出现锁等待。恢复前已保存16题轨迹和预测；停止等待中的pull和runner，重启本项目Docker，改串行镜像预取并断点恢复。已完成题目0题重生成，Agent源码未改。原始日志：runs/baseline300-20261106-202430/batches/batch-001/generation-before-layer-lock.log；变更前后runner在同run的runner-snapshot/。

事故2：batch-006单个镜像pull卡住。当时已有60题轨迹，无模型调用在途；仅停止卡住的pull客户端，按已完成批次恢复，重试后镜像可用。后续增加下载超时；当前统一策略为每次3600秒、最多3次尝试，历史曾使用不同设置，以orchestration-changes.json及runner-snapshot为准。

复现时不要并发pull共享层，不要执行docker system prune；卡住先看该run的infrastructure-incidents.json、orchestration-changes.json和下载日志，确认是大层缓慢下载还是锁等待，再决定是否恢复。评测脚本CRLF也曾导致无效失败：始终使用Evaluate-Run.py产生LF脚本，原始无效记录保留，不能计作模型成绩。

Linux验收以《Linux验收清单》为准。

## 本次验证结果

有效试跑目录：`<解压目录>\runs\pilot-20261106-194250`。

实例：`astropy__astropy-12907`；9 次模型调用；输入 44,572 token，输出 1,322 token；估算费用 $0.014958；官方评测解决 1/1 题。该单题结果仅验证管线，不能代表 SWE-bench Lite 全集解决率。

正式交接说明在项目的 `README-交接.md`。交接包包含固定 commit 的源码、相对路径配置、Windows/Linux 安装脚本及有效试跑证据，排除密钥、虚拟环境和 Docker 磁盘。

## 10题基线结果

用户选择先跑10题，每题最多100步、估算费用上限0.5美元。运行目录为 `<解压目录>\runs\baseline10-20261106-195407`。

官方评测解决7/10题（70%），3题未解决；没有评测错误、环境失败或空补丁。201次模型查询，共记录输入2,072,911 token、输出34,100 token，估算总费用$0.662793，生成及评测耗时约18.5分钟。所有题目的补丁均成功应用；未解决题目各有1个目标测试失败，回归测试没有新增失败。

样本在生成前固定为Lite test原始顺序前10题（6道Astropy、4道Django）；不能把70%当成完整数据集解决率。完整报告、固定数据、有效配置、镜像摘要、10份轨迹和逐题官方测试证据已加入交接包。

## 官方参考

- [mini-SWE-agent 安装](https://mini-swe-agent.com/latest/quickstart/)
- [mini-SWE-agent 的 SWE-bench 使用说明](https://mini-swe-agent.com/latest/usage/swebench/)
- [Docker Desktop Windows 安装及数据目录参数](https://docs.docker.com/desktop/setup/install/windows-install/)
- [DeepSeek 模型版本与价格](https://api-docs.deepseek.com/quick_start/pricing/)

## 完整300题结果

2026-11-07完成：188/300题解决，62.67%；记录估算费用37.269244美元，非实际账单。300份轨迹、274份逐题官方报告及26份限额退出记录已保存。实际补跑于11月6日20:24开始、11月7日03:53结束，约7.47小时，另复用前10题同配置结果。3道Requests题的回归失败含网络相关线索，尚未通过参考补丁对照确认原因，详见全量报告与quality-audit.json。

异常结果以300题报告「回归失败复核说明」为准：Requests官方0/6；7题仅回归失败，其中3题含网络线索。

## Linux解释器、可移植结果与重试约定

Linux引导解释器明确为Python 3.12.x（默认python3.12，可用PYTHON_BIN指定），运行解释器固定为项目.venv/bin/python，由AGENT_PYTHON提供。操作命令见README。跨平台分析使用portable-results.json；旧日志、轨迹及manifest中的原机路径仅作历史证据。未来运行的重试次数集中在config/retry-policy.json，attempt包含首次请求，重试数=attempt-1；不补造历史逐次日志。详细字段和记录方式见《跨平台路径与重试约定》。

