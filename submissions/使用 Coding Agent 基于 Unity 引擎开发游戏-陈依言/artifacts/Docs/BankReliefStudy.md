# 河岸坡面与浅水

SproutHarbor的旧河岸在草地尽头立起一圈灰色断面。之前用同一个世界 X 坐标渐变整片水，右边水面有浅色，其他岸边与弯口没有对应变化。这轮把岸壁重塑成一段湿坡，并用同一份岸坡几何决定水从浅到深的颜色。造景关注《动物森友会》把河道、道路和站人空间一起安排的方式，也沿用芽湾绘本的克制配色。成熟水材质按水深改变颜色和可见度，SproutHarbor把它简化成随河床深度过渡的色带。[任天堂岛屿造景](https://play.nintendo.com/news-tips/tips-tricks/animal-crossing-new-horizons-discover-tips/) · [《星布谷地》发行方画面](https://play.google.com/store/apps/details?id=com.HoYoverse.Planet) · [Epic 水体深度与吸收](https://dev.epicgames.com/documentation/unreal-engine/single-layer-water-shading-model-in-unreal-engine)

## 两种代理委托

两个独立子智能体使用同档模型，都交付一个按沿岸距离输出截面的可执行 Python 函数。两版比的是同一条水域的岸坡形状。场景、草坪边界、水位、时间、机位和水面着色相同。

| 项目 | Vibe | Spec |
| --- | --- | --- |
| 输入 | 做一圈温暖、被河水冲磨过的岸坡，从斜俯视游戏机位能看出凹凸。 | 规定六段截面、岸顶与水位、段与段之间的最小间距、外缘和深水交界，以及湿沙和苔缘的配色。 |
| 首版产出 | 用两种波形拉宽缓滩，在外缘才入水，湿砂过渡长度较大。 | 把草沿、湿砂和水下斜坡按高度组织，岸缘随距离缓慢开合。 |
| 合成调整 | 在很浅的末段后续接一个下沉面，让水深连续到深处。 | 实机复核后减轻草沿的深绿色和沙坡的橙色，并增加岸线在几米范围内的错落。 |

两种岸坡沿用同一草地和玩家行走面。装饰石头按截面的高度落位，能接到树木和角色的投影。首轮沿岸按约 0.28 米切分，按实机重新调整采样和碎石分布后，用 228 个采样点组织全岛的岸线。正式的 Spec 从首轮 10,554 个三角形减到 7,404 个。[自然语言版截面](../Tools/BankStudy/Vibe.py) · [详细规格版截面](../Tools/BankStudy/Spec.py) · [岸坡生成与导出](../Tools/model_bank_relief.py) · [可编辑的岸坡 Blender 文件](../ArtSource/ShoreBank.blend)

## 地形怎样给水着色

岸顶继续用同一个草地轮廓。从轮廓的每个采样点向水里放出几段斜面，逐点选择高度和颜色。Blender 在插值后的三角面上向下投射射线，读到真实河床的位置。把水面与河床的高度差编码到 384 × 384 的线性红通道纹理。水位、深度上限、世界坐标范围都来自同一份项目配置。[河岸与水位参数](../Assets/_Game/Resources/BankProfile.json) · [草地与岸坡的共同轮廓](../Tools/model_harbor.py)

```hlsl
float2 bedUV = (worldXZ - bankWorldMin) * inverseBankWorldSize;
float depth = SAMPLE_TEXTURE2D(depthMap, depthSampler, bedUV).r * maxDepth;
half shore = 1.0h - smoothstep(.025h, .91h, depth);
half3 baseColor = lerp(deepWater, shallowWater, shore);
```

水面按世界位置采样一次，晴雨和白天黑夜继续使用各自的水色。靠近水线出现断续的浅色笔触，越远越淡。岸景倒影和雨滴波纹继续合成到水面。项目读取了 Windows 包内的纹理格式和实机水深，导入明确使用红色通道读数。[Unity 单通道导入选项](https://docs.unity3d.com/6000.0/Documentation/ScriptReference/TextureImporterSingleChannelComponent.html) · [水面着色](../Assets/_Game/Shaders/HarborWater.shader) · [游戏中的岸坡切换](../Assets/_Game/Scripts/HarborBank.cs)

## 实机结果

![原有岸壁、Vibe 和 Spec 的 Windows 实机对照](Images/BankRelief.jpg)

同一机位看，Vibe 的沙坡更宽，适合有大片缓滩的河湾。Spec 把坡面收在岸顶与水之间，草地仍然有清楚的边缘，细浅滩沿弯口延伸到河心。正式版采用 Spec。验收逐个切换三种岸型，检查角色脚下的碰撞，在水面上读到浅滩、斜坡与深处的灰度依次为 112、180 和 254，确认水深贴图的方向和线性通道有效。[着色与行走检查](../Assets/_Game/Validation/HarborLightStudy.Bank.cs) · [实机取样](Measurements/BankRelief-frames.csv)

| 方案 | 岸坡三角形 | 晴天整帧 GPU 配对差 | 雨天整帧 GPU 配对差 |
| --- | ---: | ---: | ---: |
| 原有岸壁 | 3,512 | 基线 | 基线 |
| Vibe | 7,860 | −2.25 ms | −2.96 ms |
| Spec 正式版 | 7,404 | −2.45 ms | −2.86 ms |

设备为 Intel Iris Xe，D3D11，原生 1600 × 900。晴雨各六轮，每轮每种岸型取得 61 至 64 次有效 GPU 帧时，先减同轮的原有岸壁，再取跨轮中位数。旧岸壁模型由多个完整剖面组成，包含大片闭合面。两种新方案只画岸坡条带与岸边装饰，浅滩轮廓还会改变实际可见的水面面积。表里记录的是这个近岸机位的总耗时，几何、阴影、倒影和水面覆盖率都在其中。[完整 GPU 样本](Measurements/BankRelief-timings.csv)

```powershell
.\Tools\BuildWindows.ps1
.\Builds\Windows\SproutHarbor.exe -harbor-bank-study -force-d3d11 -screen-width 1600 -screen-height 900 -screen-fullscreen 0 -harbor-stills "Artifacts/BankStudy/Local" -logFile "Logs/BankStudy-Local.log"
```
