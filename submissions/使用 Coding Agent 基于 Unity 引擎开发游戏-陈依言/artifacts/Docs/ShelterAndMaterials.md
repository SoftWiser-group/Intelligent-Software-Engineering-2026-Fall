# SproutHarbor的场景材质与檐下天光

在「画风」中可分别开关「场景材质」和「檐下光照」。农舍适合观察瓦、灰泥和木窗，市场适合观察棚布和台面。看晴天的大面受光，再到同一处等下雨，比较亮纹、浸湿颜色和棚下的暗部。

![晴雨材质开关的 1600×900 Windows 实机对照](Images/WorkshopMaterials.jpg)

## 把颜色、光泽和吸水分开

美术在 Blender 的第二组 UV 给面角标上木、瓦、灰泥或布。现有一张线性 RGBA 贴图的四个通道提供木纹、烧色、灰泥孔隙和布纹。一次采样同时给出原有的颜色变化和新的反光权重，纹理放远时由 mipmap 滤掉过细的花纹。配置启用相同表面类型的模型即可复用这套着色。金属、玻璃和角色继续走各自的材质分工。[模型 UV](../Tools/model_cottage_detail.py) · [纹理制作](../Tools/make_cottage_surfaces.py) · [表面配置](../Assets/_Game/Resources/SceneLooks.json)

| 材质 | 晴天看的是什么 | 下雨时看什么 |
| --- | --- | --- |
| 木梁、窗框和摊台 | 亮纹沿木料方向延伸。亮纹经过木纹较深的地方会变弱 | 木料底色下沉，部分木纹受光处依然偏亮 |
| 陶瓦 | 烧色较浅的部分有比较宽的暖光 | 一些瓦面映出窄一点的冷光，吸水的部分压暗红瓦底色 |
| 石灰灰泥 | 光泽很弱，边缘和颗粒随表面朝向清楚可见 | 墙脚更容易留下溅水后的深色，檐下上部较浅 |
| 棚布 | 掠看布褶时有宽而柔的亮边，由布纹调节强度 | 潮湿时布料底色变深，保留织物的柔光 |

