# SproutHarbor的农田、早市与人物材质

最初的步道是几条平整色带，土畦由切角底座和直条土垄组成。统一的顶点色让这些形状在游戏镜头下看起来像成套零件。新版保留图块清楚可读的排布，把松紧、厚薄和磨损做进模型与材质。

![农田与早市实机对照](Images/FarmArtDetail.jpg)

## 轮廓和表面怎么分工

| 位置 | 轮廓和结构 | 表面 |
| --- | --- | --- |
| 步道、河岸 | 路肩宽窄缓慢变化。弯岸有高低两层，碎石和芦苇按疏密成簇 | 路心颗粒较少，路肩偏暗，石面有低对比的层理 |
| 田格 | 畦面、圆垄和收边一次生成。未翻地较浅，干湿土共用起伏 | 顶点色区分干湿和垄顶，贴图画出土块颗粒，旧有水光仍落在两条沟底 |
| 市集 | 横梁撑起棚布，两条边绳拉紧两侧。檐口有厚度，竹篾交错，柜门有斜撑和榫钉 | 木纹顺着木梁和柜板，布纹随棚面转折 |
| 农夫 | 背带与前襟贴合躯干，口袋有容积，袖口翻卷，帽下有单独的发束 | 棉布持续有纹理，扣子、皮肤、草帽沿原有颜色响应 |

