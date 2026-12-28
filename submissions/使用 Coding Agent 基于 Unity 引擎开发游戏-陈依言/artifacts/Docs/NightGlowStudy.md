# SproutHarbor灯具的夜间辉光

入夜后，农舍窗格、门廊和早市的灯笼、玩家摆下的庭院灯都会带出一圈暖色。可以在「画风 → 夜间辉光」开关，Windows 的「精细画质」默认开启。菜单里的「夜间灯光」管灯光照到人物和地面的明暗，「夜间辉光」管亮边在镜头里的柔和扩散。

![Windows 1600×900 实机同机位裁切，上排晴夜庭院，下排雨夜早市](Images/NightGlow.jpg)

把夜里发亮的装饰做成玩家可布置的物件，参考了《集合啦！动物森友会》。冷色环境里用暖灯把门口和生活区域聚在一起，参考了《星布谷地》的夜景布置。[任天堂关于夜间发亮装饰的介绍](https://play.nintendo.com/news-tips/tips-tricks/animal-crossing-new-horizons-halloween-tips/) · [《星布谷地》官方实机与商店图](https://play.google.com/store/apps/details?id=com.HoYoverse.Planet)

## 灯为什么会亮出轮廓

Blender 模型仍用原来的材质。玻璃的顶点标记色和色表对应后，独立的灯具 Shader 会重画当前能看见的玻璃，把一部分暖色推到 HDR。HDR 渲染阶段可以保留大于 1 的值，亮玻璃和普通白色布料因此有可区分的能量。夜色加深时逐渐提高效果，白天渲染器直接跳过对应通道。摆放庭院灯会登记灯罩，收回时从列表移除，所有庭院灯共用同一个灯罩材质。[光源登记与昼夜强度](../Assets/_Game/Scripts/HarborNightGlow.cs) · [玻璃 Shader](../Assets/_Game/Resources/HarborArt/GlowSource.shader)

光晕是把亮处的颜色扩散到旁边的像素。亮处预先存在哪里，决定了哪些东西会泛光。两种方法都在主相机调色、输出到屏幕之前得到 HDR 输入，晴雨对照共用模型、灯位、光照和镜头。[HDR Bloom 在 URP 中的设置](https://docs.unity3d.com/6000.0/Documentation/Manual/urp/post-processing-bloom.html)

## 两种委托怎样处理亮处

两位相同低推理档的子智能体处理同一个目标。自然语言只描述宁静夜景、灯边柔光和性能目标。详细规格明确了玻璃角色、场景深度、四分之一分辨率、HDR 合成与排除普通高亮的验收。接入时统一了模型的发光输入，分别保留两组选择的提取和滤波方法。

**Vibe 的 URP Bloom。** 引擎从整张 HDR 画面找亮像素，用阈值和软过渡抽出一部分亮度，从 400 × 225 开始模糊，最多四层。远处的泛光范围更宽，其他超过阈值的高亮也会一起扩散。首包里对应的低质量合成变体被构建裁掉了。把实际 Bloom 参数存成工程内的 Volume Profile 后，URP 构建分析会保留对应变体，运行时再复制其参数并按夜色更新强度。[运行时控制](../Assets/_Game/Scripts/HarborGlowVibe.cs) · [Bloom 配置](../Assets/_Game/Resources/HarborNightBloom.asset)

**Spec 的玻璃遮罩。** 用同一个镜头重画登记过的玻璃，以主相机深度通过带遮挡的测试。得到一张黑底发光图后缩到 400 × 225，先横向、再纵向做高斯模糊，混合窄、宽两层并加回 HDR 颜色。每一轴把相邻的高斯权重配成双线性采样，五次采样可以近似原来九点的权重分布。能渲染并线性采样三通道打包浮点格式的设备使用每像素 32 位，有需要时回退到半浮点 RGBA。下采样和低分辨率扩散是成熟的实时后处理方法。[SIGGRAPH 的 Bloom 多尺度滤波案例](https://www.iryoku.com/next-generation-post-processing-in-call-of-duty-advanced-warfare/) · [高斯模糊的线性采样](https://www.rastergrid.com/blog/2010/09/efficient-gaussian-blur-with-linear-sampling/) · [RenderGraph 接线](../Assets/_Game/Scripts/HarborNightGlowFeature.cs)

```hlsl
// 玻璃与主相机已有深度一致时才能写入遮罩。
ZTest Equal
ZWrite Off
```

```csharp
builder.SetRenderAttachment(color, 0, blend ? AccessFlags.ReadWrite : AccessFlags.Write);
builder.SetRenderAttachmentDepth(depth, AccessFlags.Read);
```

## 实机画面和帧时

以关闭辉光的同一帧为基准，记录任一 RGB 通道相差至少 4 个码值的像素。画面用 HDR 目标捕获，再转到显示色空间。高亮探针是验证用白色道具，统计它周围的固定小区域。[原始像素记录](Measurements/NightGlow-frames.csv) · [实机验收实现](../Assets/_Game/Validation/HarborLightStudy.Glow.cs)

| 同机位画面 | Vibe 变化像素 | Spec 变化像素 |
| --- | ---: | ---: |
| 晴夜庭院 | 108,137 | 45,203 |
| 雨夜早市 | 7,879 | 3,577 |
| 高亮白道具周围 | 13,884 | 0 |
| 正午 | 0 | 0 |

把一盏庭院灯收起再摆到南岸，从空旷一侧取景，开启 Spec 时有 10,941 个变化像素。用不透明挡板盖住灯罩后，变化像素为 0。收回时也检查了绘制列表里的灯罩会被移除。Windows 默认选 Spec，窗框的暖边更集中，普通高亮能保有原来的明暗设计。

Intel Iris Xe、D3D11、原生 1600 × 900，同一相机各跑三轮，每档每轮有 63–64 帧有效 GPU 计时。表中先用每轮开启的 GPU 中位数减去同轮关闭，再取三个差值的中位数。轮间波动有几毫秒，本轮选定默认档的依据是辉光的范围和遮挡结果。[逐轮 GPU 与 CPU 数据](Measurements/NightGlow-timings.csv)

| 开启辉光后的整帧 GPU 中位增量 | 晴夜 | 雨夜 |
| --- | ---: | ---: |
| Vibe | +0.53 ms | +0.63 ms |
| Spec | +0.38 ms | +0.11 ms |

```powershell
.\Tools\BuildWindows.ps1
$stills = Join-Path $PWD 'Artifacts/NightGlow'
$log = Join-Path $PWD 'Logs/NightGlow-Local.log'
.\Builds\Windows\SproutHarbor.exe -harbor-glow-study -harbor-glow-timings -force-d3d11 -screen-width 1600 -screen-height 900 -screen-fullscreen 0 -harbor-stills $stills -logFile $log
```
