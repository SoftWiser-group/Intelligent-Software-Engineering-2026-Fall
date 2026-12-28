# 河岸采集与昆虫飞行

晴天沿南坡花丛找杏翅蝶，午后可到东岸野花旁看溪蓝蝶。夏秋晚间，河湾芦苇附近会出现苔灯萤，出没时段延续到次日 02:00。慢步接近并面向昆虫，看到「F 扑网」时按下。抓到后会放飞，第一次会解锁它的图鉴条目。按 B 打开竹篮里的「昆虫图鉴」，能看到出没地点、时段和季节。每处栖息点当天可记录一次，次日会再有机会。

《集合啦！动物森友会》把捕虫与馆藏连在一起，让边走边看也能留下记录。《星布谷地》官方介绍把采集、海滩拾物等做成随时可以完成的一小段活动。SproutHarbor沿用了这种活动节奏，把路线放在鸡舍花丛与河岸之间。[任天堂岛屿探索](https://animalcrossing.nintendo.com/new-horizons/explore/) · [《星布谷地》官方玩法介绍](https://planet.hoyoverse.com/en-us/news?detail=167332)

![SproutHarbor Windows 实机，夜间扑网与苔灯萤](Images/RiverInsects.jpg)

## 画面和操作的连接

- 每种虫有独立的翼形和色斑。Blender 模型把左右翅膀的转轴留在胸部。飞行时，模型先随移动方向转身，两侧翅膀再沿各自的转轴摆动。靠近停驻点时翅膀减小摆幅，可以从画面判断何时继续走近。[Blender 源档](../ArtSource/InsectWorkshop.blend) · [飞行和翼拍](../Assets/_Game/Scripts/HarborInsects.cs)
- 苔灯萤的亮色腹部接入已有的夜间自发光，腹部模型轻微呼吸式缩放。画面里亮起的是虫的腹部和周围的辉光。每只虫只使用自身模型和共用材质，夜光沿用场景已有的辉光处理。白天和冬天停用相应对象。[材质配置](../Assets/_Game/Resources/SceneLooks.json)
- 按 F 后，角色抬手再挥网，命中由网口位置和昆虫当前点位判定。竹网挥出播放短促的风声，记录成功另响一声。首次接入时，河湾鱼展柜的 E 交互接管了同一处位置。实机复核后给扑网分配了 F，让采集与附近场景物件各有入口。[扑网动作](../Assets/_Game/Scripts/HarborGame.Insects.cs) · [音效配置](../Assets/_Game/Resources/HarborSounds.json)

地点、季节、晴雨、起止分钟和飞行尺度都从配置读取。两类蝴蝶与跨午夜的苔灯萤共用出现规则。新增室外位置时，配置里的日内时间可直接复用这段判定。[生境配置](../Assets/_Game/Resources/InsectCatalog.json) · [出现规则和存档](../Assets/_Game/Scripts/InsectCatalog.cs)

```csharp
if ((seasonMask & (1 << season)) == 0 || dryOnly && rain)
    return false;

return fromMinute < untilMinute
    ? minute >= fromMinute && minute < untilMinute
    : minute >= fromMinute || minute < untilMinute;
```

## 同一套河岸换两种飞行

两名子智能体使用相同模型和接收参数。主工程把两份飞行函数接在同一个入口。两组使用同样的翅膀、惊飞动作、命中判定、昼夜、图鉴和存档。

| 委托方式 | 给出的要求 | 实际做法 |
| --- | --- | --- |
| Vibe，自然语言 | 让蝴蝶和萤火虫围绕栖息点活动，玩家能看清接近与扑网时机。 | 用多个正弦波叠加前进、横摆和高低变化。相位错开飞行节奏与方向，同一个体每次飞过花丛的幅度也有变化。 |
| Spec，详细规格 | 在给定包络中连续运动，写明周期、相位、速度上限和低速段。 | 8.5 秒一圈，包含 1.25 秒的原地停驻。平滑曲线控制出发和返回，正弦平方缩放位移，贴近停驻点时逐渐降速。 |

Windows 试玩包用 0.60 米水平半径和 0.14 米升幅测试两组。按每秒 60 次、每个相位 24 秒取样，一种实现取 11,528 个位置。低速定义为连续样本速度低于 0.12 米每秒。对每个相位先找最长的低速段，再取八个相位里的最短值。

| 实现 | 峰值速度 | 各相位最长低速段的最小值 | 超过配置活动范围 |
| --- | ---: | ---: | --- |
| Vibe | 1.048 米每秒 | 1.550 秒 | 0 |
| Spec | 0.780 米每秒 | 3.817 秒 | 0 |

两组都从同一旧档完成了晴雨筛选、跑近惊飞、三种收录、午夜出没、同日回读和次晨再出现。默认用 Spec，给短暂停步与挥网留出更稳定的读形时间。Vibe 的变化更连续，适合希望虫群一直轻快飘动的布景。图鉴记录和实机路线提供玩法证据，速度取样用来解释两种飞行节奏。[原始摘要](Measurements/InsectFlight.csv) · [Vibe 源码](../Assets/_Game/Experiments/Insects/InsectFlightVibe.cs) · [Spec 源码](../Assets/_Game/Experiments/Insects/InsectFlightSpec.cs) · [玩家路线验收](../Assets/_Game/Validation/InsectAcceptance.cs)

```powershell
& .\Tools\BuildWindows.ps1
& .\Tools\TestGarden.ps1 -Insect -Stills
```

同一试玩包通过 `-harbor-insect-flight vibe` 可切到自然语言组。验收保存日间、夜间和图鉴三张 1600 × 900 JPEG，并再开一次游戏确认三种记录与次日生境。
