# SproutHarbor的角色材质与晴雨光影

在「画风」选择「芽湾绘本」或「鸣潮 · 海岸日光」，到农舍前的草地和市场摊位看看。晴天的草地有连贯的云影，屋檐下偏冷。雨天主光仍是宽而软的，棚顶、檐下和湿地能分出明暗。「角色材质」可单独比较角色的着色。

![农场和摊位的同机位实机对照](Images/HarborLightLayers.jpg)

农夫的眼睛、脸颊与发束的模型改版见[面部造型与法线实验](FarmerFaceStudy.md)。

## 来自星炬学院的做法

| 星炬学院 | SproutHarbor里的应用 |
| --- | --- |
| 二次元明暗带、角色补光与风格预设 | 分段漫反射搭配颜色不同的天光和地面反光。绘本与海岸日光使用更明显的表面转折，原神参考画风保留较利落的明暗带。 |
| 发束高光、逆光透边与彩色轮廓 | 农夫头发和阿芦绒毛的亮带随光和视角移动，逆光时发梢有窄亮边。彩色外轮廓仍可单独切换。 |
| 场景的天光、云影、接触暗部 | 绘本用世界坐标投射移动云影。檐下及脚边结合实时投影、半分辨率屏幕遮蔽与地面接触遮罩。 |
| 植被风动、薄叶透光和水面 | 花叶和树冠随风，薄叶在逆光时透亮。河面以波面法线控制碎光，以菲涅耳项调节天空反射，雨滴在河面与浅水处形成涟漪。 |

学院的脸影形状使用脸部朝向与专绘阈值图。SproutHarbor以 Blender 面角的材料标记配合包裹式漫反射，控制圆脸的皮肤、头发和眼线各自怎样受光。学院体积雾沿视线积分散射，SproutHarbor目前用随视深递增的远景雾与雨色。两边的着色器可以对应着读。[学院渲染教程](../../StartorchAcademyRPG/Docs/StylizedRenderingGuide.md) · [学院体积雾](../../StartorchAcademyRPG/Docs/VolumetricFog.md) · [SproutHarbor画风](SceneLooks.md) · [SproutHarbor外轮廓](CharacterLineStudy.md)

## 明暗为什么看起来平

原来的绘本主光落到一整块朝向相近的 草地表面上时，很多像素都已经进入同一亮带。海岸日光有连续的明暗过渡，较强的相机侧补光仍会抬起人物暗面。第一轮测试里，“晴天”和“背光”两个光向也都落在农夫身后，脸部原始亮度均值只有约半级差。最终测试把灯依次放到斜前方和斜后方，固定相机与姿态。

