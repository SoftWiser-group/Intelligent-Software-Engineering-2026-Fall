# 《星布谷地》场景画风的两种实现

从《星布谷地》发行方的田园和种植画面里，可以看到奶油色受光面、能区分物件的冷暖阴影、草地和土路的独立色块，以及浅青水岸。栅栏、作物和树根即使身处暖色日光，也有清楚的接地影。SproutHarbor把这些画面目标用在自有农场上，照明、材质与天空颜色由本项目设置。[发行方商店场景与种植截图](https://play.google.com/store/apps/details?id=com.HoYoverse.Planet) · [官方发布预告](https://www.youtube.com/watch?v=7HyMwlxRcCg)

公测商店图补充了两个观察。种田特写里能看到与发色、布料接近的细线，建造全景主要靠台阶接地影、草层和木屋的明暗分开。SproutHarbor后来把这项观察用于农夫与阿芦的角色轮廓。[发行方公测商店图](https://play.google.com/store/apps/details?id=com.HoYoverse.Planet) · [角色轮廓的同题实验](CharacterLineStudy.md)

## 同题首版看见什么

![芽湾绘本、Vibe 星布晴野、Spec 星野晴牧的晴日、近景与夏雨同机位实机](Images/PlanetLookComparison.jpg)

| 可观察差异 | Vibe · 星布晴野 | Spec · 星野晴牧 |
| --- | --- | --- |
| 晴天全景 | 保留原太阳方位，草面有浅绿变化，河面更偏浅青。树下与灶台后的投影较轻。 | 太阳俯仰 50°、世界偏航 62°。门槛、摊位和树下的阴影横过玩家可见的地面。 |
| 田垄近景 | 帽下肤色和萝卜较容易读出，南瓜表面的明暗较平。 | 南瓜棱起伏、田垄深浅和脚下投影更清楚。帽下脸颊也随之变暗，面部近景会更吃光照方向。 |
| 夏雨 | 原有雨水、湿土、落脚水纹仍在。全景平均亮度为 148.36/255，比 Spec 亮约 3 个色阶。 | 雨后主光降到同样的 0.7776，湿路和花箱仍看得清。场景平均亮度 145.04/255，接近芽湾绘本的 144.92/255。 |
| 着色实现 | 沿用画风参数，额外在原来的不透明着色内按太阳可见度给受光面暖色、给背光面冷色。另开启已有的表面颗粒与角色填充。 | 仅用场景画风参数。增加间接光的冷暖区分，放宽二次元明暗过渡，用主光方向组织投影。 |

晴天全景中，关闭主光投影后亮度至少改变 8/255 的像素占比，绘本 **9.26%**、Vibe **8.71%**、Spec **21.97%**。近景分别为 **2.45%、1.97%、15.94%**。该数字表示投影在当前机位的覆盖程度。帽檐下同一块脸颊在 Vibe 和 Spec 图中的平均亮度为 **188 与 147/255**，两张图的嘴和眼睛仍能辨认。脸颊样本来自同尺寸 JPG 的 `[700,729) × [349,362)`，用 RGB 的 21%、72%、7% 加权。[画面数据](Measurements/PlanetLookFrames.csv)

Vibe 的调色在同帧关闭后，晴天全景有 **83.29%** 的像素至少一个 RGB 通道变化 2/255。这次开关只改变该片元函数，原画风的光色、草地颗粒和角色填充都保持原值。打开后原始像素逐一恢复。草地纹理和帽下肤色的总体差异也包含既有画风参数。[画风参数](../Assets/_Game/Resources/SceneLooks.json) · [Vibe 片元实现](../Assets/_Game/Shaders/PlanetVibe.hlsl) · [原始像素验收](../Assets/_Game/Validation/HarborLightStudy.Planet.cs)

## 运行成本

| 固定农场机位的 GPU 中位帧时 | 芽湾绘本 | Vibe | Spec |
| --- | ---: | ---: | ---: |
| 晴天 | 9.01 ms | 9.71 ms | 8.67 ms |
| 夏雨 | 8.99 ms | 9.46 ms | 8.70 ms |

Windows 使用 Intel Iris Xe、D3D11、1600 × 900、渲染比例 1.00、1× MSAA、2048 主光阴影图。每种天气的三轮交换三套画风的先后位置，每次预热 24 帧，再取 64 帧，以有效帧的中位数计。这里比较的是整套画风的实际帧时，Vibe 的表面颗粒、人物填光、水面反光和新调色一起启用。晴天三轮中，Vibe 的范围为 9.39–10.61 ms，Spec 为 8.59–9.72 ms。[逐轮记录](Measurements/PlanetLookTimings.csv)

选择两分钟演示的镜头时，可以让 Spec 的侧光先交代农田和屋脚，再以 Vibe 检查角色与作物在较软光线下的表现。仅调高阴影强度这一项不足以确定效果。太阳相对相机的方向、遮挡物以及投影落点共同决定它在画面里的可读性。

## 两分钟早市试玩

从同一个春末存档分别启动两套画风。Vibe 用时 **120.02 秒**，Spec 用时 **120.01 秒**。两边都拔了两颗萝卜、煮出一份清汤、交货领到 33 枚、用 24 枚买种并浇湿两格。夏日 01 的阵雨中，新播作物有一个湿夜，余额均为 13 枚。结尾都用画风菜单切回芽湾绘本，验证仍可选画风且过夜状态一致。[Vibe 实机日志](../Logs/PlanetStudy-planet-vibe.log) · [Spec 实机日志](../Logs/PlanetStudy-planet-spec.log)

普通农场的 1600 × 900 回归也通过。六套画风都能点击切换，新两套在晴雨转换后仍有有效雨丝。播种、浇水、旧档、过夜、收菜和出货均走了原有入口。[普通农场回归](../Logs/PlanetStudy-FarmRegression.log)

## 委托和复跑

两个 GPT-6 Luna 子智能体从同一主工程提交 `5f95bd4` 出发，各自在独立目录交付首版。共同目标是「参考《星布谷地》的官方白天画面，把SproutHarbor的户外做成那种清新、柔和、看起来很好玩的田园风格。做一套能切换的画风，你自己判断怎么实现。」两组都能配置同一套画风字段，也都能选择在原不透明绘制内加一段无额外纹理或绘制的片元计算。

Spec 额外收到主光俯仰 44°–56°、偏航 45°–80°、阴影强度 0.65–0.80、软边宽度 0.065–0.11、连续漫反射 0.25–0.60，以及草地掩码、角色和作物可读性、浅水亮度、晴雨恢复的约束。主任务接入作者交付的数值和着色函数，在共享验收代码中修正了计算 CSV 所需的命名空间引用。正式结果以作者首版画面为样本。这一对案例比的是两份实际交付，审美差异由同机位图和试玩观察呈现。

在游戏右上角「画风」里选择「星布晴野」或「星野晴牧」，场景立刻变化。要逐像素复核下方命令的截图，可以把同一菜单里的「光影」设为「原版」。固定机位验收先用界面射线检查两行按钮的命中，再执行点击回调。晴雨各自在同一 Unity 帧内切换画风，可以逐像素回到基准。

```powershell
./Tools/BuildWindows.ps1
$stills = Join-Path $PWD 'Artifacts/PlanetStudy/Frames'
$log = Join-Path $PWD 'Logs/PlanetLookStudy.log'
& ./Builds/Windows/SproutHarbor.exe -harbor-slice -harbor-planet-look-study -force-d3d11 -screen-width 1600 -screen-height 900 -screen-fullscreen 0 -harbor-stills $stills -logFile $log

foreach ($look in 'planet-vibe','planet-spec') {
    ./Tools/TestMarketMorning.ps1 -SceneLook $look -Lighting Original
}
```
