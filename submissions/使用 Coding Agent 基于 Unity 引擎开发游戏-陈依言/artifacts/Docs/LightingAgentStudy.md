# 农场光影的 Vibe 与 Spec 实验

## 首版表现

Vibe 首版保留太阳方向。木屋和角色略暖，背光面有冷天光，树下和棚边的阴影稍深。晴天的投影覆盖从原版的 9.12% 增到 9.51%，对缺少光影层次的改善有限。Spec 首版把太阳压到 35°，强阴影和较长的影子符合参数要求。此时光线接近镜头的水平朝向，小屋、棚架和树挡住了身后的影子，镜头里可辨认的投影占画面的 4.54%。

| 同机位晴天的芽湾绘本 | 原版 | Vibe 首版 | Spec 首版 |
| --- | ---: | ---: | ---: |
| 太阳俯仰 | 47° | 47° | 35° |
| 光线偏航 | −41° | −41° | −20° |
| Unity 方向光阴影强度 | 0.630 | 0.706 | 0.890 |
| 可辨认的投影像素 | 131,287 | 136,923 | 65,338 |

每次截图都用同一台游戏相机再渲染一次，并只关闭方向光的实时投影。两帧中变暗至少 8/255 的像素计入投影。这个数量同时受投影落点、遮挡和明暗强度影响，可以和窗沿、木栅栏、田垄的投影一起看。[首版帧统计](Measurements/LightingFirstPass-frames.csv) · [Unity 的光源阴影强度](https://docs.unity3d.com/6000.0/Documentation/ScriptReference/Light-shadowStrength.html)

![原版、Vibe 首版、Spec 首版在同机位晴天和雨天的截图](Images/LightingAgentFirstPass.jpg)

## 雨天重复衰减

进入雨天时，项目已经把绘本的方向光强度从 1.08 降到 0.7776，把阴影从 0.63 降到 0.2898。Spec 首版在这个结果上再次乘同一组雨天系数，主光降到 0.5599，阴影降到 0.1333。数值符合规格写的雨天上限，却重复执行了天气规则。截图里木屋和田间整体更暗。Vibe 的雨天改动较轻，逐像素亮度差均未达 8/255。

最终斜照沿用已经过天气处理的主光和云影，只给阴影设上限，再微调肤色补光、冷暖和雾。晴天与雨天都从当前画风重新计算，多次切换能恢复同样的光照参数。[画风与天气的合成入口](../Assets/_Game/Scripts/HarborSceneLooks.cs) · [雨天处理](../Assets/_Game/Experiments/Lighting/Spec/SpecHarborLight.cs)

## 校准后的斜照

按游戏相机重新选了 66° 的光线偏航。光从屏幕左侧进入，屋檐影子落到门口台阶，树影横过草地，农夫和作物的短影能标出它们在田垄里的位置。晴天绘本可辨认的投影由原版的 13.1 万像素增到 **39.9 万**。雨天主光与原版一致，浅水和湿泥仍是路面的主要变化。海岸日光把雾起点从 15.4 米推到 19.6 米，田间和摊位保留更多局部对比，远处仍有空气透视。[重测帧统计](Measurements/LightingTuned-frames.csv)

![原版、Vibe 暖光、校准后的 Spec 斜照对照，含芽湾绘本和海岸日光](Images/LightingAgentOutcome.jpg)

玩家在「画风」里的「光影」一行点按，即可在「原版」「暖光」「斜照」之间循环。首次默认使用斜照，普通农场会记住上次的选择。画风预设可独立切换。

## 当前版本的两分钟实机对照

两档分别从春末的同一农场开始，均在 **120.01 秒**完成采收、做汤、成交、播种和浇水，带着 13 枚进入夏雨。两边的新芽均出现、水洼均产生脚步涟漪，切回芽湾绘本后仍保持各自的光影模式。验收分别记录春末晴天、夏雨海岸日光和夏雨芽湾绘本三个时点的主光参数。[暖光实机日志](../Logs/MarketMorning-vibe.log) · [斜照实机日志](../Logs/MarketMorning-spec.log)

![当前版本 Vibe 暖光与调校后 Spec 斜照的晴天及夏雨实机对照](Images/LightingReplay.jpg)

上排固定了机位、姿态和风相位。新版晴天的 Vibe 可见投影为 **9.6%**，Spec 斜照为 **27.9%**。门槛、小路和田垄能看出斜照的投影方向。下排取自各自两分钟路线的末段，此时湿田、路面水洼和新芽在两档都清楚可见。夏雨绘本的主光强度分别为 0.7893 和 0.7776，斜照沿用原版的雨天强度。跑动过程中的风雨相位各自推进，投影比例取自上排同帧试验。[本轮固定机位像素记录](Measurements/LightingReplay-frames.csv)

## 帧时

试玩版使用 Intel Iris Xe、D3D11、1600 × 900、渲染比例 1.00、2048 主光阴影图。每种天气跑三轮，每轮交换模式顺序，让每组各占一次首位、中位和末位。切换后预热 24 帧，再采样 64 帧，按引擎时间戳去重。表格采用三轮帧时中位数的中位数。

| 实测 GPU 帧时 | 原版 | Vibe 暖光 | Spec |
| --- | ---: | ---: | ---: |
| 首版晴天 | 9.01 ms | 9.81 ms | 10.16 ms |
| 首版雨天 | 10.16 ms | 10.71 ms | 10.92 ms |
| 调整后重测晴天 | 9.67 ms | 9.41 ms | 9.20 ms |
| 调整后重测雨天 | 9.58 ms | 10.08 ms | 9.09 ms |
| 当前场景晴天复测 | 11.08 ms | 10.91 ms | 10.87 ms |
| 当前场景雨天复测 | 10.28 ms | 11.45 ms | 10.55 ms |

当前晴天的两档 GPU 中位帧时相差 0.04 ms。雨天三轮中位值的范围分别为 11.38–11.58 ms 和 10.02–11.72 ms，最慢的一轮来自斜照。跨轮次和版本的排序会变，帧时作为本机参考。两种实现都复用主光、阴影图和着色流程。暖光增加了云影混合，斜照改变了阴影图里的投影位置。[首版逐轮记录](Measurements/LightingFirstPass-timings.csv) · [调校后逐轮记录](Measurements/LightingTuned-timings.csv) · [当前场景逐轮记录](Measurements/LightingReplay-timings.csv) · [Unity Frame Timing Manager](https://docs.unity3d.com/6000.0/Documentation/ScriptReference/FrameTimingManager.html)

## 两种委托方式

两位子智能体使用同型号的 GPT-6 Luna，从同一主工程基线 `0d5fccf` 出发。共同产品目标是「现在农场画面缺少光影层次。帮我把光影做得更有层次、更好看，保持清新的田园感觉。」两组都收到接入接口和各自目录。Spec 组另收到晴天侧光俯仰 33°–37°、相对偏航 15°–30°、阴影强度 0.85–0.92、软边与树冠色块、角色和作物可读性、雨天阴影上限 0.42，以及复用现有渲染流程的规格。

两份首版由主智能体接入同一游戏并验收，原始结果保存在本地提交 `5b7de83`。Vibe 作者从氛围入手，Spec 作者按角度、阴影和晴雨分组实现。这个案例中，首版的两个验收缺口分别是常用镜头里投影的落点，以及已有的雨天系数由谁计算。当前斜照由主智能体按实机结果调校，单独记录在 `f327933`。课题对比以两份首版为样本，调校结果用于说明实机评审带来的改动。[Vibe 实现](../Assets/_Game/Experiments/Lighting/Vibe/VibeHarborLight.cs) · [Spec 实现](../Assets/_Game/Experiments/Lighting/Spec/SpecHarborLight.cs)

## 复拍与回归

固定了镜头、人物姿态、作物、果树配置和风相位。两种天气取同一季的相邻日期，三个候选在同一 Unity 帧内渲染。三个实拍场景返回原版后均逐像素一致，光影菜单也通过了完整循环。晴雨和画风往返覆盖四种预设和三种光影，共 12 个组合。[实机验收代码](../Assets/_Game/Validation/HarborLightStudy.cs)

```powershell
./Tools/BuildWindows.ps1
$output = Join-Path $PWD 'Artifacts/LightingReplay'
foreach ($mode in 'Vibe','Spec') {
    ./Tools/TestMarketMorning.ps1 -Lighting $mode -Stills (Join-Path $output $mode) -StillNames 'Slice-Spring','Slice-HarvestAim','Slice-Summer','Slice-Storybook'
}
$stills = Join-Path $output 'fixed'
$log = Join-Path $PWD 'Logs/LightingReplay-Fixed.log'
& ./Builds/Windows/SproutHarbor.exe -harbor-slice -harbor-light-study -force-d3d11 -screen-width 1600 -screen-height 900 -screen-fullscreen 0 -harbor-stills $stills -logFile $log
```