改版的绘本和海岸日光在原有明暗带里混入更多连续漫反射，地面反光偏冷，太阳能照到的面更暖。绘本草地还使用已有的世界坐标云影和一张颗粒贴图。云影削弱直射光，屋檐遮挡继续由 URP 主光阴影计算。近处暗部留有天光，这样作物和操作点还有清楚的颜色。[画风参数](../Assets/_Game/Resources/SceneLooks.json) · [光照合成](../Assets/_Game/Scripts/HarborSceneLooks.cs) · [Unity 主光阴影](https://docs.unity.com/en-us/engine/6000.0/manual/materials-and-shaders/shaders/writing-custom-shaders-urp/use-built-in-shader-methods/shadows)

两张晴天农场照片取前景相同的 90,128 个草色像素。亮度第 10 至第 90 百分位由 **146.5–147.1** 拉开到 **146.8–173.1**，暗处保留了原来的亮度，亮处更容易分辨。同方法测雨天草地，从 **147.0–147.4** 变为 **142.2–163.5**。这组数据取自图中的相同 JPG 区域，范围为距图像左上角 X 44–678、Y 705–850。草色用旧帧筛选，G 比 R 高 12 级以上且比 B 高 8 级以上，对同一批坐标计算 `0.21R + 0.72G + 0.07B`。

## 用同一个材质问题比较 Vibe 与 Spec

使用两个子智能体在同一版本上独立提交着色函数。Vibe 收到的目标是让近景更像绘本，皮肤、头发和围裙各有受光，雨棚下仍看得清。Spec 还收到包裹式漫反射、方向性发丝高光、宽织物柔光、窄油布高光，以及共用已有材质与绘制通道的约束。两份首轮源码和数据保留在本地提交 `084898f`。

| 测到的效果 | Vibe 首版 | Spec 首版 |
| --- | --- | --- |
| 怎么处理固有色 | 按皮肤、绒毛和布料重算亮色与暗色，整体更浅 | 在现有场景光上调整皮肤漫反射，并给纤维、棉布、油布各加对应的光泽 |
| 晴天脸部第 10 至第 90 百分位 | 182–190，跨度 8 | 112–165，跨度 53 |
| 雨天肤色均值 | 186.2，肤色在雨中仍接近晴天 | 131.1，比原来 152.6 低约 22 级 |
| 实机评审 | 眼睛周边容易读，脸颊和衣服进阴影时变化小 | 身上的光仍来自场景，雨天脸色和背光偏暗，需要调校 |

最终采用调校后的 Spec。皮肤降低了暗部的额外衰减，亮侧有暖色漫反射，太阳可以把高光带到帽檐和头发边上。油布反射一层更宽的冷天光，布料仍有较宽而柔的亮边。原始列是最终场景光照下关闭「角色材质」的结果，三列共用机位与姿态。[首轮像素统计](Measurements/PortraitFirst-frames.csv) · [首轮 GPU 帧时](Measurements/PortraitFirst-timings.csv)

![顺侧光、背光和雨中转身的角色材质对照](Images/CharacterFinish.jpg)

| 同一组光线下的读数 | 原始材质 | Vibe | 调校后的 Spec |
| --- | ---: | ---: | ---: |
| 农夫斜前方日光与背光，脸部均值之差 | 24.7 | 15.1 | **32.0** |
| 雨天脸部亮度均值 | 153.2 | 186.6 | **148.4** |
| 晴天脸部第 10 至第 90 百分位跨度 | 46 | 17 | **51** |
| 雨帽转身后发生可见变化的油布像素 | — | 66,756 / 68,917 | **63,269 / 68,917** |

最后一行统计的是在转身姿态固定时，启用各自方案相对原始材质的差分。前后两个镜位的油布覆盖不同，因此读光泽移动应结合图像。[最终测量](Measurements/Portrait-frames.csv)

## 从面角标记到像素

Blender 在第二套 UV 上给每个面角写材料编号。导出后一个头部仍能使用一个材质槽。农夫的晴帽和雨帽复用编号，衣袖和阿芦沿用已有的衣料分区。阿芦的部分眼睛、纽扣和爪线原先继承了 Blender 自动初始化的 UV，错误参与了毛发着色。给这些面明确写入零后，原有顶点色、形状和纹理 UV 保持一致。一个面属于一种材质，面角可以各自记录，从而让相邻材质有稳定的边界。[农夫面角数据](../Tools/model_harbor.py) · [阿芦的表面标记](../Tools/model_aru_detail.py)

下面截取实际 Spec 中的两段。前几行把光照延伸到脸颊刚转入阴影的一小段，靠方向和实时可见度改变亮色的覆盖。接着把竖直方向投在头发表面，再用半角向量选出高光带。头发是简化的整体纤维方向，适合现在的 Q 版发束和短绒。棉布的光主要沿掠视角度出现，油布会反射更偏冷的天空颜色。[最终函数](../Assets/_Game/Shaders/Portrait/Spec.hlsl) · [GPU Gems 的包裹式漫反射](https://developer.nvidia.com/gpugems/gpugems/part-iii-materials/chapter-16-real-time-approximations-subsurface-scattering) · [Kajiya 与 Kay 的毛发模型](https://www.cs.drexel.edu/~deb39/Classes/Papers/p271-kajiya.pdf#page=6) · [迪士尼材质模型的织物光泽](https://www.disneyanimation.com/publications/physically-based-shading-at-disney/)

```hlsl
half wrap = saturate((nl + .34h) * .746h);
half sunward = smoothstep(.08h, .80h, wrap) * lerp(.28h, 1.0h, lit);

half3 fibre = SafeNormalize(half3(0, 1, 0) - n * n.y + half3(0, 0, .035h));
half3 h = SafeNormalize(v + l);
half along = dot(h, fibre);
half lobe = Pow4(saturate(1.0h - along * along)) * Pow4(saturate(dot(n, h)));
```

两份方案接在原有前向绘制通道上。首轮把两份着色函数并入同一个运行时分支时，Windows 的 DX12 着色器编译器发生内部错误。改为互斥的本地关键字后，各自独立编译，未选择的材质沿用普通变体。模型多边形和绘制通道数保持一致。[前向绘制与关键字](../Assets/_Game/Shaders/HarborPaint.shader)

## 实机验收与开销

Windows 试玩以原生 **1600 × 900** 拍摄。五个角色机位分别比较三个材质方案，另有晴雨全景和摊位镜头。角色读回暂时关闭屏幕空间遮蔽的随机采样，遮罩帧暂时隐藏透明覆盖层，正常雨滴保留在截图里。两组候选对未标记区域均无超过 3 个 RGB 码值的变化，且在画风菜单的开关恢复后通过像素校验。场景对照和帧时采样使用桌面默认抗锯齿及遮蔽。[验收代码](../Assets/_Game/Validation/HarborLightStudy.Portrait.cs)

市场试玩的第一轮跨季验收发现，Blender 里已经打开同名网格时，重新导出的雨帽网格会带上 `.001`。导出器现在在生成 FBX 时保留游戏读取的名称，再还原工作台里原有的名称。对比重导前后的几何、UV、顶点色与蒙皮数组，数据一致。晴天草帽、雨天换帽、读档重新戴起雨帽，以及雨中采收均通过验证。[雨帽导出](../Tools/model_farmer_rain_hat.py) · [换装验收](../Assets/_Game/Validation/RainwearAcceptance.cs)

Intel Iris Xe / D3D11，渲染比例 1，MSAA 1×。每种天气各六轮，每轮交替三种模式，每档最多记录 64 帧。先计算同轮相对原始材质的差值，再列各轮中位数。整帧包含场景与相机后处理，适合观察游戏中的实际成本。[最终 GPU 帧时](Measurements/Portrait-timings.csv)

| 天气 | 原始整帧 GPU 中位数 | Vibe 增量 | Spec 增量 |
| --- | ---: | ---: | ---: |
| 晴 | 11.97 ms | +0.38 ms | +0.63 ms |
| 雨 | 12.34 ms | +0.87 ms | +0.81 ms |

用已有 Windows 试玩运行 `-harbor-portrait-study -force-d3d11 -screen-width 1600 -screen-height 900 -screen-fullscreen 0 -harbor-stills Artifacts/PortraitStudy/Review` 可复测。普通试玩可加 `-harbor-character-finish original`、`vibe` 或 `spec` 指定角色材质方案。
