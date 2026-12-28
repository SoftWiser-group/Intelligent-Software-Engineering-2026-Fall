# 土路、石板和耕土的受光

在SproutHarbor的「画风 → 场景材质」可以直接对照。农舍门前有压实的路土和铺砌的石板，靠河处能看见雨里变深的岩层，田垄上能区分松土颗粒、湿土和沟里的水。

![土路、石岸和耕土的开关实机对照](Images/GroundSurfaceRelief.jpg)

## 颜色下面的高度

原来的彩色网格和刷痕负责大形、色彩和纹理。新增的高度数据决定这些细节怎样接光。一张 **128 × 128** 的线性 RGB 贴图分装路土、石和耕土的高度。数值中点是零高度，三个通道的纹理各自平铺。同一面只读自己对应的通道，原有标注可以在新石板或新田格上继续复用。[贴图制作脚本](../Tools/make_terrain_brush.py) · [材质接入](../Assets/_Game/Shaders/TerrainRelief/HarborGroundFinish.hlsl)

| 材质 | 高度和光泽 | 晴雨变化 |
| --- | --- | --- |
| 路土 | 平实的底面上嵌细颗粒，反光很宽 | 降雨后颗粒受光变柔，原有水洼继续覆盖泥土 |
| 石板与石岸 | 条状起伏沿原有石层走，刻痕较深 | 湿石凹处压暗，斜向受光时亮斑比湿土集中 |
| 耕土 | 较宽的土团起伏叠在模型犁沟上 | 浇水后土色更深，湿土的细小起伏减弱，沟底留有浅水 |

Unity 按线性数据读取高度，使用 mipmap 和三线性过滤。斜看或拉远时，粒度较细的变化会被滤掉。实机读到的是 RGB24、8 级 mip，全部级别的原始纹素数据合计约 64 KiB。原贴图取色照常执行，启用地表效果后，地表材质增加一次高度采样，沿用现有网格和绘制流程。[Unity 的 mipmap 手册](https://docs.unity.com/en-us/engine/6000.5/manual/materials-and-shaders/textures/textures-getting-started/texture-mipmaps-introduction) · [Unity 的线性采样参数](https://docs.unity3d.com/6000.0/Documentation/ScriptReference/TextureImporterSettings-sRGBTexture.html)

## 让纹理随同一束光变亮和变暗

同样的高度差跨一米很平缓，跨一厘米就可能是陡坡。Shader 以米为单位读取高度，再用 `ddx` 和 `ddy` 同时测量屏幕邻近像素的世界位置差与高度差。下面的交叉积求出表面的坡度方向，带符号的分母让画面轴翻转时坡度跟着正确换算。最终把坡度从基础法线减去并归一化，在光源换向时，亮边就会移到土团另一侧。工程还检查取样基底是否退化，并限制坡度过大的点。[Mikkelsen 的表面梯度论文](https://jcgt.org/published/0009/03/04/) · [Spec 实现](../Assets/_Game/Shaders/TerrainRelief/Spec.hlsl)

```hlsl
float3 dpdx = ddx(positionWS);
float3 dpdy = ddy(positionWS);
float3 dualX = cross(dpdy, normalWS);
float3 dualY = cross(normalWS, dpdx);
float signedArea = dot(dpdx, dualX);
float3 gradient = (dualX * ddx(heightMetres) + dualY * ddy(heightMetres)) / signedArea;
float3 shadedNormal = normalize(normalWS - gradient);
```

地表整体的卡通色带仍用网格法线判定。扰动法线只在近处调整颗粒受光和反光，阴影中的细节相应减弱。湿润的石头会在凹处降低底色，直射反光则用更窄的波瓣表现。这个取舍来自湿材质的两层机制，材料吸水会影响底色，表面薄水膜会影响反射。[Jensen、Legakis 与 Dorsey 的湿材质研究](https://doi.org/10.2312/egwr/egwr99/273-282) · [地表光泽着色代码](../Assets/_Game/Shaders/TerrainRelief/HarborGroundFinish.hlsl)

## 两种委托的实机结果

两个独立子智能体使用同一个轻量模型，收到相同的玩家目标、输入数据和一个片元函数接口。Vibe 根据自然语言目标自行选择用最小二乘解屏幕基向量的梯度。Spec 收到世界单位、镜像方向、相对面积阈值和坡度上限的约束，使用论文的带符号面积解法。两者采用同一张图、同一照明和同样的湿润参数。正式版用 Spec 的相对面积阈值适配不同像素覆盖尺度，已验证的玩法视距里，两份画面差别很小。[Vibe 交稿](../Assets/_Game/Shaders/TerrainRelief/Vibe.hlsl) · [Spec 交稿](../Assets/_Game/Shaders/TerrainRelief/Spec.hlsl)

在原生 **1600 × 900** 机位读取合成后的像素，Spec 的雨天河岸石面平均暗了 **5.30 个亮度码值**。转动太阳 **154°**，有 **168,499 个像素**的新增受光从亮转暗或从暗转亮，两个方向各至少变动 2 个码值。正常游戏机位上，田土有 **29,430 个像素**至少一个 RGB 通道变化 4 个码值。近田机位的 Vibe 与 Spec 在田土上平均只差 **0.24/255**。未参与地表效果的区域通过像素检查，关回去后原帧恢复。[逐区域测量](Measurements/GroundSurface-frames.csv) · [验收代码](../Assets/_Game/Validation/HarborLightStudy.Terrain.cs)

在 Intel Iris Xe、Direct3D 11 上，晴雨各六轮轮换测量，每次至少取 62 个有效帧。表内值为各轮整帧 GPU 中位数的中位数。同一轮相对关闭逐轮配对后，正式版的 GPU 增量中位数为晴天 **1.06 ms**、雨天 **1.17 ms**。两版的帧时范围重叠。[逐轮计时](Measurements/GroundSurface-timings.csv)

| 模式 | 晴天 GPU | 雨天 GPU |
| --- | ---: | ---: |
| 关闭 | 13.75 ms | 13.52 ms |
| Vibe | 14.32 ms | 14.87 ms |
| Spec | 14.27 ms | 14.65 ms |

```powershell
.\Tools\BuildWindows.ps1
.\Builds\Windows\SproutHarbor.exe -harbor-terrain-study -force-d3d11 -screen-width 1600 -screen-height 900 -screen-fullscreen 0 -harbor-stills "Artifacts/TerrainRelief/Local" -logFile "Logs/TerrainRelief-Local.log"
```

开启「场景材质」时，启动参数也可以用 `-harbor-ground-finish off`、`vibe` 或 `spec` 指定地表模式。
