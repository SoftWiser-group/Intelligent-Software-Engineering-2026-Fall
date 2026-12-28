# 草丛的轮廓与风

## 乡间小径与河岸

首轮草丛验证了叶片弯曲和风动。游玩镜头拉开后，稀疏的草点之间容易看见大片同色地面。这次沿路肩布置短草，林下用偏冷的宽叶连接树根和灌木，岸石间留高一些的莎草。薄叶受逆光时会透亮，叶片和地表底色继续随季节与晴雨变化。种植带给道路留出连续的边线，鱼点站位和摊位前的石阶都留有空地。

![晴天农舍与雨天河岸的 Windows 同机位对照](Images/MeadowLayout.jpg)

每片种植区指定位置、两个半径、朝向和叶片类型。类型控制叶宽、弯曲、风动幅度、叶根到叶尖的色彩，以及对应的地表底色。Unity 用同一份配置生成植被。Blender 按配置把青灰的湿岸底色、暖一点的路肩和冷色林下过渡烘进地表顶点色。同一处改位置后，重导地面时底色随草带一起移动。库洛的公开访谈同样将美术绘制的底色渐变和实时光照作为相互配合的工序。 [种植数据](../Assets/_Game/Resources/MeadowGrass.json) · [地表烘焙](../Tools/paint_farm_ground.py) · [《鸣潮》制作访谈](https://www.unrealengine.com/developer-interviews/exploring-the-post-apocalyptic-charm-of-asg-open-worlds-in-wuthering-waves)

~~~python
# 在每个地表顶点，把附近种植区的底色贡献累加。
weight = exp(-1.64 * (u*u + v*v))
# 叠加处的着色有上限，避免重叠草丛下出现生硬的深斑。
strength = .54 * (1 - exp(-density))
~~~

默认植被从 3 张网格、18,340 个三角形增加到 5 张网格、56,560 个三角形。五个区域共用一个材质，沿用原有风动、投影和季节色。现有「草丛」开关控制活动叶片，地表底色作为场景本身的绘制保留。两列取 Windows 原生 1600 × 900 实机帧，每组相机、昼夜时刻和天气固定。在最终地表上单独比较植被开销，Intel Iris Xe / D3D11 的同轮 GPU 帧时差中位数为晴天 **+0.12 ms**、雨天 **+0.91 ms**。每种天气四对，各档 63–64 个有效帧。晴天样本波动超过测得的差值，雨天也以本机数据为准。 [逐轮计时](Measurements/MeadowLayout-timings.csv)

本地复验在原有测试参数后加 `-harbor-meadow-layout`。用原工作台重烘地表时，先让 Blender 打开 `ArtSource/HarborWorkshop.blend`，再运行 `Tools/model_harbor.py -- --only Meadow`。

## 首轮草叶实验

SproutHarbor的院路旁、田边和河岸现在有成簇的小草。可以在「画风 → 草丛」切换。下面用相同机位看晴天田边和雨天河岸，三列共用画风、天气与草地底色。

![SproutHarbor草丛原版、Vibe 和 Spec 的 Windows 实机对照](Images/MeadowGrass.jpg)

## 从一丛草到一张网格

美术在配置里给每片草丛指定中心、两向半径、基础高度和簇数。每簇随机生出几片朝向不同的叶子，整片分布使用固定种子。靠里面的叶子较高，边缘草叶更矮、更疏。院路的散布区沿可走边缘布置，田边的区域在可耕格外。正式配置把首轮的 1,422 片缩到 1,310 片，分在院路、田边、河岸三张网格。[布置数据](../Assets/_Game/Resources/MeadowGrass.json) · [网格生成](../Assets/_Game/Scripts/MeadowGrass/HarborMeadowGrass.cs)

每片草有五个截面。前四个截面各有左缘、折脊和右缘，最后收为一个叶尖。每片共 13 个顶点、14 个三角形。叶底深绿，向叶尖过渡到亮一点的青绿。法线略向上抬起，让俯视机位的相邻草片形成一致的受光面。颜色和叶片厚度都写在顶点里，跟着同一套季节和场景灯光走。制作时参考了《对马岛之魂》逐片处理草叶形状、外观和运动的分工。[Sucker Punch 的 GDC 草地分享](https://gdcvault.com/play/1027033/) · [SproutHarbor草叶材质](../Assets/_Game/Resources/HarborArt/MeadowGrassPaint.mat)

## 同一阵风怎样吹过一簇草

草丛网格切换模式时才生成并上传。同一模式再次打开会重新使用已生成的网格。每帧在顶点着色器读世界位置、当前风力和每片草的相位。叶根的弯曲权重为零，越到叶尖越容易偏移。整片区域有缓慢摆动，相邻叶片再用各自的相位错开颤动。颜色、深度、投影三个渲染通道共享相同的顶点变形。[Crytek 的植被风动与着色](https://developer.nvidia.com/gpugems/gpugems3/part-iii-rendering/chapter-16-vegetation-procedural-animation-and-shading-crysis) · [风动函数](../Assets/_Game/Shaders/BorderPlantWind.hlsl) · [共用渲染通道](../Assets/_Game/Shaders/HarborPaint.shader)

```csharp
// t 从叶根的 0 增至叶尖的 1。
wind.Add(new Vector2(blade.Phase, t * blade.Flex));
```

## 两种委托怎样改变草叶轮廓

两位子智能体使用同一个轻量模型，沿用相同的世界单位、草根、网格截面、色彩和风动。Vibe 收到自然语言目标，自行用了线性倾斜和临近叶尖的缓入曲线，草片从底部向侧面展开。Spec 另收到三次贝塞尔控制点和宽度约束，底部先竖起，中段变宽，尖端再向前弯。正式版选 Spec，让俯视机位还能读到一丛草的直立根部和垂下的梢尖。[Vibe 实现](../Assets/_Game/Scripts/MeadowGrass/MeadowBladeVibe.cs) · [Spec 实现](../Assets/_Game/Scripts/MeadowGrass/MeadowBladeSpec.cs)

Vibe 文件由子智能体直接写入。Spec 子智能体给出曲线代码，主会话带着 Harbor 主工程的原始授权完成保存审批。两组的运行对比以最终实机画面与帧时为准。

```csharp
float u = 1f - t;
Vector3 center = 3f * u * u * t * first
               + 3f * u * t * t * second
               + t * t * t * tip;
```

雨天河岸两种叶形在同一帧相差 **38,121 个像素**，变化指任一 RGB 通道至少差 4 个码值。同机位关回原版，变化为 **0 像素**。把相机放低并只拍草丛，两次风相改变了 **217,990 个像素**。叶根附近的三行采样带中，**1,211** 个可见草叶像素对应 **23** 个变化像素。回到原风相，画面也精确恢复。[逐帧差分](Measurements/MeadowGrass-frames.csv) · [实机验收代码](../Assets/_Game/Validation/HarborLightStudy.Meadow.cs)

## 原生分辨率测量

正式版共 17,030 个顶点和 18,340 个三角形。使用 Intel Iris Xe、Direct3D 11 在 **1600 × 900** 原生分辨率测量，每种天气六轮，每组 62–64 个有效帧。表内是每个模式的各轮 GPU 中位帧时的中位数。同轮配对的正式版增量中位数是晴天 **0.08 ms**、雨天 **0.14 ms**，各轮帧时区间有重叠。[逐轮计时](Measurements/MeadowGrass-timings.csv)

| 模式 | 晴天 GPU 帧时 | 雨天 GPU 帧时 |
| --- | ---: | ---: |
| 原版 | 14.23 ms | 14.24 ms |
| Vibe | 13.94 ms | 14.01 ms |
| Spec | 14.01 ms | 14.17 ms |

```powershell
.\Tools\BuildWindows.ps1
.\Builds\Windows\SproutHarbor.exe -harbor-meadow-study -force-d3d11 -screen-width 1600 -screen-height 900 -screen-fullscreen 0 -harbor-stills "Artifacts/MeadowGrass/Local" -logFile "Logs/MeadowGrass-Local.log"
```

试玩启动参数 `-harbor-meadow-grass` 可指定 `off`、`vibe`、`spec` 或默认的 `layered`。
