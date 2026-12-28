# SproutHarbor的场景分区调色

市集在晴天已有暖色阳光，但棚下的脸、柜体和背景草地都偏灰，远看容易糊在一起。这轮把处理放在相机的颜色阶段。芽湾绘本稍收阴影、保留暖色木屋，海岸日光在木柜、石板上留更冷的背光，并保留棚布、灯和果实上的暖色。

![农场、晴天市集、雨天市集和夜间农舍的同机位实机对照](Images/SceneColorGrade.jpg)

## 为什么从这一步入手

库洛在官方技术访谈中提到，为《鸣潮》建立了稳定的场景基础照明、独立的角色照明、手工底色渐变和颜色查找表。原神的璃月美术团队也把地形、植被和玩家进入地区时的光线放在一起设计。对SproutHarbor而言，现阶段最直接的差距是资产完成度和镜头里的明暗安排。粗糙的眼睛与发束应回到模型和固有色处理，市集的暖亮棚顶与冷色暗面则交给同一套相机调色。 [《鸣潮》制作访谈](https://www.unrealengine.com/developer-interviews/exploring-the-post-apocalyptic-charm-of-asg-open-worlds-in-wuthering-waves) · [《原神》璃月开发者日志](https://genshin.hoyoverse.com/en/news/detail/103681) · [农夫面部案例](FarmerFaceStudy.md)

## Unity 中的接法

把同一张图按亮度分成暗部、中间调和高光，各自乘不同的颜色，边界由软曲线过渡。URP 的 `ShadowsMidtonesHighlights` 在颜色查找表生成时合成这几段，主相机对完成光照、反射和透明物合成后的颜色应用查找表。河面的倒影随主相机输出一起调色。HUD 使用 Screen Space Overlay，在场景调色之后绘制。 [Unity 分区调色](https://docs.unity.com/en-us/engine/6000.6/manual/post-processing-and-full-screen-effects/urp/effect-list/shadows-midtones-highlights)

~~~csharp
tones.shadows.Override(settings.shadows);
tones.midtones.Override(settings.midtones);
tones.highlights.Override(settings.highlights);

var dayWeight = raining ? settings.rainWeight : 1f;
volume.weight = Mathf.Clamp01(
    settings.strength * Mathf.Lerp(dayWeight, settings.nightWeight, night));
~~~

画风从 `SceneLooks.json` 读取颜色与强度，雨天和夜晚逐步减弱调色。两个受调色的预设共享代码。主相机按需要启用 URP 后处理，调色和抗锯齿各自能启用相机流程。这里使用 URP 已有流程，保持现有角色与场景着色器。 [预设数据](../Assets/_Game/Resources/SceneLooks.json) · [相机代码](../Assets/_Game/Scripts/HarborColorGrade.cs)

## 如何验收

图中的 JPG 源帧是 1600 × 900。同一对照的灯光、相机、姿态和时间固定，只切换 Volume 调色。截图用 URP 标准相机渲染请求，让 Volume 和平时玩游戏时一样重新求值。成对截图期间关闭了会改变采样位置的 SSAO，测帧时恢复。切换到无分区调色的画风、独立控制抗锯齿以及雨夜减弱权重均通过实机校验。 [验收代码](../Assets/_Game/Validation/HarborLightStudy.Grade.cs)

晴天市集的暖亮棚布和背光柜体来自同一机位。在 8 位 JPG 上以旧画面亮度筛选同一批像素，棚布亮部中位数由 **214.1** 到 **214.6**，柜体暗部由 **98.4** 到 **88.4**。棚布取画面左上角起 X 760–1239、Y 10–239 且旧亮度至少 187 的像素。柜体取 X 775–1179、Y 480–624 且旧亮度 56–125 的像素。亮度按 0.21R + 0.72G + 0.07B 计算。

| 海岸日光，GPU 帧时 | 调色关中位数 | 调色开中位数 | 同轮差值中位数 |
| --- | ---: | ---: | ---: |
| 晴天 | 12.407 ms | 12.405 ms | +0.113 ms |
| 雨天 | 12.498 ms | 13.073 ms | −0.278 ms |

Intel Iris Xe / D3D11，原生 1600 × 900，SMAA 保持开启。晴雨各交替采六轮，每档 60–64 个有效帧。同轮差值有约 ±2 ms 的波动，帧时样本不足以归因到零点几毫秒的调色成本。 [原始测量](Measurements/SceneColorGrade-timings.csv)

在SproutHarbor主工程构建后，给 Windows 试玩传入 `-harbor-grade-study -force-d3d11 -screen-width 1600 -screen-height 900 -screen-fullscreen 0 -harbor-stills Artifacts/ColorGrade` 即可复测。