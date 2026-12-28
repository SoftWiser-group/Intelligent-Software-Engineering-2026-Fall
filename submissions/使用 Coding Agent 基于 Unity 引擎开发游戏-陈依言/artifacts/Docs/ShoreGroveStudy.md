# 河岸柳树和赤杨

## 当前叶冠

![上版叶团与新版枝叶在相同机位下的实机图](Images/ShoreCanopy.jpg)

上版 Spec 的树团在全景里容易读，近景会露出几块连续的球面。这次把柳树改成沿弯枝下垂的细叶，把赤杨改成向外展开的阔叶，并在两者的枝端内侧补小叶。树冠保留大小不同的缝，农舍屋顶和早市棚布的轮廓能从树林前面分开，树影也能看见这些空隙。 [日常游玩镜头](Images/ShoreCanopyFarm.jpg)

Blender 先用三点曲线定每根枝条，在拐弯处画出枝条截面。叶根放在游戏真正绘制的两个截面之间，与相接的一段枝条共享摆动权重。叶尖的权重逐渐加大。URP 的颜色、深度和投影通道调用同一段已有的植被风函数。树冠可见轮廓变动时，地面上的叶影随它移动。

每片叶有中脊和薄边。着色法线主要朝向整片冠层的外侧，再混一点单叶的朝向。原图里的蓝绿冷面和浅色亮面因此能在多片叶子之间连起来。遮光与透光强弱分别由真实的叶片轮廓和顶点 Alpha 决定。SproutHarbor在已有植被材质中沿用这两类输入。Crytek 的植被技术分享也把枝叶弯曲与薄叶逆光作为不同的数据来处理。 [枝叶配方](../Tools/GroveStudy/Sprays.py) · [风动着色](../Assets/_Game/Shaders/BorderPlantWind.hlsl) · [Crytek 植被技术分享](https://developer.nvidia.com/gpugems/gpugems3/part-iii-rendering/chapter-16-vegetation-procedural-animation-and-shading-crysis)

~~~python
envelope = (leaf_vertex - crown_center).normalized()
lighting_normal = (envelope * .76 + leaf_normal * .24).normalized()
~~~

原脚本会按冠层高度稍微压低第一项的 Y 分量，并把单叶法线转到与冠层外向一致的半球。随光转向的整体树冠和小片折叶都能保留可辨认的明暗。

### 原生实机和性能

| 七棵装饰树 | 上版叶团 | 当前枝叶 |
| --- | ---: | ---: |
| 三角形 | 20,302 | 22,738 |
| 材质槽 | 每棵 1 个 | 每棵 1 个 |

在 Intel Iris Xe、D3D11、原生 1600 × 900，以同一农场镜头交错测试旧树冠与新树冠。晴雨各六对，每次取 61–64 帧有效 GPU 时长。每轮取中位数再进行配对相减，差值中位数是晴天 **−0.47 ms**、雨天 **+0.15 ms**。各轮有正有负，数值用于记录本机该机位的整帧开销。 [逐轮测量](Measurements/ShoreCanopy-timings.csv)

在逆光机位把透光从关闭切到开启再恢复关闭，有 79,370 个像素至少一个通道改变 3/255，恢复前后的差异像素为零。七棵树都通过材质和岸景倒影检查。三棵可采摘果树的网格引用在切换方案时保持一致。 [实机验收](../Assets/_Game/Validation/HarborLightStudy.Grove.cs)

首版接入尝试扩展通用着色器，触发了大批着色变体重编。正式版把枝叶数据直接交给已有植被材质，最终 D3D11 的通用材质前向像素着色阶段复用了本地缓存中的全部 648 个变体。课程实验仍保留下方的两组独立首版。当前默认叶冠属于实机复查后的改造版本。

## 首轮方案记录

农场的三棵果树负责采摘，河岸七棵装饰树负责给房屋和摊位提供背景。原先两处共用层叠树冠，离远看几乎是一排同样大小和颜色的绿团。现在用偏冷的下垂柳树、偏暖的低宽赤杨和果树组成三种轮廓。让枝叶之间留出空隙，棚布、屋顶和远处水面能在俯视镜头里分开。《星布谷地》的官方商店图和任天堂的岛屿造景示例用来观察全景里的植物轮廓与留白。《原神》GDC 演讲提供的是场景与整体风格共同设计的参考。[《星布谷地》官方商店图](https://play.google.com/store/apps/details?id=com.HoYoverse.Planet) · [任天堂岛屿造景](https://play.nintendo.com/news-tips/tips-tricks/animal-crossing-new-horizons-discover-tips/) · [《原神》GDC 演讲](https://gdcvault.com/play/1027539/-Genshin-Impact-Crafting-an)

## 同一道资产题，两种委托

两名独立的子智能体用同一档模型。两份答案给的是可执行的 Blender Python 配方。Unity 里对比时使用同一批树位、光照、风相位、相机和材质，木材、叶片、软投影与水岸反射共用项目原有管线。

| 项目 | Vibe | Spec |
| --- | --- | --- |
| 给代理的任务 | 给农场画出弯向水面的柳树和低宽、亲切的赤杨。叶团柔和，从游戏镜头读得出来，控制开销。 | 明确两种轮廓的高度和横向范围，限制叶冠三角形数，要求不透明封闭簇、叶片色阶、露出树杈和约 160 像素宽时可读。 |
| 第一版怎样构造 | 固定随机种子布置椭圆叶团，柳树的叶子像坠饰，赤杨的叶团绕树心展开。 | 沿高度分层，用倾斜和不规则边缘组织大团，给下垂叶簇和树枝留空。 |
| 实机后怎样调整 | 保留首版冠形用于比较，两版共享改良的树干。 | 把首版清晰的顶色分界改成逐顶点过渡，让相邻大团更连贯，在柳枝下沿和赤杨的外缘补上真正有形状的折叶。 |

首轮 Spec 能区分两个树种，整齐的颜色边界让顶部看起来像硬盖子。与正常游戏相同方向的相机拉近后，这个问题比在 Blender 单看剪影时明显。首轮上线时使用调整后的 Spec。柳树重心向一侧偏，赤杨的枝干更早分叉，颜色和阴影有连续过渡。Vibe 的叶团较规整，读形轻松，保留给同题复测。[Vibe 叶冠配方](../Tools/GroveStudy/Vibe.py) · [Spec 叶冠配方](../Tools/GroveStudy/Spec.py) · [两种枝干和导出](../Tools/model_shore_grove.py)

## 从 Blender 到 Unity

先把叶簇做成封闭网格，用一条沿环绕角度变化的轮廓控制它的鼓起和凹陷。每簇再把浅绿、叶色和暗绿分配到顶点。重叠的大团提供远景轮廓，靠外的小片折叶提供近景细节。树干仍使用已有的木纹 UV。这样一棵树用一个材质槽接收灯光和投影，树冠也可以随现有顶点风摆动。[可编辑 Blender 源文件](../ArtSource/ShoreGrove.blend) · [冠层风](../Assets/_Game/Shaders/Canopy/CrownMotion.hlsl)

```python
profile = max(.012, cos(latitude)) ** .83
scallops = .107 * sin(3 * angle + phase) + .046 * cos(5 * angle - phase)
edge = profile * (1 + scallops * profile)
```

Unity 导入后，程序给四张装饰树网格添上与果树一致的附着顶点流，把权重设为零。每个装饰树节点评估自己的叶片坐标，沿用同样的风和季节颜色。切模型时只替换现有渲染器上的网格，所以保持原树位、树根碰撞、投影、河面反射和前景淡出登记。新增一棵现有树种只需在布局里添一项位置、朝向和大小。[河岸树布局](../Assets/_Game/Resources/ShoreGrove.json) · [共享网格加载](../Assets/_Game/Scripts/HarborGrove.cs) · [装饰树与果树的网格选择](../Assets/_Game/Scripts/HarborOrchard.cs)

## Windows 实机

![同一机位的原有树冠、Vibe 与 Spec，包含农场全景和河岸近景](Images/ShoreGrove.jpg)

固定晴天和雨天的农场相机。近景能看到柳树细长的下沿、赤杨较宽的叶层，以及两种枝干的区别。左边果树继续用原来的层叠冠形和果实位置。实机检查了三棵可采摘果树的网格引用，也逐一检查七棵装饰树仍为单材质槽、参与水岸倒影。[像素取样](Measurements/ShoreGrove-frames.csv) · [实机检验](../Assets/_Game/Validation/HarborLightStudy.Grove.cs)

| 形状 | 七棵装饰树总三角形 | 晴天 GPU 配对差 | 雨天 GPU 配对差 |
| --- | ---: | ---: | ---: |
| 原有层叠冠形 | 33,460 | 基线 | 基线 |
| Vibe | 16,138 | +0.07 ms | −0.59 ms |
| Spec 首轮版 | 20,302 | −0.09 ms | −0.28 ms |

首轮 Spec 的七棵装饰树合计减少约 **39%** 三角形。帧时来自 Intel Iris Xe、D3D11、原生 1600 × 900。晴雨各六轮，每个方案每轮取 62 至 64 帧有效 GPU 时长。先对每轮的中位数相减，再对轮次取中位数。整帧还在绘制水面、植被阴影和其余场景，帧时变化比三角形数量的变化小。选型主要依据枝干和叶团在游玩镜头里的形状。雨天测试复用了原有雨滴、湿路和反射。[逐轮帧时](Measurements/ShoreGrove-timings.csv)

```powershell
.\Tools\BuildWindows.ps1
.\Builds\Windows\SproutHarbor.exe -harbor-grove-study -force-d3d11 -screen-width 1600 -screen-height 900 -screen-fullscreen 0 -harbor-stills "Artifacts/GroveStudy/Local" -logFile "Logs/GroveStudy-Local.log"
```
