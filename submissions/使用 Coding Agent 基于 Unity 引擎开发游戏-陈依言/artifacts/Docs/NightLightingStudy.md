# SproutHarbor的夜间照明

上一版夜景把窗格染暖，门槛、地面和路过窗前的人物仍主要吃同一层冷色环境光。把同一农场拉到正常游玩镜头，可以看到这一点削弱了场景的空间感。夜景这轮把农舍和摊位做成两个亮区，用灯下的地面、木件和人物交代光源的位置。明暗的安排参考《星布谷地》官方实机里的夜景取景，具体着色采用 URP 的附加光源接口。[《星布谷地》官方商店图](https://play.google.com/store/apps/details?id=com.HoYoverse.Planet) · [URP 附加光源循环](https://docs.unity.com/en-us/engine/6000.3/manual/lighting-overview/lighting/custom-lighting/use-built-in-shader-methods-additional-lights-fplus)

灯罩和窗格边缘的后续改进记录在[夜间辉光实验](NightGlowStudy.md)。

## 灯笼为什么既会亮又会照人

Blender 中给磨砂玻璃与铜框分别涂了标记色。模型导入后，材质用色表找到玻璃面，夜间才把它们推到暖白。灯罩下方放一盏聚光灯，朝玩家会走过的地方。灯锥、范围和强度写在配置里。再摆一盏同类灯时，可以复用模型与逻辑，只调位置和照射方向。[灯笼源场景](../ArtSource/HarborLantern.blend) · [灯位和灯锥](../Assets/_Game/Resources/HarborNightLights.json) · [光源管理](../Assets/_Game/Scripts/HarborPracticalLighting.cs)

每个接收片元用世界坐标向 URP 请求附加光，得到光的方向、颜色、距离与角度衰减、投影遮挡比例。这样，石阶的顶面和竖面可以收到不同亮度，挡在灯与地面之间的物体也能挡掉光。把这路光加入主光和环境光的结果，再一起做空气透视，远处的亮物也有对应的远近关系。[着色器入口](../Assets/_Game/Shaders/HarborPaint.shader) · [URP 聚光灯](https://docs.unity3d.com/6000.0/Documentation/Manual/urp/light-component.html)

```hlsl
InputData inputData = (InputData)0;
inputData.positionWS = positionWS;
inputData.normalizedScreenSpaceUV = GetNormalizedScreenSpaceUV(positionCS);
uint lightCount = GetAdditionalLightsCount();

LIGHT_LOOP_BEGIN(lightCount)
    Light lamp = GetAdditionalLight(lightIndex, positionWS, half4(1, 1, 1, 1));
    // Use this lamp's shadow and distance attenuation when shading the receiver.
LIGHT_LOOP_END
```

## 两种代理方案

自然语言方案 Vibe 收到的目标是让夜里的灯光柔和、有暖意，人物和环境都能收到光。它把亮面往侧面包得更宽，再用一个可调的余弦幂高光。简单的材质也能有一些反光，面片转过水平边缘后仍会留下一定亮度。

详细规格方案 Spec 额外明确了直接照明只计向光面、两种材料高光行为不同、距离衰减有上限、遮挡依照实时阴影。它对直射漫反射做柔和的方向过渡。玻璃、金属、釉面才计算有上限的微表面高光，使用 GGX 法线分布和 Schlick 菲涅耳。灯的照度和可见性沿用 URP，近灯处再压一点衰减曲线，减轻亮度突然冲高。两份结果最终接在同一套 URP 光源、灯具位置、曝光和相机上。[两种着色实现](../Assets/_Game/Shaders/HarborPracticalLighting.hlsl) · [Filament 的微表面与光源衰减](https://google.github.io/filament/main/filament.html)

首轮 Windows 两盏灯各用 256 级别的附加阴影贴图。当前桌面档提高到 512，Unity 按光源影响范围的可见性安排阴影渲染。工程里的 Mobile URP 仍求灯光衰减，移动质量档关闭附加光阴影。天亮后停用两盏灯，夜里可在「画面风格 → 夜间灯光」开关。[桌面 URP 配置](../Assets/Settings/PC_RPAsset.asset) · [移动 URP 配置](../Assets/Settings/Mobile_RPAsset.asset)

## 实机对照与正式选择

![从农场全景、门阶和集市看关闭、Vibe 与 Spec 三种状态](Images/NightLighting.jpg)

同一行的三张图使用相同的灯位、模型、镜头、角色姿态和时钟。农舍的石阶亮在顶面，花箱与农夫的肩部也沾到暖光。摊位上 Vibe 能把暖色从种子盒带到竖直的木柜门，面向镜头的柜板更好读。Spec 在木柜的斜边上留下更窄的光，帽顶的正向高光也更集中。实机把灯锥从阿芦头顶转向货架后，晴天帽顶部的近峰值区域缩小。正式版选了更适合绘本画面的 Vibe，也保留 Spec 供复测。雨帽迎灯的部分仍比布帽亮，换材质和姿态仍值得逐项看。[正式默认设置](../Assets/_Game/Scripts/HarborGame.DayNight.cs) · [灯位参数](../Assets/_Game/Resources/HarborNightLights.json)

晴夜全景里，Vibe 让 49,118 个像素的显示亮度至少提高 4 个码值，Spec 是 35,476 个。验收另外在门廊灯锥中放一块只投影的物体，并暂时把月光投影强度设成 0。地面与物件上有 16,357 个像素的亮度因此下降至少 4 个码值，确认亮面确实会被遮挡。正午打开或关闭灯笼的画面在相同阈值下没有差异。[像素记录](Measurements/NightLighting-frames.csv) · [实机检验代码](../Assets/_Game/Validation/HarborLightStudy.Practicals.cs)

白天另外调了绘本预设的空气透视。默认光照会推远雾效的起点，首轮参数落在游玩镜头可见地面之外。调近起点后，正午在镜头上方的远景出现柔和过渡，门口的交互区和田地保留明暗。它沿用材质里已有的深度混色，同一帧切换前后有 137,676 个像素的一个或多个 RGB 通道变化至少 4 级。[绘本参数](../Assets/_Game/Resources/SceneLooks.json) · [空气透视函数](../Assets/_Game/Shaders/HarborSceneLook.hlsl)

## 帧时和实验记录

Intel Iris Xe，D3D11，原生 1600 × 900，无垂直同步。晴雨各六轮，轮换试验顺序，每个配置每轮取得 62 至 64 帧有效 GPU 数据。下表是整帧 GPU 中位时间，每轮减去同轮关闭灯笼的时间，再取六轮中位数。[逐轮测量](Measurements/NightLighting-timings.csv)

| 方案 | 晴夜相对关闭 | 雨夜相对关闭 |
| --- | ---: | ---: |
| Vibe | +1.92 ms | +0.90 ms |
| Spec | +1.92 ms | +1.95 ms |

两种方法用的是同一套灯具与遮挡。规格中的背光边界更容易写成验收条件，自然语言方案的包裹光在这个摆放和角色比例下更合画面。实际选型依赖人检查灯落在哪里、角色帽子是否发白、柜门与种子图案是否还清楚。报告中限定的是本场景两种实现的表现。

```powershell
.\Tools\BuildWindows.ps1
.\Builds\Windows\SproutHarbor.exe -harbor-night-light-study -force-d3d11 -screen-width 1600 -screen-height 900 -screen-fullscreen 0 -harbor-stills "Artifacts/NightLighting/Local" -logFile "Logs/NightLighting-Local.log"
```
