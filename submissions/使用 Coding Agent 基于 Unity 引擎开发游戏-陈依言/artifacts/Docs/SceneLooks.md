# SproutHarbor农场的四种画风

芽湾绘本和海岸日光各自配置了暗部、中间调和高光的颜色，可在[实机调色对照](SceneColorGrade.md)里查看同机位晴雨与夜间的结果。

点击游玩界面右上方的「画风」，可以直接选中一项，并留在菜单里看环境即时变化。按 F4 可在游玩中依次切换，重开游戏后恢复上次选择。F2 仍用于观察基础光照，F3 仍可单独比较果树的三种细节画法。选择全场画风时会开启完整着色。

## 参考画面和本项目的取舍

鹰角《明日方舟：终末地》的官方实机与开发者访谈给出了两类观察点：人物、环境的大色块在阴影中仍可辨别，金属和织物在转动镜头时呈现不同的光泽。学院工程用独立参数处理玻璃与织物，并给头脸保留经过控制的受光形状。SproutHarbor借用材质分工的思路，将参考落实到现有小屋窗、锅、工具、衣物和水面。角色造型、农场几何与工程自己的低模绘本资产保持一致。[官方幕后美术访谈，约 7:35 起](https://www.bilibili.com/video/BV1t9gQ6WEsw/?t=455) · [《终末地》官方网站](https://endfield.gryphline.com/en-us) · [Apple Developer 开发者访谈](https://developer.apple.com/news/?id=cpt08xv8) · [学院项目的研究与源码入口](../../StartorchAcademyRPG/Docs/EndfieldRenderingResearch.md)

米哈游的 GDC 演讲从角色、场景和执行方式讨论《原神》的动画开放世界。SproutHarbor的参考重点是明暗块的分界、阴影颜色以及前后景统一，保留鲜艳作物和人物的清楚轮廓。各项参数都以这座农场的实机画面校准。[米哈游 GDC 演讲](https://www.youtube.com/watch?v=-JFyAdI_rO8)

## 同一座农场的四种光照与材质

![四种画风下的农场全景与灶台近景](Images/SceneLooks.jpg)

| 游戏中的名称 | 人物、场景和材质 | 河面 |
| --- | --- | --- |
| 芽湾绘本 | 暖色晨光、柔和阴影，树冠保持原有手绘笔触 | 青绿的浅岸和零星短碎光 |
| 终末地 · 工业日光 | 中性亮面、蓝灰阴影；窗玻璃反射环境，搪瓷锅与门把各自读得出光泽。脸、手和成熟果保留暖色 | 较深的灰蓝水体，岸边偏灰青，宽波起伏 |
| 原神 · 晴空漫游 | 亮面偏暖、背光偏蓝紫，明暗分界更利落。把草地和道路分开调色后，屋顶暖色仍然清楚 | 深蓝主河道和明亮浅水，碎光随波脊出现 |
| 鸣潮 · 海岸日光 | 侧上方暖光、偏冷的远景。帽檐下，眼线清晰，脸颊有轻微明暗起伏。木材、窗玻璃与搪瓷各有表面质感 | 视线与水面的夹角越小，天空反射越强。日光沿波脊形成细碎亮点 |

四套预设使用同一个 URP 场景。配置里分别记录主光、阴影色、分界软硬、材质反光、水色、水纹和远景淡化。切换时集中更新这些参数。角色、灶台和果树继续使用原来的模型、碰撞和交互。表面涂色按模型、节点与作者顶点色匹配；人物衣服和锅里食物可以和亮金属共用一张网格，仍保留自身的漫反射。[画风配置](../Assets/_Game/Resources/SceneLooks.json) · [场景接线](../Assets/_Game/Scripts/HarborSceneLooks.cs) · [材质反光实现](../Assets/_Game/Shaders/HarborSceneLook.hlsl)

## 鸣潮参考的海岸日光

库洛在开发者访谈中提到，他们保留动漫画面的渐变与色块，同时为角色单独设计受光，让脸在复杂环境中依然可读。SproutHarbor借用了这个取舍。农夫仍是原来的 Q 版造型，写实感来自光线落在物体上时表现出的方向、距离和材质差异。[库洛开发者访谈](https://www.unrealengine.com/developer-interviews/exploring-the-post-apocalyptic-charm-of-asg-open-worlds-in-wuthering-waves) · [库洛 Unreal Fest 技术分享](https://www.docswell.com/s/EpicGamesJapan/58W89L-UE_UFT2025_KUROGAMES#p39)

![Windows 实机的绘本与海岸日光，同机位全景和帽檐下的角色近景](Images/WutheringCoast.jpg)

- **阳光和远景。** 切换预设会转动场景里的方向光，因此房屋和农夫的投影也跟着转向。低频变化的云影压低直射光，远景随深度逐渐接近灰蓝色。近处的道路和作物仍保留固有色。
- **帽子下的脸。** 全脸一起补亮，会把脸颊照成一整块。这里用皮肤标记、表面法线和光向控制补光，暗侧留一点暖色，深色眼线保留对比。两轮固定近景使用同一批 3,245 个皮肤像素测量，亮度第 10 至第 90 百分位从 166–169 变为 137–169（满量程 255）。亮端几乎没动，脸颊恢复了从亮到暗的转折。
- **表面纹理和反光。** 一张 128 × 128 的平铺图分别存墙面颗粒、木纤维和地表纹理，按材质取一个通道。皮肤和玻璃跳过这次读取。搪瓷锅的反光宽，玻璃随视角变化更明显，木门以漫反射为主。转镜头时，这些差别比统一调亮高光更容易辨认。
- **河面。** 波面法线决定能反射到哪个方向的天空，菲涅耳项决定能看见多少反射。太阳高光还要受到波峰位置限制。第一轮的两处固定水域相差 58 个亮度级，调小太阳反射范围和强度后相差约 1 级，保留了沿波纹走的细碎亮点。水面的环境反射来自天空与地平线颜色。

下面这段取自水面着色器，展示同一个波面法线怎样同时决定反射的强度与方向。正对水面时能看到更多水体颜色，掠视水面时能看到更多天空。[完整水面着色器](../Assets/_Game/Shaders/HarborWater.shader)

```hlsl
half nv = saturate(dot(normalWS, view));
half F = .0204h + .9796h * Pow4(1-nv) * (1-nv);
half3 reflected = reflect(-view, normalWS);
```

沿用原有 URP 绘制流程，新增光照在物体与水面的着色器内完成。同一台 Intel Iris Xe 上，以 1600 × 900 轮换测量四种画风，每轮每种采 24 帧。海岸日光四轮的整帧 GPU 中位数依次为 6.74、6.38、7.86、7.00 毫秒。四轮中位数为 **6.87 毫秒**，与绘本的同轮差值中位数约为 −0.11 毫秒，小于轮间波动。[明暗与 GPU 取样](Measurements/WutheringCoastReadback.csv)

可以用 `python Tools/SceneLookStudy/CoastMaterials.py` 单独复测。在同一玩家、同一帧依次关闭云影、人物补光、水面反射和材质响应，再打开各项并检查像素能否恢复。地块、脸颊、水面和喷灌器的 16 组取样均恢复到原帧。[各材质的开关结果](Measurements/WutheringCoastMaterials.csv)

## 农舍和院路的模型与纹理

![农舍改造前后的实机近景、门窗与日常游玩机位](Images/CottageDetail.jpg)

《集合啦！动物森友会》的官方岛屿画面里，土路、石路和砖路能把院子、果园与可行走的路线区分开。SproutHarbor沿用了这个视觉层次：走远先读红瓦、青门和浅色小路，走近再看瓦片压住的下沿、窗台的厚度和沿木料生长的木纹。农舍门前的六块踏石顺着原有土路渐渐收小，路缘的碎石更疏。[任天堂的岛屿实景](https://animalcrossing.nintendo.com/new-horizons/explore/)

**模型负责轮廓和投影。** 两侧屋面各有六排错缝的陶瓦，每片留有厚度。屋脊分节，檐下的梁伸到墙体外，门窗和基座各有自己的前后层次。各片瓦在 Blender 里能单独选取边环，从导出到游戏仍是一张网格、一份材质。农舍从 2,530 增至 6,994 个三角形，草地与小路合用的网格从 7,532 增至 8,680 个三角形。门阶、碰撞和出货交互沿用既有的位置。[农舍制作脚本](../Tools/model_cottage_detail.py) · [院路制作脚本](../Tools/model_farm_lane.py) · [可编辑的 Blender 场景](../ArtSource/HarborWorkshop.blend)

**纹理负责近处的材料差异。** 一张 256 × 256 平铺贴图的三个通道分别存木材纤维、陶瓦烧色和石灰抹面。第一组 UV 顺着每根木料和每坡瓦的方向排，第二组 UV 在每个面上标记材料类别。农舍在原有着色器里采样一次，叠到各面的固有色上。玻璃和黄铜使用各自的反射。缩远时由 mipmap 滤掉小颗粒，常规镜头中可辨认的是成排瓦片和檐口。[纹理生成器](../Tools/make_cottage_surfaces.py) · [着色器](../Assets/_Game/Shaders/HarborPaint.shader)

第一轮里，亮处灰泥的深斑抢过了窗框。降低木纹和灰泥对固有色的影响后，同一块墙面相邻像素的平均亮度差从 1.403 降到 0.953，木门从 1.278 降到 1.104（满量程 255）。窗玻璃和踏石逐像素相同。最终近景独立关闭纹理时，236,521 个像素至少有一个通道改变 4 级，恢复开关后整帧逐像素一致。

所有对照在 1600 × 900 Windows 试玩版采集。院落全景和门窗采用旧版归档帧，农舍近景用旧模型补拍，同机位的新旧几何都能直接比较；这张补拍中的旧模型没有旧版通用表面噪声。定量纹理测试使用同一模型，只开关贴图效果，随后恢复原状态。[同机位分析工具](../Tools/SceneLookStudy/CottageDetail.py) · [像素取样](Measurements/CottageDetail.csv)

在 Intel Iris Xe / Direct3D 11 上按 1600 × 900 测量，正式版海岸日光四轮的整帧 GPU 耗时中位数分布在 6.36–13.63 毫秒，四轮中位数为 9.80 毫秒。机器上各轮波动较大，这组记录只描述运行范围。几何和采样方面，农舍仍用一份网格和一份材质，院路沿用草地网格，没有新建渲染器。[分轮 GPU 记录](Measurements/CottageDetailGpu.csv)

### 调色为什么不能只看全景

第一轮工业风把农夫肤色一并压灰。以原绘本帧的暖皮肤区域固定取样，3,245 个像素的平均红蓝差，在绘本、第一轮工业、最终工业中分别是 **94.29、19.28、86.94**。晴空版则出现了大片偏黄的草地；同一片草地的平均黄蓝差从第一轮 **101.30** 调到最终 **63.89**，绘本为 **74.00**。这里的参照是SproutHarbor模型本身的固有色。没有把这些数字当成对原作相似度的评分。[两轮调色局部图](Images/SceneLookColorReview.jpg) · [校色测量](Measurements/SceneLookColorReview.csv)

### 如何验证真的改变了材质

工业画风保持不变，同一帧只关闭金属反射或只关闭玻璃反射。关玻璃后，小屋窗上取样的 2,809 像素全部变化，RGB 平均绝对差为 10.33/255。关金属后，锅身固定的 625 像素全部变化，均差为 **15.57/255**。第一版锅身正面的均差只有 2.33，最大差 3/255，未达到原定判据；保留同一位置与门槛，只给搪瓷色块增加随观察角度变化的宽环境反光后通过。木门和农夫脸在这两种反射开关下逐像素一致。图中的差异格放大六倍以便定位，数值来自原始帧。[相同材质的开关实机图](Images/SceneLookMaterials.png) · [原始材质取样](Measurements/SceneLookMaterials.csv)

### 进入游戏能否自由来回切换

固定全景和近景依次切换四种画风，然后回到绘本，检查整张世界画面的恢复结果。普通游玩验收在 1600 × 900 与 640 × 360 两种窗口操作实际菜单并检查 F4。四种选择分别经过保存、退出和重启读取。对比新增海岸日光前后的 20 张旧画风帧，17 张逐像素相同，另 3 张共有 6 个像素的单通道相差一级。[实机设置菜单](Images/SceneLookMenu.jpg) · [画面取样表](Measurements/SceneLookRegions.csv) · [普通游玩验收](../Assets/_Game/Validation/HarborAcceptance.cs)

在主工程运行 `Tools/BuildWindows.ps1`、`Tools/SceneLookStudy/Run.ps1` 可重建两组同机位画面。验收通过后，`Artifacts/SceneLookStudy` 中的原帧、遮罩和差异图保留为 PNG 或经逐像素校验的无损 WebP，均可直接复算。浏览用的两张拼图输出为 `scene-looks.jpg` 和 `finish-materials.jpg`。运行 `Tools/TestWindows.ps1 -LookPreferences` 可检查每种画风跨启动的保存和恢复。早期三种画风各采三轮、每轮 24 帧，原始记录也保留供复查。[GPU 采样](Measurements/SceneLookGpu.csv)

## 夏雨中的近景与远景

两分钟切片的夏雨里，草帽、木箱和湿地原先会一起蒙上一层灰。正交镜头常驻在拍摄主体约 20 米之外，画面大小由 `orthographicSize` 决定。海岸日光在雨天的旧雾起点却只有 11.4 米，贴脸特写和全景都从相机位置累加了一段雾。[Unity 正交相机](https://docs.unity3d.com/6000.0/Documentation/ScriptReference/Camera-orthographicSize.html) · [SproutHarbor镜头构图](../Assets/_Game/Scripts/HarborWorld.cs)

固定镜头、作物、季节、雨滴和植被相位，用同一个 URP 相机拍摄原版、整体降低雾强、按画面中央地面重设起点三个方案。整体降低雾强可以找回一部分衣服和田垄的对比，同时会把远处一起擦淡。新版从画面中央地面后 0.75 米开始，在中央地面后 9 米达到预设上限。Decima 的 SIGGRAPH 分享用雾来表达不同天气里的远近关系，Unreal 的高度雾也把起点与最大遮盖强度分开控制。SproutHarbor沿用这个调节思路，按自己的下俯正交镜头确定起点。[Decima 大气渲染分享](https://www.advances.realtimerendering.com/s2017/DecimaSiggraph2017.pdf#page=27) · [Unreal 雾起点和强度](https://dev.epicgames.com/documentation/en-us/unreal-engine/exponential-height-fog-in-unreal-engine)

![原版、整体减雾和新版的夏雨田间全景及门前近景](Images/SummerRainHaze.jpg)

| 海岸日光 · 农田镜头 | 原版 | 整体降至 55% | 新版 |
| --- | ---: | ---: | ---: |
| 中央地面的雾色混合比例 | 18.60% | 10.23% | 0.00% |
| 沿视线再往后 8 米的混合比例 | 38.83% | 21.36% | 40.27% |
| 相对同帧关闭雾时，亮度变化至少 5/255 的像素 | 500,040 | 290,277 | 44,194 |

表中的比例取自相机位置和材质使用的混合曲线。像素数量则来自实机读回。把相机沿原视线倒退 4 米，保持正交尺寸与朝向。原版在中央地面的雾色比例升到 29.99%，新版仍是 0.00%，后移 8 米的取样仍是 40.27%。真实画面也对照了这个偏移，同阈值下新版有 44,205 个像素受到雾影响，和原机位相差 11 个像素。[同帧记录](Measurements/RainHaze-frames.csv) · [相机倒退检查日志](../Logs/RainHazeStudy.log)

渲染每个雨天机位前，用镜头高度除以视线向下的分量，算出中心射线碰到地面的深度。把原来传给材质的雾起点换成这个深度加 0.75 米。木屋、角色、树和河水现有的混色着色使用同一个参数，雨丝、湿土和水纹仍在自己的材质里绘制。[雾参数发布](../Assets/_Game/Scripts/HarborSceneLooks.cs) · [现有材质混色](../Assets/_Game/Shaders/HarborSceneLook.hlsl) · [Unity 相机渲染回调](https://docs.unity3d.com/6000.0/Documentation/ScriptReference/Rendering.RenderPipelineManager-beginCameraRendering.html)

Intel Iris Xe、D3D11、原生 1600 × 900 下，每个机位采六对，交替使用原版先跑或新版先跑，每段收集 63 至 64 个不同的引擎帧时间戳。新版相对原版的整帧 GPU 时间配对增量中位数，在农田是 **−0.006 ms**，在河岸是 **+0.081 ms**。六对的范围分别是 −0.248 至 +0.165 ms、+0.030 至 +0.276 ms。原版是在验收回调中替换同一组雾参数，CPU 列保留为整帧参考。这组帧时反映的是本机这两个固定机位。[原始配对计时](Measurements/RainHaze-timings.csv)

四种画风和三个光影档共通过 12 种晴雨往返检查。暖光 Vibe 与斜照 Spec 分别在 120.00 秒、120.02 秒完成两分钟路线，都从海岸日光的夏雨切回芽湾绘本。近处的水洼脚步纹和新苗在两档都出现。日常农场也通过雨天积水、檐水、浇地和读档检查。[普通农场验收](../Logs/RainHaze-FarmRegression.log) · [画风切换日志](../Logs/RainHaze-LightingRegression.log) · [暖光切片](../Logs/RainHaze-Showcase-Vibe.log) · [斜照切片](../Logs/RainHaze-Showcase-Spec.log)

用主工程成品可以复测固定机位的三种雾。

```powershell
$stills = Join-Path $PWD 'Artifacts/RainHaze'
$log = Join-Path $PWD 'Logs/RainHazeStudy.log'
& ./Builds/Windows/SproutHarbor.exe -harbor-slice -harbor-light-study -harbor-rain-haze-study -harbor-stills $stills -force-d3d11 -screen-width 1600 -screen-height 900 -screen-fullscreen 0 -logFile $log
```
