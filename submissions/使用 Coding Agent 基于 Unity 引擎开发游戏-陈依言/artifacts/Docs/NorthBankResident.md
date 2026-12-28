# 北岸居民栗桥

从农场沿河往北走，晴天可以在岸边遇见栗桥，雨天去木亭找他。走近并面向他按 E。带着蜜橘时，可以在对话里送一颗。两个不同的游戏日和栗桥聊过天，并且至少送过一次蜜橘，就能收到一盏可摆放的庭院灯。

![晴天在北岸遇到栗桥，Windows 试玩版 1600×900](Images/NorthBankResident.jpg)

每天聊天和送礼建立关系的节奏参考了《集合啦！动物森友会》。把散步、顺手帮忙与交换礼物接进日常循环的做法参考了《星布谷地》。栗桥、北岸木亭和回礼规则按SproutHarbor自己的场景制作。[任天堂邻居指南](https://play.nintendo.com/news-tips/tips-tricks/animal-crossing-new-horizons-neighbors-tips/) · [《星布谷地》官方商店页](https://play.google.com/store/apps/details?id=com.HoYoverse.Planet)

## 日程怎么驱动动作

晴天 7:00 在北岸路口，10:50 到观水点，15:20 回岸边小路，18:00 回亭。下雨时，所有时段都选择木亭。每个停靠点记录目标路点、站定朝向和台词。角色按相邻路点行走，交谈时停下并看向玩家。路中有碰撞体时，角色会停在障碍前，障碍移开后继续走。

```csharp
internal ResidentStop StopFor(FarmState farm)
{
    if (farm.IsRainy) return rain;
    float minute = FarmClock.Dawn + farm.minutesSinceDawn;
    for (int i = dry.Length - 1; i > 0; i--)
        if (minute >= dry[i].minute) return dry[i];
    return dry[0];
}
```

把移动请求交给 Unity 的 CharacterController，量出本帧真正前进了多远，再以这个距离推进步态。墙挡住脚步时，动作也会减缓。手臂摆动、头部转向和招手叠在步态上。角色模型在 Blender 里分成七个可独立转动的网格，导出为约 8,350 个三角面。绘本预设沿用角色材质和描边，木亭沿用场景表面的木纹与光照。[居民配置](../Assets/_Game/Resources/Residents.json) · [动作实现](../Assets/_Game/Scripts/ResidentActor.cs) · [Blender 源模型](../ArtSource/NorthBankResident.blend)

交谈与送礼按游戏日去重。存档只记录居民 ID、交谈天数、上次交谈和送礼日期，以及是否领过回礼。切回雨天日程时，读取时钟和天气即可选中亭里的路点。旧存档首次读入时会得到一份空的居民记录。庭院灯仍由已有的家具库存处理。[关系与存档代码](../Assets/_Game/Scripts/ResidentCatalog.cs)

## 两种到站实现

两位子智能体分别按简短自然语言和详细规格实现靠近路点时的减速。模型、速度上限、路线、碰撞和走路动画均相同。Vibe 通过剩余距离估算这一帧和下一瞬间可用的刹车空间，再逐步逼近目标速度。Spec 预留到站半径，根据剩余距离与固定减速度算出目标速度上限。两种都属于 Arrival 转向，只在接近目标时减速。[Craig Reynolds 的 Arrival 示例](https://www.red3d.com/cwr/steer/) · [两版实现](../Assets/_Game/Scripts/ResidentMove.cs)

| 同一段 2.42 米平地，首次进入 6.6 厘米半径 | Vibe | Spec |
| --- | ---: | ---: |
| 用时 | 2.000 秒 | 2.100 秒 |
| 巡航速度 | 1.380 米/秒 | 1.380 米/秒 |
| 进入目标半径时的速度 | 0.681 米/秒 | 0.496 米/秒 |

表中是固定步长 1/60 秒的转向取样。实机另外把两种转向都接进游戏，检查遇障停下与恢复、交谈时让出控制权、雨天去亭里、通过界面送礼、领取一次性回礼，以及退出后重新读取存档。正式版用 Spec，到站前的最后几步更缓。这次只测一条岸边路线。[Windows 验收代码](../Assets/_Game/Validation/ResidentAcceptance.cs)

```powershell
.\Tools\BuildWindows.ps1
.\Tools\TestGarden.ps1 -Resident -Stills
```

日志写入 Logs，晴天和雨天的 1600×900 JPEG 写入 Artifacts/NorthBank。
