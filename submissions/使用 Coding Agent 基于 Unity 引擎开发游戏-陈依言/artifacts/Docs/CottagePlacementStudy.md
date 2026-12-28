# 河畔小屋的布置与通行

## 从农场走进屋里

在门口按 E，选「进屋」。第一次来会收到一把藤编椅，开市后还能买木茶桌。按 B 打开竹篮，选择家具后可以随鼠标移动、旋转和放下它。靠近并面向家具按 E 收回。床边可以换衣或休息到次日，门槛朝外按 E 回庭院。室内位置与室外位置分别存档。旧档中已经放好的花箱会留在原地。

家具能跨室内外自由布置是《集合啦！动物森友会》的生活玩法之一。《星布谷地》也把在自己的小星球上建立家园作为生活模拟的一部分。SproutHarbor把这些参考落到了竹篮、早市和农舍的日常动线上。[任天堂家园布置介绍](https://animalcrossing.nintendo.com/new-horizons/create/) · [《星布谷地》官方介绍](https://planet.hoyoverse.com/en-us/news/detail/167317)

![SproutHarbor小屋日间，Windows 1600 × 900 实机](Images/CottageInterior.jpg)

## 画面与声音

Blender 源档含切开的室内、藤编椅和木茶桌。木纹、布纹和墙面接入SproutHarbor原有的 URP 绘本材质，室内取景留出完整的房间轮廓。沿用昼夜变化，书柜上的台灯用一盏有范围的点光，加上由昼夜控制的灯罩辉光。台灯无需额外阴影图，走回庭院后整间室内停用。[Blender 源档](../ArtSource/CabinInterior.blend) · [室内配置](../Assets/_Game/Resources/CottageLayout.json) · [取景与灯光](../Assets/_Game/Scripts/HarborCottage.cs)

木板脚步在脚掌落地时触发，轮换三段短采样。通过门槛和家具合法落地时各有独立的声音，两项分别轮换两段采样。通过「操作 → 音效」统一开关。可以在音效目录里给同一事件增减采样。[音效配置](../Assets/_Game/Resources/HarborSounds.json) · [原创音效生成脚本](../Tools/make_harbor_sounds.py)

首轮操作测试通过后，实机图仍暴露了上沿出框、灯罩埋进柜面的问题。项目据此调远相机、抬高取景中心，把灯座移到柜顶，并让夜间背景随照明压暗。通路要靠操作验收，取景和物件关系还需要看成片。

## 同一个问题交给两种写法

两名子智能体分别实现同一函数。输入都是房间边界、门口与床边的站位、已有家具、准备放下的家具和角色半径。两份代码在同一个主工程，使用同一间小屋、碰撞体、界面、存档与实机路线。

| 委托方式 | 给出的信息 | 交付做法 |
| --- | --- | --- |
| Vibe，自然语言 | 摆放后角色要能从门口走到床边，家具摆得紧也要给角色留出宽度。 | 把家具向四面扩张成方角矩形，在边界和间隙中点采样，用广度优先搜索连通区域。 |
| Spec，详细规格 | 用半径 0.24 米的圆代表角色落地范围。明确房间内缩、真实起点和终点、最大网格间距、扫过的线段以及缓冲区重用。 | 先试起终点直接连线。需要绕路时，搜索间距至多 0.14 米的四邻接网格，并检查沿网格边移动的整段圆形扫掠。 |

玩家预览中有几何和通行两道判定。木椅能装进空地只是第一步，放好仍能到床边才能确认。旋转 90° 后，用交换后的长宽重新算占地。点击确认时会再检查一次，预览与最终碰撞体共用家具尺寸。实际移动沿用 Unity 胶囊形 Character Controller。[摆放规则](../Assets/_Game/Scripts/HarborCottage.cs) · [家具尺寸与碰撞](../Assets/_Game/Scripts/GardenFurniture.cs) · [Unity Character Controller 文档](https://docs.unity.com/en-us/engine/6000.0/manual/physics-section/physics-overview/character-control-section/class-character-controller)

```csharp
var box = Footprint(definition, ToLocal(point), turn);
if (!FitsFloor(box) || !HarborWorld.FurnitureClear(definition, point, turn))
    return false;

return useVibe
    ? vibe.Allows(Floor, layout.entry, layout.bed, occupied, box, FarmerRadius)
    : spec.Allows(Floor, layout.entry, layout.bed, occupied, box, FarmerRadius);
```

## Windows 复跑

| 摆放局面 | 几何预期 | Vibe | Spec |
| --- | --- | --- | --- |
| 直达、绕行、较宽通道 | 能走通 | 能走通 | 能走通 |
| 盖住门口、盖住床边、横跨房间的隔断、0.40 米窄口 | 封闭 | 封闭 | 封闭 |
| 0.495 米直缝，角色中心的可用宽度 1.5 厘米 | 能走通 | 能走通 | 网格漏过 |
| 两家具的对角空隙 | 能走通 | 方角扩张后封闭 | 圆形扫掠通过 |

两个版本各通过九项中的八项，差异都表现为拒绝可行落点。Vibe 在狭长直缝里能取到中间点，方角扩张会多占一部分斜角空间。Spec 的圆形扫掠更接近胶囊在地面的轮廓，但 1.5 厘米的中心带可能刚好落在两排网格之间。当前默认用 Spec，优先保留家具角落的斜向通路，并复用搜索队列和访问标记，降低持续移动摆放预览时产生临时对象的机会。[Vibe 源码](../Assets/_Game/Experiments/Cottage/CottageAccessVibe.cs) · [Spec 源码](../Assets/_Game/Experiments/Cottage/CottageAccessSpec.cs)

两次 Windows 进程各对每种实现计时 7,488 次。按批次求中位数后，Vibe 为 17.0 和 25.9 微秒每次，Spec 为 16.9 和 16.2 微秒每次。每次进程先预热四批并交替计时顺序，时间只覆盖通路判定。从这两次采样可以看出，两种算法都能在小屋规模下及时更新预览。[原始摘要数据](Measurements/CottagePlacement.csv) · [验收代码](../Assets/_Game/Validation/CottageAcceptance.cs)

实机走了同一局早市购桌、进屋、拒绝堵门、旋转落椅、摆下茶桌、走到床边、过夜、出门和读档。保留一天后的存档，再启动游戏确认角色与两件家具都在原位。两个室内截图由 Windows 试玩包按 1600 × 900 输出为 JPEG。

```powershell
& .\Tools\BuildWindows.ps1
& .\Tools\TestGarden.ps1 -Cottage -Stills
```
