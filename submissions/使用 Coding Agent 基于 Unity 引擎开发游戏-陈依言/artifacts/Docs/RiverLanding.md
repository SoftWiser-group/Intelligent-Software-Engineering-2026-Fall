# 早市河岸的实机打磨

商用二次元场景的完成度来自场景构图、各类资产的造型和光照表现一起设计。《原神》的 GDC 分享把场景设计和制作流程放在同一套美术目标下。《鸣潮》开发者介绍了场景的冷暖对比、底色渐变及角色光照如何配合使用。SproutHarbor借用的是这些制作思路，按现有 Q 版角色和俯视镜头设计河岸。 [米哈游 GDC 分享](https://www.gdcvault.com/play/1027539) · [库洛开发者访谈](https://www.unrealengine.com/developer-interviews/exploring-the-post-apocalyptic-charm-of-asg-open-worlds-in-wuthering-waves)

![海岸日光画风中，改造前后的同机位实机截图](Images/RiverLandingCompare.jpg)

## 路怎么接到水边

旧版的草地、摊位、鱼箱和钓位分散在画面上，岸边土坡的截面也比较均匀。现在用不规则踏石把早市、鱼箱正面和钓点串起来。紧靠小路的地面用顶点颜色从磨浅的泥土过渡到原本的草色，几簇野花让拐弯处有可辨认的轮廓。较高的香蒲布在钓点两侧，鱼漂所在的水域保持开阔。

岩块按大小与角度成组布置，Blender 用已有坡面的三角网格确定每块岩石的埋深。岩石顶部、接近水线的侧面和靠陆一侧的苔色用连续顶点色表达。绿植落地前再探测岩面高度，树叶风场的权重从根到尖逐渐增加。岩石复用土石材质的纹理与雨天受光，植被沿用现有风、季节和夜间参数。两个网格都可以进入原有的平面倒影。 [Blender 生成脚本](../Tools/model_river_landing.py) · [可编辑河岸资产](../ArtSource/RiverLanding.blend) · [Unity 材质绑定](../Assets/_Game/Resources/SceneLooks.json)

## 实机帧时

Windows 和 Intel Iris Xe，D3D11，原生 1600 × 900，渲染比例 1.00。用同一台游戏相机固定机位、姿势和时间，两轮交错先后顺序，每种天气各取四组，每组 64 帧。表格使用各组 GPU 中位数再取中位数。

| 海岸日光 | 改造前 | 改造后 |
| --- | ---: | ---: |
| 晴天 | 10.01 ms | 10.85 ms |
| 雨天 | 10.60 ms | 11.31 ms |

当前增加 **两个网格、5,442 个三角形**。阴影和倒影在已有流程中绘制。晴天和雨天的 GPU 中位帧时分别增加约 0.84 和 0.70 毫秒，结果对应这台机器和固定机位。 [分轮计时](Measurements/RiverLanding-timings.csv)

验证覆盖绘本农场全景、海岸日光近景、夏雨和夜间，逐组固定相机与光照做对照。石板与植被是场景渲染，原有岸边可行走区域沿用现有碰撞。普通农场、早市路线、牧场和钓鱼捐展都用同一 Windows 试玩包验证。 [实机检查](../Assets/_Game/Validation/HarborLightStudy.RiverLanding.cs)

在主工程构建后可用下面的命令复拍，结果是原生分辨率的 JPG。

~~~powershell
./Tools/BuildWindows.ps1
$stills = Join-Path $PWD 'Artifacts/RiverLanding'
$log = Join-Path $PWD 'Logs/RiverLanding.log'
& ./Builds/Windows/SproutHarbor.exe -harbor-river-landing-study -force-d3d11 -screen-width 1600 -screen-height 900 -screen-fullscreen 0 -harbor-stills $stills -logFile $log
~~~