轮廓决定远处能读出的形状。用棚布下垂和横梁受力塑造大形，再用织物纹理表达近看才需要看见的细节。《Fae Farm》的公开截图可用来对比俯视镜头里建构轮廓与地表细节的密度。项目内的网格和贴图由自己的脚本生成。 [官方截图](https://faefarm.com/en-au/media/)

## 一张共享地表贴图

地表新增一张 256 × 256 的线性纹理。R、G、B 分别存步道、石面和松土的深浅变化。UV0 负责纹理的方向和比例，UV1 的第一分量标注材质类型。例如 UV1 为 7 的田格只读 B 通道，并按世界坐标采样，让相邻田格共用网格时也有不同的颗粒走向。Unity 按线性数据导入纹理，让中灰继续表示零变化，并生成 mipmap 以减轻拉远时的闪烁。模型沿用现有卡通光照，地表、木材与棉布复用一次贴图采样的着色路径。 [纹理制作脚本](../Tools/make_terrain_brush.py) · [URP Shader](../Assets/_Game/Shaders/HarborPaint.shader) · [Unity 的线性纹理设置](https://docs.unity3d.com/cn/6000.0/ScriptReference/TextureImporterSettings-sRGBTexture.html) · [Unity mipmap 手册](https://docs.unity3d.com/6000.0/Documentation/Manual/texture-mipmaps-introduction.html)

重新导入 FBX 后，步道与河岸仍是一个网格、一个材质槽，三角形从 8,680 增至 9,436。农夫在补出口袋和袖口后，从 13,368 降到 12,844 个三角形，十个节点和转轴保持原位。摊位和布篷继续各用一个材质，布篷仍能随营业切换，九处雨滴挂点已经对齐。 [地形工作台](../ArtSource/HarborWorkshop.blend) · [摊位 Blender 源文件](../ArtSource/MarketFurniture.blend) · [主角 Blender 源文件](../ArtSource/FarmerDetails.blend)

## 实机复验

农场全景和摊位近景固定机位、使用晴天和「海岸日光」预设，原始图为 1600 × 900 JPG。摊位还原位关掉木纹与布纹，再逐个恢复，以确认两组细纹在正常画面上确实可见。以任一 RGB 通道变化至少 4/255 为阈值，木摊有 101,341 个像素、上方布篷有 121,192 个像素发生变化。恢复纹理后，两次开启状态的像素差为零。两分钟切片另覆盖拔萝卜、交单、买种、浇水，以及雨中的新河岸。 [验收脚本](../Tools/TestWindows.ps1) · [两分钟切片](MarketMorning.md)


## 河岸灶台与果园边界

开场远景和做汤近景分别暴露了两个问题。灶台在远处像并排的两个箱子，近看又缺少木纹和砖面。树冠下的柱状树干缺少落地的根，围栏每隔一段就重复同一种柱帽。改造时把灶台留在玩家原来站的位置，让锅、备菜板和成品碗各有自己的空间。俯视镜头里的道具辨识参考了《Fae Farm》的官方截图。 [《Fae Farm》实机图](https://faefarm.com/en-au/media/)

![SproutHarbor同机位的灶台、树根和围栏](Images/RiversideCraft.jpg)

灶台近景和开场远景均取自前后两次 Windows 切片的 1600 × 900 JPG。图中按相同的像素范围裁切。木柜的边框、板缝、抽屉拉手和毛巾褶皱有实际体积。炉口由砌砖的侧面、切角和内壁围出深度，烟囱和烟帽在原有料理台后方露出。果树第一版的树脚整圈扩张，远看容易读成裙摆。最终让四条主根分别弯曲、逐渐变窄并埋入地面，树干仍用原来那棵树的绘制方式。 [灶台模型脚本](../Tools/model_kitchen.py) · [树根与分枝](../Tools/model_tree_trunk.py) · [围栏模型脚本](../Tools/model_farm_fence.py)

木材、砖泥、釉面和亚麻用一张 256 × 256 的线性纹理。每个 RGBA 通道记一类明暗变化，色相继续由模型的顶点色控制。网格第一组 UV 指定纹理的走向，第二组 UV 的第一分量标记材质类型。砌砖的斑点随砖面铺开，树皮纹沿着弯曲的枝干展开。树干一圈的 UV 在接缝处分开，让纹理能靠贴图平铺接起来。果实保留两组兼容的 UV，材质标记为零，合并进树冠网格时不会采到树皮。 [共享纹理生成](../Tools/make_riverside_surfaces.py) · [FBX 的 UV 制作](../Tools/model_cottage_detail.py) · [URP 取样](../Assets/_Game/Shaders/HarborPaint.shader)

Windows 构建记录中，这张带 mipmap 的 BC7 纹理占 85.5 KiB。围栏从 11 个重复的网格实例变为一个 2,936 三角面的网格和一个材质槽。灶台合计 8,147 个三角面，保留原有四个网格部件。日常游玩验证覆盖做汤、买卖、采果和下雨，采果检查确认三个果位在两种风动模式下继续跟随果冠。刚切换到海岸日光时，雨景对照的首帧和第二帧曾有 60 个像素相差至少 8/255。连续的第二至第四帧之间达到这个阈值的差异为零。验收现在先按固定机位渲染一帧，再比较无雨丝的两帧和有雨丝的一帧。 [雨景稳定取样](../Assets/_Game/Validation/RainPixelCheck.cs)


## 阿芦的围裙与农舍门阶

市集的旧阿芦用椭球表示头、手臂和尾巴，围裙也由几个色块组成。侧面近景尤其容易看出这些零件。改造把手臂做成从肩部连续收束到爪子的轮廓，尾巴沿弯曲的轴线逐渐变扁。围裙依照身体截面展开，在左、右和背后接上肩带与腰带。口袋做了开口、翻边和针脚，帽子有独立的帽檐与缝线。门前的厚石阶用错缝的石件组成，步道有深浅不同的斜切边、裂缝和小碎石。门板的横档、斜撑和木纹沿各自的木料方向铺开。 [Blender 工作台](../ArtSource/HarborWorkshop.blend) · [阿芦建模](../Tools/model_aru_detail.py) · [门阶和门板](../Tools/model_cottage_detail.py) · [步道石](../Tools/model_farm_lane.py)

![同机位的阿芦、农舍门阶和最终角色近景](Images/HarborAssetDetail.jpg)

《牧场物语：来吧！风之繁华集市》的官方图里，角色在市集远景主要靠帽、服装和大色块辨认，摊位的布边和接缝到了近景才突出。SproutHarbor采用同样的细节层级。阿芦的帽和口袋用几何保留剪影，毛流、染色起伏与织线用贴图承载。春日远景的踏脚石仍能读出高低，走近才看到沿石面展开的矿物纹。 [《风之繁华集市》市集实机图](https://www.storyofseasons.com/grandbazaar/bazaar/)

阿芦的毛发、帽布、浅色绒毛和围裙分别读取同一张 RGBA 贴图的一个通道。第一组 UV 决定毛流和布纹方向，第二组 UV 的第一维标出材质类型。纹理用线性导入，卡通光照在原有着色器上继续工作。石板则沿用地表贴图的 G 通道。逐像素比较确认，同一贴图的步道 R 和耕地 B 通道保留原有数据。Windows 构建中，阿芦的 256 × 256 DXT5 纹理带 9 级 mipmap，占 85.5 KiB。阿芦由 5,752 增至 9,654 个三角形。后续接货动画把原来的右臂拆为独立蒙皮，头、身体和右臂三个网格共用一个材质。农舍和地面分别增加 204 和 258 个三角形。 [阿芦的接货姿势](MarketMorning.md#让阿芦的爪碰到货物) [阿芦织物与毛发贴图](../Tools/make_aru_surfaces.py) · [石板纹理](../Tools/make_terrain_brush.py) · [Unity 线性纹理](https://docs.unity3d.com/cn/6000.0/ScriptReference/TextureImporterSettings-sRGBTexture.html)

第一版毛纹拉得太长，侧光下像木雕。缩短毛束、压低粗笔触的明暗，再让肩带贴合真实截面，模型在侧面转向时保留柔软的形状。在同一帧把纹理换成中性灰，共有 141,468 个屏幕像素的至少一个 RGB 通道变化达到 4/255。换回原贴图之后，全屏像素差为零。口袋剪影、针脚和帽檐在这两张图里都保留，近看还能从正式贴图读出毛流和布纹。正面图还用于定位帽檐和头部的穿插，最终加大了帽檐前缘并抬高帽身下口。 [同帧实机对照逻辑](../Assets/_Game/Validation/MarketCraftStudy.cs)

![同一个模型使用中性纹理和正式贴图的对照](Images/AruBrush.jpg)

## 出货箱、花箱与早市木牌

旧出货箱有大块纯色木板，顶盖贴着一块深色面表示投货口。新版把盖子按木板拆开，在开口处建出四面斜内壁和槽底。镜头从斜上方看时能看见槽的深度。箱侧加提环，角柱落地，原来的信号旗跟随待出货状态升降。花箱改成木架托起陶槽，泥面在卷边下面，六株花各有弯曲的花茎、叶片和杯状花瓣。早市木牌沿木料方向排纹理，背面有斜撑，纸张有卷角和浅色纤维。俯视镜头里先靠开口、陶槽边和木牌外形辨认用途，走近才读出纹理。这一细节层级可以对照同类游戏的官方截图。 [出货箱和花箱建模](../Tools/model_garden_props.py) · [早市木牌建模](../Tools/model_market_order.py) · [《Fae Farm》官方截图](https://faefarm.com/en-us/media/)

![出货箱同机位改造前后与花箱、木牌实机近景](Images/FarmPropDetail.jpg)

出货箱对照来自同机位、同尺寸和同一出货状态下的 Windows 1600 × 900 JPG。上排对照里的投货口从深色平面变为可见的凹槽，木纹沿各块板的长边展开。下排展示了摆放并重载后的花箱，以及开市时的告示牌。三件道具复用已有的一张 256 × 256 线性纹理，UV0 按木料走向展开，UV1 标记要读取木材、陶土或纸面细纹。每件主体各用一个材质槽。出货箱主体从 1,904 个三角面增至 2,622 个，花箱从 2,600 个降至 1,886 个，合计增加 4 个。独立的信号旗保持 424 个三角面。 [材质绑定](../Assets/_Game/Resources/SceneLooks.json) · [导入与交互检查](../Assets/_Game/Validation/DispatchAcceptance.cs)

## 夏雨里的蓝色油布帽

夏日雨景从木屋淡入时，农夫已经换上油布雨帽。当天转晴就重新戴草帽。任天堂的《集合啦！动物森友会》让玩家用季节搭配服装，SproutHarbor把服装变化接到自己的晴雨节奏中，给两分钟切片一个能从人物身上看出来的天气变化。[任天堂的季节穿搭说明](https://animalcrossing.nintendo.com/new-horizons/update-3-0/)

![同一场雨的草帽、米黄试样、蓝色雨帽，以及出门和收获实机](Images/FarmerRainwear.jpg)

雨帽用 Blender MCP 制作。前沿收短，留出看脸的角度，后沿下垂，围着帽口翻一圈边。帽顶用微微起伏的油布分片、压线和浅色针脚表现布料的厚度，侧边扣上加一点暖色。第一轮米黄试样在雨天和草帽仍接近。蓝色帽面配沙色滚边，在俯视机位下更容易认出角色换了穿戴。[可编辑 Blender 源文件](../ArtSource/FarmerRainHead.blend) · [制作与导出脚本](../Tools/model_farmer_rain_hat.py)

草帽版和雨帽版共用现有头部生成配方。Unity 读取当天实际天气，换掉头部 `MeshFilter.sharedMesh` 的引用，继续使用原来的转轴、材质和渲染器。头部三角形从晴天的 7,320 变为雨天的 5,832，材质槽都是一个。对照验收还踩到一个导入细节：FBX 的网格本地轴可能与玩家的向上方向不同，直接比 `bounds.min.y` 会误判安装位置。最终用头部变换把世界的向上和人物的横向转回网格局部，再沿这两个方向比较帽顶、下颌与帽沿。[生成共用头部](../Tools/model_harbor.py) · [换帽逻辑](../Assets/_Game/Scripts/FarmerRig.cs) · [Unity MeshFilter.sharedMesh](https://docs.unity3d.com/6000.0/Documentation/ScriptReference/MeshFilter-sharedMesh.html)

实机从春末预报夏雨开始，确认预报当天仍戴草帽，夏日 01 醒来戴雨帽。先预看一个晴天再读回雨天存档，雨帽恢复。拔萝卜过程中头部相对站姿转动了 83.4°，同一个头部网格跟过整段动作，最后实收一颗萝卜。第二天转晴并读档后重新戴上草帽。原始帧为 Windows 1600 × 900 JPG。[原生验收实现](../Assets/_Game/Validation/RainwearAcceptance.cs) · [晴雨、读档与拔菜验收日志](../Logs/Rainwear-Study.log)

两分钟切片用同一套雨具跑了暖光 Vibe 与斜照 Spec，分别在 120.02 秒和 120.01 秒完成。两档都在夏雨淡入后戴着蓝帽走过门前水洼。普通农场的连续过夜、晴雨切换和收获也通过了回归。[普通农场回归](../Logs/Rainwear-FarmRegression.log) · [暖光切片日志](../Logs/Rainwear-Showcase-Vibe.log) · [斜照切片日志](../Logs/Rainwear-Showcase-Spec.log)

可在主工程用 Windows 成品重跑晴雨换装和弯腰拔菜的验收。

```powershell
$stills = Join-Path $PWD 'Artifacts/Rainwear/Final'
$log = Join-Path $PWD 'Logs/Rainwear-Study.log'
& ./Builds/Windows/SproutHarbor.exe -harbor-check -harbor-slice -harbor-rainwear-check -harbor-stills $stills -force-d3d11 -screen-width 1600 -screen-height 900 -screen-fullscreen 0 -logFile $log
```
