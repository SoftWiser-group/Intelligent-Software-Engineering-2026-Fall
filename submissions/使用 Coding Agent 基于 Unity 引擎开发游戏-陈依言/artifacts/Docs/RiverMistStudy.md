# 河岸薄雾

在SproutHarbor的「画风」里可开关「河岸薄雾」。去河边摊位看水纹和木桩，晴天的雾贴着岸线，雨天会向水面展开。树根和石岸进入雾里之后变浅，棚布和人物仍然清楚。打开时使用 Spec 的低分辨率版本。近河的雾和原有远景空气透视共用当前画风的地平线颜色。[场景画风](SceneLooks.md) · [场景材质](ShelterAndMaterials.md)

![河岸薄雾的关闭、Vibe、Spec 晴雨同机位对照](Images/RiverMist.jpg)

## 光在河面上经过了什么

跟随人物的正交相机中，所有像素的视线方向相同，但射线从画幅上的不同位置出发。先用投影矩阵的逆矩阵找出每个像素对应的世界位置，再算视线穿过两个雾区的范围。相机深度里的第一块不透明表面会截断这条线，棚布或近岸在雾前时，那里保持原来的着色。雾盒边缘逐渐变淡，越靠水面越密，天气控制整条河的晴雨密度。[河岸雾配置](../Assets/_Game/Resources/RiverMist.json) · [重建世界坐标与积分范围](../Assets/_Game/Shaders/Fog/HarborRiverMist.hlsl)

射线进入雾之后，沿雾区取八段，每段中点查一次密度和太阳阴影。`sigma` 是每米的消光量，乘上这一段的长度才能计算透过率。前一段已经衰减的光只按剩余的比例参与后一段。`sunVisibility` 来自主光的阴影贴图，背光的树岸附近仍然保留天光的柔和底色。[PBRT 的透过率公式](https://pbr-book.org/4ed/Volume_Scattering/Transmittance) · [实时体积光照课程](https://advances.realtimerendering.com/s2015/index.html) · [项目中的积分代码](../Assets/_Game/Shaders/Fog/Spec.hlsl)

```hlsl
float segmentTransmittance = exp(-sigma * segmentLength);
float segmentOpacity = 1.0 - segmentTransmittance;
direct += transmittance * segmentOpacity * sunVisibility;
transmittance *= segmentTransmittance;
```

朝太阳方向看过去时，雾中的直射散射稍强。环境色和主光分别乘上雾的覆盖量之后，再用预乘透明混合写回画面。这个 URP Render Graph pass 在不透明物体之后、透明雨滴之前执行。河面在本工程写入不透明深度，所以水面上方的雾参与叠加，雨丝保持在正确的阶段渲染。[Unity 的 Render Graph 渲染通道](https://docs.unity.com/en-us/engine/6000.3/manual/render-pipelines/universal-render-pipeline/customizing-urp/render-graph/write-render-pass) · [渲染顺序与数据依赖](../Assets/_Game/Scripts/HarborRiverMistFeature.cs)

## 两种委托收敛到相近的算法

两个子智能体用同一个轻量模型，在同一工程和共享接口上各自实现积分。共同目标是「给小河和远岸加一层贴水面的薄雾，近处作物和人物仍然清楚，晴天轻、雨天略厚」。Vibe 自行决定做法，Spec 另收到八段中点采样、透过率和读取主光阴影的约束。两组都选了八段指数消光。Vibe 将直射光乘以 `0.78`，在相同分辨率和雾设置下略暗。首轮源代码与原始记录在本地提交 `820e9f3`。[Vibe 积分](../Assets/_Game/Shaders/Fog/Vibe.hlsl) · [Spec 积分](../Assets/_Game/Shaders/Fog/Spec.hlsl) · [首轮画面数据](Measurements/RiverMistFirst-frames.csv) · [首轮帧时](Measurements/RiverMistFirst-timings.csv)

两份初稿的晴天雾都盖过了较多水色。实机评审后，把晴天的消光量从 `0.132` 降到 `0.059` 每米，河心侧的雾盒收窄，也降低了雨天密度和最高不透明度。晴天岸边的整帧平均亮度变化从 12.66 降到 3.59 个码值，雨天从 14.79 降到 6.64。相同材质仍可从水纹、木桩和棚布上读出来。

## 低分辨率积分和实机开销

正式版先在 **400 × 225** 积分，只取 **1600 × 900** 的十六分之一条主采样射线。一个低分辨率像素记录直射光权重、雾的不透明度和表面深度。回到全分辨率时，先确认当前像素的射线能到达雾，再挑四个相邻结果。深度越接近，邻居的权重越高。树叶、墙脚一类深度变化处找不到可信邻居时，就给那个像素补一次积分，避免雾漏到物体前面。低分辨率分支是接入阶段加入的，实验保留了全分辨率的 Spec 以比较同一种算法。[联合双边上采样论文](https://www.microsoft.com/en-us/research/wp-content/uploads/2007/08/FinalPaper_0185.pdf) · [采样和深度恢复](../Assets/_Game/Shaders/Fog/HarborRiverMist.hlsl)

Windows 试玩原生 **1600 × 900**，Intel Iris Xe、Direct3D 11。晴雨各四轮，每轮更换测量顺序，每组 62–64 个有效帧时。下表是各轮 GPU 中位帧时的中位数。四轮间有波动，雨天低分辨率版在同轮与关闭配对后，增量中位数为 **1.19 ms**，晴天为 **0.65 ms**。[逐轮 GPU 计时](Measurements/RiverMist-timings.csv)

| 模式 | 晴天 GPU 中位帧时 | 雨天 GPU 中位帧时 |
| --- | ---: | ---: |
| 关闭 | 8.75 ms | 8.53 ms |
| Vibe 全分辨率 | 10.31 ms | 11.78 ms |
| Spec 全分辨率 | 11.98 ms | 10.54 ms |
| Spec 低分辨率积分 | 8.96 ms | 9.77 ms |

同机位还比较了合成前后的实际像素。雨天河岸的 Spec 低分辨率版与全分辨率版，整帧平均亮度只差 **0.0062/255**。农舍门前和开后再关的对照均为 **0 像素变化**。正交相机沿视线后退四米，雾本身的平均亮度漂移为 **0.0007/255**。加一个只投影的遮挡体，启用主光阴影后有 96,285 个像素比绕过阴影时至少暗 2 个亮度码值。实际界面通过鼠标点击检查过开关。[逐帧像素测量](Measurements/RiverMist-frames.csv) · [实机验收脚本](../Assets/_Game/Validation/HarborLightStudy.RiverMist.cs)

```powershell
.\Tools\BuildWindows.ps1
.\Builds\Windows\SproutHarbor.exe -harbor-mist-study -force-d3d11 -screen-width 1600 -screen-height 900 -screen-fullscreen 0 -harbor-stills "Artifacts/RiverMist/Local" -logFile "Logs/RiverMist-Local.log"
```

直接试玩也可用 `-harbor-river-mist off`、`vibe` 或 `spec` 指定启动时的模式。
