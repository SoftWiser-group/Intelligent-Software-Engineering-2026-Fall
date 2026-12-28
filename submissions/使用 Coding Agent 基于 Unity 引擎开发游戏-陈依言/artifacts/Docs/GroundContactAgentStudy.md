# SproutHarbor的场景光影与接地阴影

## 画面为什么显平

雨天下的鸡舍有木纹、瓦片和圆角，但相邻的栏脚、栏间草地和棚下背光都接近同一层颜色。原先「芽湾绘本」雨天的实时主光阴影强度是 0.290，屋面和木板的亮暗主要由自定义绘本 Shader 的日光与天空填充混合。这个 Shader 当时也没有读取桌面 URP 的屏幕空间环境遮蔽。给渲染器挂上 SSAO，和让具体着色器正确使用它，是两个环节。[画风与晴雨参数](../Assets/_Game/Scripts/HarborSceneLooks.cs) · [绘本 Shader](../Assets/_Game/Shaders/HarborPaint.shader) · [Unity 的 URP 环境遮蔽](https://docs.unity.com/en-us/engine/6000.0/manual/lighting-overview/lighting/shadows-in-urp/post-processing-ssao/ssao)

场景可以同时用三种明暗。太阳投影让屋檐和树影有明确方向。天空光填进背光一侧，给朝天的瓦面与冷一点的檐下木板分开色温。短距离环境遮蔽用来压暗脚座、裂缝和贴近的两块表面。《星布谷地》官方建造全景里，树根、石阶和门口阴影的位置也容易看清，这里以它的读形效果作为参考。[发行方实机图](https://play.google.com/store/apps/details?id=com.HoYoverse.Planet)

## 同题的独立首稿

两位 GPT-6 Luna 从本地基线 `c685263` 分别完成同一题。「让SproutHarbor的农舍、树和栏杆看起来更扎实地落在地面上，尤其在雨天全景里能看清哪里贴地。保留清爽的二次元绘本味，做法你自己判断。」两组共用场景、模型位置和足印数据，交付目录独立。Spec 额外收到形状、衰减、重叠方式、接收面、R8 容量及运行期开销的约束。

| 观察项 | Vibe 首稿 | Spec 首稿 |
| --- | --- | --- |
| 绘制方式 | 把椭圆和方印合到一张透明四边形网格，乘一个蓝灰色 | 从相同足印烘一张世界坐标 R8 纹理，地面材质读取 |
| 雨天鸡舍变化像素 | 72,202 | 99,589 |
| 隐藏地面后仍然变化的像素 | 71,996 | 0 |
| 截图问题 | 取 Meadow 包围盒的最高处当作平地，印迹比草地高，能压到栏杆中段 | 85×79 纹理适合大物件，小柱脚的羽化受低分辨率限制 |
| 接入问题 | 首稿可编译 | Unity 6.6 拒绝过时的 `GetInstanceID`，换回未写过的空纹理又触发了 `SetTexture` 的参数异常 |

像素统计使用同帧关闭原有静态贴地影的截图为参照，至少一个 RGB 通道相差 4 个 8 位码值才计入。同一帧隐藏 Meadow 的对照检验了阴影是不是依附地表。主智能体只先处理了 Spec 的版本兼容和空纹理恢复，随后采集首轮画面再调校。两份实现留在本地提交 `02d7e8a`。报告里的最终参数和首稿数据分别保存。[首稿逐机位结果](Measurements/GroundContactFirst-frames.csv) · [首稿逐轮帧时](Measurements/GroundContactFirst-timings.csv)

![同一机位的原版、Vibe 首稿和 Spec 首稿](Images/GroundContactStudy.jpg)

## 从远景看受光，从近处看接地

晴天保留斜照，让暖色光扫过瓦面、土路和草梢。背光处的天空填充降低红、绿两色的增益，保留更多冷色。默认绘本的雨天主光调到 53° 俯角，沿晴天斜照的方向入射。投影强度从 0.290 调到 0.435。雨色本身依旧比晴天冷，漫射过渡也更宽。这个数值来自画风与天气的合成参数，每次切天或切换画风都重新算。 [天气和画风合成](../Assets/_Game/Scripts/HarborSceneLooks.cs)

绘本网格已有处理树叶风动和前景淡出的 `DepthOnly` Pass。桌面渲染器改用这份深度重建法线，SSAO 输出用半分辨率。材质读取 URP 的遮蔽值，主要压低间接光，直射光影响小得多，人物的接触阴影也减弱一些。晴雨的颜色分区与 AO 可各自比较。移动渲染器继续用接地纹理和色彩变化，桌面 SSAO 在 Windows 验证。[桌面渲染器](../Assets/Settings/PC_Renderer.asset) · [Unity 的 SSAO 源与降采样设置](https://docs.unity.com/en-us/engine/6000.0/manual/lighting-overview/lighting/shadows-in-urp/post-processing-ssao/ssao-renderer-feature-reference)

默认的 Spec 足印烘焙把精度从每米 4 个纹素提高到 18 个。对应试玩农场的 84 处足印生成一张 **367×339 的线性 R8 遮罩**，原始像素数据约 121.5 KiB。它第一次使用时生成，填入脚座周围和屋基边缘的局部暗部。椭圆按实际米数羽化，转过角度的树根不会被自己的包围范围切出硬边。足印重叠取最大值。材质用世界位置的 XZ 坐标取样，沿地表走过草地或台阶，抬高的木栏、角色和河面继续走自己的着色。Spec 初次生成后，反复开关只需要更新地面接收器的材质参数。[足印生成](../Assets/_Game/Experiments/GroundContact/Spec/SpecGroundContact.cs) · [模型本地坐标配置](../Assets/_Game/Resources/GroundContacts.json)

```hlsl
half skyContact = max(contact, screenContact);
indirect *= 1.0h - skyContact * half3(.53h, .43h, .31h);
daylight *= 1.0h - max(contact * .6h, screenContact * .32h) * half3(.53h,.43h,.31h);
c = pigment * lerp(indirect, daylight, directWeight);
```

`contact` 是地表的静态接触程度。`screenContact` 是当前相机从深度得到的环境遮蔽。用较大值给间接光着色，可以避免两种效果在同一栏脚下重复发黑。新增同类模型的足印时，可在模型本地坐标配置里补一组半径、朝向与羽化距离。场景实例的位置及统一缩放会由现有模型放置流程自动带入。

## 实机读形与帧时

![雨天鸡舍改动前后与新版晴雨全景](Images/GroundLighting.jpg)

上排用同一帧的雨天姿态。左图檐下墙面和瓦面接近，右图檐下的冷色暗部能顺着屋檐读出来。原始 JPG 中相同两块区域的平均 8 位亮度差由约 4 增到约 13。前栏脚附近的草地平均亮度降低约 18，同一侧的一块开阔草地约降低 4。下排比较同一季相邻的晴天与雨天，供观察整个农场的受光颜色。较硬的晴天影子经过土路，雨天用较软的方向影和檐下暗部保留形体。

六个 Windows 实机机位都通过。单独开关屏幕空间遮蔽时，雨天鸡舍有 128,019 个像素达到 RGB 阈值。单独开 Spec 接地纹理时，鸡舍视角有 80,783 个像素变化。隐藏接收地面后，后者的变化为 0。各机位切回原版也都恢复到同一阈值内。 [原始帧统计](Measurements/GroundContact-frames.csv)

性能在 Intel Iris Xe、D3D11、1600×900、渲染比例 1、MSAA 1× 下采集。每种天气各八轮，交替模式顺序，每档预热 24 帧后取最多 64 个有效样本。下表先在同一轮用 GPU 帧时减去原有光影与原静态贴地影，再取差值的中位数。基线帧时的中位数为 9.81 ms。同一个构建复用桌面渲染器，对照数值包含实际着色切换，无法单独归因给 SSAO Pass。

| GPU 帧时增量 | 仅启用新的明暗层次 | 加 Vibe 地影 | 加 Spec 地影 |
| --- | ---: | ---: | ---: |
| 晴天 | +0.476 ms | +0.366 ms | +0.554 ms |
| 雨天 | +0.372 ms | +0.101 ms | +0.293 ms |
| 合计 | +0.426 ms | +0.217 ms | +0.404 ms |

单轮波动大于两种地影的中位数差，按正确接地与画面选 Spec 用作默认。 [逐轮原始计时](Measurements/GroundContact-timings.csv)

普通农场回归通过。两分钟路线在 120.01 秒结束，完成收菜、做汤、早市交单、买种、雨中播种和取蛋。路线从海岸日光切回芽湾绘本后，日间雨景阴影强度为 0.4347。验收只保存了 JPG 和计时数据。

## 试玩和复现

「画风 → 接地阴影」是加强足印的开关。正常启动默认用调过的 Spec 并保留新的天气色彩。使用下面的参数可以同机位复拍，或在游戏里看首稿 Vibe。照常打开玩家窗口才能记录 GPU 帧时。

```powershell
.\Tools\BuildWindows.ps1
$stills = Join-Path $PWD 'Artifacts/GroundContact/Recheck'
$log = Join-Path $PWD 'Logs/GroundContact-Recheck.log'
.\Builds\Windows\SproutHarbor.exe -harbor-slice -harbor-ground-study -force-d3d11 -screen-width 1600 -screen-height 900 -screen-fullscreen 0 -harbor-stills $stills -logFile $log
.\Builds\Windows\SproutHarbor.exe -harbor-slice -harbor-ground-contact vibe -harbor-relief original
.\Builds\Windows\SproutHarbor.exe -harbor-slice -harbor-ground-contact original -harbor-relief original
```
