# 代码与运行配置

下列路径均相对于 `code/`。安装依赖及 retrying 复评分的命令见[项目说明](../README.md)。

## 文件索引

| 位置 | 用途 |
| --- | --- |
| [pilot/workflow.py](pilot/workflow.py) | A/B 指令、六阶段流程和角色交接 |
| [pilot/runtime.py](pilot/runtime.py)、[pilot/gateway.py](pilot/gateway.py) | 沙箱、预算、模型请求计量和网关重试 |
| [pilot/acceptance.py](pilot/acceptance.py)、[pilot/audit_acceptance.py](pilot/audit_acceptance.py) | 内部验收及参考实现交叉验证 |
| [batch/score.py](batch/score.py)、[batch/record_cases.py](batch/record_cases.py) | 外部测试评分和逐用例记录 |
| [batch/regrade_interrupted.py](batch/regrade_interrupted.py) | 中断用例的复评 |
| [batch/supervise.py](batch/supervise.py) | 多模型批次运行 |
| [batch/tasks.json](batch/tasks.json)、[batch/calibration.json](batch/calibration.json) | 题目、难度、题面指纹、评分分母和参考校准 |
| [.batch-inputs/experiment/](.batch-inputs/experiment/) | 六题题面、参考代码、测试及许可证 |
| [experiment/](experiment/) | jsonlines 开发试验输入 |
| [pilot/results/](pilot/results/) | jsonlines 生成代码、验收文件和开发记录 |
| [summarize_results.py](summarize_results.py) | 复算 PPT 统计结果 |
| [audit_results.py](audit_results.py) | 核对评分、用例 ID、题面指纹和配对范围 |

## 统计核对

在本目录运行：

```sh
python3 summarize_results.py
python3 audit_results.py
```

两个脚本均使用 Python 标准库。前者将 PPT 汇总表写入 `../artifacts/recomputed/`；后者核对 80 份评分，将结果写入该目录下的 `audit/`。

## jsonlines 复评

jsonlines 使用独立评分环境。按项目说明安装控制环境 `.venv` 后，在本目录执行：

```sh
uv venv --python 3.10.18 .grade-env
uv pip install --python .grade-env/bin/python -r pilot/grade-requirements.txt
mkdir -p ../artifacts/regraded
cp -R pilot/results/jsonlines ../artifacts/regraded/jsonlines
.venv/bin/python pilot/grade.py ../artifacts/regraded/jsonlines A B
.venv/bin/python pilot/audit_acceptance.py ../artifacts/regraded/jsonlines
```

程序将新评分写入工作区副本。历史外部测试结果为参考实现 27/27，A/B 均为 23/27。B 的最终内部验收为 16/16，而同一套验收测试在参考实现上通过 14/16。具体过程见[试验报告](pilot/RESULTS.md)。

## 重新生成

重新生成需要 macOS 沙箱、DSH 控制与评分环境，以及兼容的模型网关。在当前 shell 中设置 `SSE_API_KEY`，并按服务配置 `SSE_BASE_URL` 和 `SSE_MODEL`，然后执行：

```sh
.venv/bin/python pilot/workflow.py A pilot/results/repeat-01/A
.venv/bin/python pilot/workflow.py B pilot/results/repeat-01/B
.venv/bin/python pilot/grade.py pilot/results/repeat-01 A B
```

API 密钥通过环境变量传入。网关调用会产生费用，模型与服务版本也会影响生成结果。

历史 jsonlines 试验的上限为 48,000 个输出 token、60 次请求；当前批次源码的上限为 2,000,000 个输出 token、1,000 次请求。因此，使用当前生成器时应按当前预算解释结果。批量参数与模型路由见 [batch/README.md](batch/README.md)。

## 本次代码调整

`pilot/runtime.py` 使用 `ensure_ascii=False` 序列化沙箱路径，支持中文项目目录；`batch/score.py` 的任务映射与六题配置一致；`batch/supervise.py` 根据任务数量计算进度分母。修改记录见 [SOURCE.json](../artifacts/SOURCE.json)。
