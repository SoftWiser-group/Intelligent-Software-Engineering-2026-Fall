# 天气首版对照的 Windows 验收

两个候选共用 WeatherProbe.cs 和 WeatherProbeBuild.cs。探针临时加入主工程的 Validation 与 Editor 目录，构建器将 Windows Player 写入运行者指定的临时位置。该流程在 Unity 6000.6.6f1、Direct3D 11 下实测，使用 Python 3 标准库。原型首版代码在本地 Git 的 codex/weather-brief-first 和 codex/weather-spec-first 分支，着色器修复版在 codex/weather-spec-shader-fix。

## 复现一次实验

从主线净工作区开始。先把本目录复制到临时目录，便可在三个历史分支运行同一测试。各轮使用新证据目录，临时玩家目录可复用。脚本会生成各自的新旧存档，然后在退出后清理测试存档及临时加入 Assets 的探针。保留下来的 CSV、JSON 和 JPG 可供复查。

```powershell
$project = (Get-Location).Path
$probe = Join-Path ([IO.Path]::GetTempPath()) ('HarborWeatherTools-' + [guid]::NewGuid().ToString('N'))
Copy-Item -LiteralPath ./Tools/WeatherComparison -Destination $probe -Recurse
$trial = Join-Path $project ('Artifacts/WeatherRepeat-' + [guid]::NewGuid().ToString('N'))
$player = Join-Path $trial 'temporary-player'
git switch codex/weather-brief-first
python -B "$probe/run_probe.py" $project "$trial/brief" $player
git switch codex/weather-spec-first
python -B "$probe/run_probe.py" $project "$trial/spec-first" $player
git switch codex/weather-spec-shader-fix
python -B "$probe/run_probe.py" $project "$trial/spec-fixed" $player
git switch main
python -B "$probe/summarize.py" "$trial/brief" "$trial/spec-fixed"
python -B "$probe/summarize.py" "$trial/brief/fresh" "$trial/spec-fixed/fresh"
```

每组先看 execution.txt 与构建日志中的 WEATHER_PROBE_BUILD。发布门槛是零错误。详细组首版会在此处退出；原实验额外运行过 Unity 留下的二进制来诊断故障，将诊断指标独立标注。对通过构建的版本还需查看以下证据。

- days.csv 有 22 天逐日记录，包括今日天气、前一天预报、土壤湿度、作物夜数和读档前后的状态。
- observations.json 的 status 表示采集是否完整；shippingRegression.status 单列真实收获、出货、睡眠到账和再次读档。各张 JPG 的实际尺寸见 shots。
- frames.csv 记录不锁帧时连续 48 个实际帧间隔，以及 Unity 返回的整帧 CPU 时长。在同一画风、天气、分辨率内看 P50 和 P95。
- 旧档放入 37 枚零钱、一株已有进度的萝卜和既有库存；真正的新游戏用 -weather-fresh。两个进程都在同一位置播下两株，其中一格手浇，另一格靠天气。

[实验报告](../../Docs/WeatherAgentExperiment.md)