湿物体可以同时出现底色变深和反光增强。Jensen、Legakis 与 Dorsey 把表面水层和进入多孔材料的水分开讨论。这里用受雨程度近似吸收，再单独调节反射。布用随掠视角增强的柔光，取自常用的织物 sheen 做法。木材在片元用现有 UV 的导数找出顺纹方向，沿木割面拉开高光。瓦面高光仍由光向、视向和表面法线决定。[湿材质论文](https://doi.org/10.2312/egwr/egwr99/273-282) · [迪士尼材质模型](https://www.disneyanimation.com/publications/physically-based-shading-at-disney/) · [SproutHarbor的材质实现](../Assets/_Game/Shaders/HarborWorkshopFinish.hlsl)

```hlsl
half soak = rain * (.36h + .64h * up) * (1.0h - .79h * shelter);
half patch = smoothstep(.18h, .80h, grain);
half absorption =
    soak * (1.12h - .35h * patch) * dot(roles, half4(.23h, .36h, .105h, .22h));
```

这里的 `roles` 依次是木、瓦、灰泥和布，值取自模型面角。朝上的面通常接到更多降雨，`shelter` 让屋檐下保留一些干燥度。`grain` 来自贴图，同一种红瓦也会有深浅不同的湿斑。

## 进棚时，人物和物件共用一束天光

主光已经有屋顶的投影。另一部分来自天光，前一版里开阔地和屋檐下大多从同一套天空色取值。现在在农舍和摊位周围取一组格点，在每个点记录哪些方向被屋顶或墙挡住。角色衣服和周围的物件都按各自位置查询同一张图；瓦面反射也能读取遮蔽，棚开合时只切换摊位的有效范围。暖木与青绿棚布各有一个低强度的回色参数，和当前画风、天气一起作用。[遮蔽配置](../Assets/_Game/Resources/ShelterLight.json) · [取样着色器](../Assets/_Game/Shaders/HarborShelter.hlsl) · [星炬学院的局部光场](../../StartorchAcademyRPG/Docs/EndfieldRenderingResearch.md)

![檐下遮蔽的原版、Vibe 和 Spec 实机对照](Images/ShelterLightStudy.jpg)

两种做法用同一模型、同一组近似屋顶盒、同一相机和同一体积纹理接口，由两个子智能体分别交稿。Vibe 收到玩家描述，目标是走进屋檐和集市棚时，人物、墙和台面一起进入阴影，走回时自然过渡。Spec 还收到半球采样、低阶拟合和分量约束。首轮代码及测量留在本地提交 `13b1b46`。[Vibe 首稿](../Assets/_Game/Experiments/ShelterLight/VibeShelterProbe.cs) · [Spec 首稿](../Assets/_Game/Experiments/ShelterLight/SpecShelterProbe.cs)

| 首版对照 | Vibe | Spec |
| --- | --- | --- |
| 每个格点 | 邻近七点分别查 64 个方向，均匀处理盒边 | 一个位置查 64 个等立体角半球方向，用平均遮挡量和方向矩拟合 |
| 平板遮住整个天空时，朝上与朝下的天光损失 | 1.00 / 1.00 | 1.00 / 0.00 |
| 雨天棚下受到可见压暗的农夫材质像素 | 12,478 | 3,514 |
| 首次取样和创建纹理 | 4,765 ms | 758 ms |

平板测试能说明选择。朝上的帽檐遇到遮挡会失去天光，朝下的表面本来主要看地面。Vibe 的平均项偏强，棚下的亮度变化很直观，也把一部分朝下的表面压暗。Spec 保住了朝开口的天光，用盒形遮挡和固定的一阶近似换取可读的形体。遮蔽纹理的四个通道记录一个平均项和三个有方向的项。它们都可插值，表面转向时按自己的法线重新组合。[漫反射球谐近似](https://aperture.stanford.edu/papers/envmap/) · [Unity 的探针与天空遮挡](https://docs.unity.com/en-us/engine/6000.3/manual/lighting-overview/lighting/probevolumes/concept) · [首轮帧数据](Measurements/ShelterFirst-frames.csv) · [首轮取样时间](Measurements/ShelterFirst-bakes.csv)

```hlsl
half3 direction = (encoded.yzw * 255.0h - 128.0h) * (1.0h / 127.0h);
half candidate = saturate(encoded.x + dot(direction, localNormal)) * edge;
```

最终默认 Spec。Windows 构建或 Unity 菜单「芽湾 → 烘焙檐下光照」会把系数预先写好。默认农场两处合计 **56 × 12 × 26** 个 RGBA8 纹素，约 **68.25 KiB**。在这台机器上，从已准备好的系数组装并上传 Spec 首次用时 **1.43 ms**。当前项目的范围和盒形可在 JSON 修改，同一模型再次放置会取同一片模型空间数据。[构建入口](../Assets/_Game/Editor/HarborBuild.cs) · [装入和失配回退](../Assets/_Game/Scripts/HarborShelterLight.cs) · [最终实测](Measurements/Shelter-bakes.csv)

## 看得到多少变化

Windows 试玩以 **1600 × 900** 原生采集。材质逐项开关时，保留同一光照、相机、天气与模型。下表亮度均值以 0–255 计。变化像素要求至少一个 RGB 通道达到 4 个码值。晴天木框有亮项，雨天瓦片有大面积的湿色，也有角度合适的亮点。诊断材质遮罩拍摄时暂时隐去透明雨滴，同机位正常截图仍带雨。[材质验收](../Assets/_Game/Validation/HarborLightStudy.Workshop.cs) · [逐材质像素](Measurements/Workshop-frames.csv)

| 实机区域 | 原始平均亮度 | 改版后 | 有可见变化的像素 |
| --- | ---: | ---: | ---: |
| 晴天农舍木料 | 117.4 | 119.5 | 32,000 |
| 雨天农舍瓦面 | 114.0 | 109.0 | 286,581 |
| 雨天农舍灰泥 | 159.2 | 152.0 | 89,259 |
| 晴天集市棚布 | 162.8 | 165.1 | 27,331 |
| 雨天集市棚布 | 148.6 | 141.7 | 170,515 |

五个材质机位的未标记像素变化均为 0。檐下试验检查了晴雨、开关恢复、人物实际受光、集市关闭和远处开阔地，后两处在两种方案下均没有可见变化。拍摄和测量均使用SproutHarbor主工程的 Windows 试玩。[檐下验收](../Assets/_Game/Validation/HarborLightStudy.Shelter.cs) · [最终逐机位统计](Measurements/Shelter-frames.csv)

Intel Iris Xe、D3D11，1600 × 900，渲染比例 1。每轮换模式后预热，再统计实际整帧 GPU 时间。下表为各轮先取同轮开启减关闭，再求中位数。材质在农场全景测，檐下光照在集市近景测。[场景材质帧时](Measurements/Workshop-timings.csv) · [檐下帧时](Measurements/Shelter-timings.csv)

| 开关 | 晴天增量 | 雨天增量 |
| --- | ---: | ---: |
| 场景材质 | +0.14 ms | +0.25 ms |
| 檐下光照 Spec | +0.17 ms | +1.11 ms |

复测材质用 `-harbor-workshop-study`，复测檐下实验用 `-harbor-shelter-study`。两项都使用 `-force-d3d11 -screen-width 1600 -screen-height 900 -screen-fullscreen 0`，可通过 `-harbor-stills` 指定 JPG 和 CSV 的保存目录。
