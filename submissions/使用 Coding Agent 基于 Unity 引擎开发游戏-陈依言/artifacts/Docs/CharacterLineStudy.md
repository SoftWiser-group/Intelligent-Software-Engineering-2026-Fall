# 角色边缘的 Vibe 与 Spec 实验

## 从《星布谷地》的实机读形

发行方商店的种田近景里，栗色发梢、奶白外套和深棕袖口都能看到细线。不同材质的边缘颜色接近本色的深一档，角色和右边的暖色泥地能分开。建造全景更多靠屋瓦、台阶、树根旁的落地影，以及树冠叠起来的大色块。夜景则把亮边集中到星船、发梢和月牙附近。SproutHarbor选择让线色带一点物体原色，受光侧更轻，保留原有草地、河面和环境光影。这里比较的是画面里可见的结果。[发行方商店实机图，第 2、3、5 张](https://play.google.com/store/apps/details?id=com.HoYoverse.Planet) · [公测预告](https://www.youtube.com/watch?v=ypg1DfW5gOI)

SproutHarbor现有农夫和阿芦体型小，俯视时最容易和草地、摊位木板融在一起。两套方案共用同一块农场、两种天气和原角色动作。选择反壳作为实现依据来自 Arc System Works 的 GDC 讲义和 Unity Toon Shader 的源代码。SproutHarbor沿用自己的角色几何、材质和调色。[技术依据与复验指标](CharacterLineResearch.md) · [Arc System Works GDC 原讲义](https://www.ggxrd.com/Motomura_Junya_GuiltyGearXrd.pdf#page=24) · [Unity Toon Shader 的 URP 外轮廓源码](https://github.com/Unity-Technologies/com.unity.toonshader/blob/master/com.unity.toonshader/Runtime/Shaders/URP/UniversalToonOutline.hlsl)

## 同题首稿

两位独立的 GPT-6 Luna 子智能体从 `479a3e1` 出发。共同的实现题是「给SproutHarbor里的农夫和阿芦做更有二次元插画感的角色轮廓。俯视游玩要更容易看清他们，拉近还要轻巧自然，方法你自己判断。」Spec 另外收到 1.2–1.7 像素线宽、按像素校正方向、顶点底色混合、深度与绘制时机、换帽及停止无效帧更新等条件。开发中发现阿芦的交货手臂是蒙皮网格，两组同时将接入接口扩展为普通和蒙皮 Renderer。

| 观察项 | Vibe 首稿 | Spec 首稿 |
| --- | --- | --- |
| 技术选择 | 用原网格生成深紫色反壳，目标 1.35 像素 | 用扩过边界框的网格副本生成暖色轮廓，目标 1.45 像素 |
| Windows 构建 | 成功 | 成功 |
| 同帧开关结果 | 六个机位的可见像素变化均为零 | 农场全景 59 像素，阿芦晴雨两个近景各 221 像素。农夫近景为零 |
| 代码审阅 | 每帧读取材质数组来比较槽数，源网格未变时仍执行 | 每帧用原网格与其副本作引用比较，静态网格会反复销毁和创建副本 |

首轮阿芦近景的变化集中在交货手臂外侧。Vibe 的材质排在普通不透明角色前，Spec 把轮廓排到了透明阶段。后续接入把两组的轮廓移到同一个明确的 URP 通道，再复拍比较轮廓本身。首稿帧时记录可复算，首轮两组的有效画面覆盖差很多，因此这组数字只用于核对首轮现象。[首稿像素统计](Measurements/CharacterLinesFirst-frames.csv) · [首稿逐轮帧时](Measurements/CharacterLinesFirst-timings.csv) · 两份首稿源码均收录在本地提交 `9a68eb1`。

## 阿芦的晴帽与雨帽

同一个雨天近景暴露了帽沿穿插。原模型把棕色晴帽和头部放在同一张网格，戴雨帽时原帽沿仍突出一截。用 Blender 5.1.2 的 MCP 检查并导出主工程的阿芦模型，将 288 个帽子面拆到独立对象，1998 个头部面保留。拆分前这两部分共 2286 个面。身体网格、交货手臂、骨架矩阵和顶点色均通过导出前核对。晴雨切换实际换帽，两顶帽子各自参与对应天气的着色。[Blender 可编辑源](../ArtSource/HarborWorkshop.blend) · [帽子建模与导出](../Tools/model_aru_detail.py)

![同一机位下阿芦换雨帽前后的帽沿](Images/AruHatSwap.jpg)

## 接入游戏后的两种线色

![SproutHarbor Windows 实机，同一机位对照关闭描边、Vibe 和 Spec](Images/CharacterLines.jpg)

中间的 Vibe 接近一笔偏紫的墨线。右侧的 Spec 把帽子、毛色和围裙的顶点色分别混进线里，受光侧还会减轻线条。SproutHarbor默认使用 Spec，画风菜单里可以开关，游戏会记住这一选择。这次默认值取决于阿芦在摊位木栏前的雨天近景和远景读形。用 Vibe 启动仍能保留整条更醒目的紫线。

最终版本的两种线色共用一条 URP Render Graph 光栅通道。场景先完成不透明物和天空的绘制，描边再直接读取现有深度，最后才画雨滴等透明物。通道从原 Renderer 绘制普通和蒙皮网格，原骨骼姿态会随这次绘制保留。只提交已注册、启用且进入相机视锥的角色部件。关闭时跳过整条描边通道。[URP 绘制通道](../Assets/_Game/Scripts/HarborCharacterLineFeature.cs) · [着色器](../Assets/_Game/Resources/HarborArt/CharacterLine.shader)

原理可以从下列两行看出来。先将顶点沿法线的微小位移投影到屏幕，得到外扩的方向，再把屏幕像素换成裁剪空间的偏移。保留扩张网格的背面，让已经写入深度的角色本体挡住内部，原模型外缘便留下轮廓。相同的帽子和脸在拉远时线宽仍按输出像素校正。

```hlsl
float2 projected = (derivative.xy * clip.w - clip.xy * derivative.w) * raster;
clip.xy += direction * (2.0 * width / raster) * clip.w;
```

`projected` 在像素坐标中归一化得到 `direction`。Spec 在 900 像素高的画面中使用 1.38 像素名义宽度，并随受光程度略减宽度和透明度。遮挡判断用 `ZTest LEqual`，轮廓用 `ZWrite Off` 保留原有深度缓冲。

## 复验与帧时

同机位、同帧姿态测了七处，包括农场远景、农夫晴雨近景、阿芦晴雨和 43° 转身、牧场栏杆。用任一 RGB 通道相差至少 4 个 8 位码值作为像素变化的阈值。下表只计角色外缘四像素范围内的变化。角色内部的耳朵、口鼻和围裙等网格交叠处也有变化，原始表单列计数。

| 机位 | Vibe 外缘像素 | Spec 外缘像素 |
| --- | ---: | ---: |
| 农场晴日远景 | 1126 | 1131 |
| 农夫晴日近景 | 2459 | 2477 |
| 农夫雨天近景 | 2458 | 2470 |
| 阿芦雨天近景 | 2326 | 2331 |
| 阿芦雨天转身 | 2234 | 2231 |
| 阿芦晴日近景 | 2264 | 2281 |
| 牧场栏杆 | 2051 | 2058 |

七个机位的角色范围外误线均为 0。阿芦被深度测试挡板完全遮住时，两种线色都通过遮挡检查。点击画风菜单能实际切换渲染。转身机位重复取样有 11 个像素的低值波动，关回描边后有 19 个像素的低值波动，其中超过上述阈值的像素为 0。其余六个机位关回后的原始像素完全一致。[逐机位统计](Measurements/CharacterLines-frames.csv)

栗桥加入场景后，摊棚后方的角色会同时进入阿芦的近景。新的复验用同一相机额外记录角色网格的投影，确认贴着遮挡边缘的线还在原模型投影边界附近。阿芦雨天机位的两种线色各有 7 个这样的像素。其余背景区域的异常变化为 0，完整挡板盖住角色时也仍为 0。[像素验收代码](../Assets/_Game/Validation/HarborLightStudy.CharacterLines.cs)

性能数据来自 Intel Iris Xe Graphics、Direct3D 11、Unity 6000.6.6f1、1600×900、渲染比例 1、MSAA 1×。晴天和下雨各跑六轮，以正序和反序轮换三种模式。每种模式每轮在 24 帧预热后采 64 帧，关闭组个别轮次有 62 或 63 个有效帧。下表先按同天气、同轮次用开启减去关闭，再取各轮差值的中位数。关闭时的 GPU 帧时中位数约为 7.16 ms。

| 天气 | Vibe GPU 增量 | Spec GPU 增量 |
| --- | ---: | ---: |
| 晴天 | −0.026 ms | +0.030 ms |
| 下雨 | +0.081 ms | +0.068 ms |
| 合计 | +0.047 ms | +0.059 ms |

晴天单轮差值的波动大于两套线色的中位数差。两者的具体耗时排序需要更多设备和场景的测量，当前默认值按实机观感选定。农场回归和 120 秒试玩流程也通过，跑到了雨天播种和领取第一枚鸡蛋。[逐轮帧时](Measurements/CharacterLines-timings.csv)

这次实验分别保存了子智能体的初稿和主智能体根据实机调校后的版本。初稿对比暴露出绘制时机、模型结构和每帧开销的问题，单看成功构建会漏掉这些差异。成品对比用于选线色，两边共用同一套接入代码。帽沿修复来自实机近景发现的具体穿插，属于模型制作决定。

## 实机复现

在主项目运行 `Tools/BuildWindows.ps1` 构建当前试玩版。右上角「画风」里的「角色描边」可以随时开关。以下 PowerShell 命令分别进入 Vibe 试玩和生成完整对照数据。

```powershell
.\Builds\Windows\SproutHarbor.exe -harbor-character-lines vibe -harbor-slice

$stills = Join-Path $PWD 'Artifacts/CharacterLines/Recheck'
$log = Join-Path $PWD 'Logs/CharacterLines-Recheck.log'
.\Builds\Windows\SproutHarbor.exe -harbor-character-line-study -force-d3d11 -screen-width 1600 -screen-height 900 -screen-fullscreen 0 -harbor-stills $stills -logFile $log
```
