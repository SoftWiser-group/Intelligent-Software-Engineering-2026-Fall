# SproutHarbor的庭院布置

阿芦开摊后出售木花箱、木长椅和庭院灯。钱和家具一起写进农场存档。竹篮里选「摆放」后，鼠标上的模型就是要摆的那件家具。按 R 转 90 度，按 G 在网格对齐和自由摆放之间切换。走近并面向家具时，可以按 E 把它收回。 [家具目录](../Assets/_Game/Resources/GardenFurniture.json)

《动物森友会》把收集家具和室外布置连了起来。《星布谷地》的官方介绍也把打理和布置家园放在同一套生活循环里。SproutHarbor取的是这个循环。玩家能用耕作、料理和早市赚到的钱改变院子，再在季节变化或入夜后看结果。 [任天堂的室外布置介绍](https://animalcrossing.nintendo.com/new-horizons/explore/) · [《星布谷地》官方玩法介绍](https://planet.hoyoverse.com/en-us/news?detail=167105)

## 同一套家具怎样接进不同系统

每件家具在存档里是一条记录，含种类、是否摆出、坐标和朝向。同款长椅可以买两把，收回其中一把只更新那条记录。老存档里的花箱字段首次读入时转成一件家具，保留原坐标和角度，也继续随季节换花。 [存档与目录代码](../Assets/_Game/Scripts/GardenFurniture.cs)

预览先算出一块跟朝向一致的占地。家具要完整落在允许布置的草地里，门前石板路另外留为空地。通过这一步后，再检查世界里已有的家具、固定物件和玩家。正式模型用相同尺寸的实体碰撞体。这样放下去的长椅会挡住角色，收回后就能走过去。 [摆放与物理检查](../Assets/_Game/Scripts/HarborWorld.Garden.cs)

```csharp
var half = definition.footprint * .5f;
if ((turn & 1) != 0)
    half = new Vector2(half.y, half.x);

return GardenCatalog.Current.Allows(point, half) &&
    !Physics.CheckBox(
        point + definition.ColliderCenter,
        definition.ColliderSize * .5f,
        Quaternion.Euler(0, turn * 90, 0),
        Physics.DefaultRaycastLayers,
        QueryTriggerInteraction.Ignore);
```

长椅和庭院灯的 Blender 源文件放在同一间工作室。长椅用了木纹方向随板条走的刷纹 UV，靠背和扶手有独立的倒角与连接件。庭院灯是搪瓷外壳、金属边和磨砂灯罩。夜间由已有的昼夜系统调节灯罩自发光，短程点光源照亮旁边的长椅、花箱和地面。庭院灯不开附加阴影贴图，随「夜间灯光」选项一起开关。长椅是 806 个三角形，庭院灯是 544 个。 [Blender 源文件](../ArtSource/CourtyardFurniture.blend) · [模型生成脚本](../Tools/model_courtyard_furniture.py) · [夜灯共享代码](../Assets/_Game/Scripts/HarborPracticalLighting.cs)

![庭院灯在夜间把花箱边缘、长椅和门阶照亮，石板路留空](Images/CourtyardNight.jpg)

## 两种 Coding Agent 委托

两个子代理用相同模型、相同输入输出接口，各自完成从鼠标位置选出家具落点的代码。两份实现共用同一个庭院、家具占地、碰撞判定和验收路线。

| 委托 | 实现 |
| --- | --- |
| 自然语言 Vibe | 目标是让家具跟手，靠近其它家具时能看清最终落点。交付方案是 0.25 米网格，中心被挡时搜索含对角方向的邻格，辅助半径 0.30 米 |
| 详细规格 Spec | 提前写明 0.28 米网格、半格舍入、稳定的等距顺序和最多五次检查。交付方案按距鼠标由近到远尝试中心和四个正交邻格，辅助半径 0.32 米 |

程序对同一片屋旁草地采了 253 个指针位置。两种算法都拿相同的庭院灯试摆，周围有已摆家具和给石板路留的通道。所有检查数据来自实际 Windows 玩家。 [自然语言实现](../Assets/_Game/Scripts/GardenAimVibe.cs) · [详细规格实现](../Assets/_Game/Scripts/GardenAimSpec.cs) · [实机抽样代码](../Assets/_Game/Validation/GardenAcceptance.cs)

| 指标 | 自然语言 | 详细规格 |
| --- | ---: | ---: |
| 找到合法落点 | 70 | 79 |
| 候选位置检查总数 | 990 | 709 |
| 单个指针位置的最多检查数 | 6 | 5 |
| 放下时与指针的平均距离 | 0.162 米 | 0.161 米 |

正式版选择 0.28 米方案，它覆盖的落点多了 9 个，候选检查少了约 28%，平均偏移接近。G 保留直接按指针放置的自由度。这个比较里网格大小、邻点范围和检查顺序同时改变，数据反映的是两份实现的综合表现。

同机位实拍曾显示长椅压住门前踏石，早市回归也暴露了收回旧花箱会抢走门口的 E。最终给石板路留出了无家具通道，门口继续优先进屋。两种算法用同一条实机路线复跑。先买两把长椅和一盏灯，旋转放置，尝试占用旧花箱的位置，取消预览，切到自由摆放，最后收回其中一把并重开。夜灯检查覆盖了白天熄灭、夜间点亮和菜单开关。

在主工程构建后可用 `Tools/TestGarden.ps1 -Stills` 复跑。它会准备独立的旧版存档，跑两种摆放流程和一次冷启动。两张 1600 × 900 的 JPG 用 Windows 玩家内的 URP 主相机输出到 `Artifacts/Courtyard`。运行日志进入 `Logs`。 [实机脚本](../Tools/TestGarden.ps1) · [Unity 相机渲染请求](https://docs.unity3d.com/6000.0/Documentation/ScriptReference/Rendering.RenderPipeline.SubmitRenderRequest.html)
