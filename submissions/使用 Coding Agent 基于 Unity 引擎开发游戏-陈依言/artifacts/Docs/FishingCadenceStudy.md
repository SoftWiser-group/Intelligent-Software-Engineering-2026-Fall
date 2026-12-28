# 河岸钓鱼与咬钩节奏

早市旁和下游各摆了一处木竿架。靠近后按 **5** 拿钓竿，按 **E** 抛竿，看到浮漂沉下并扩开一圈亮水纹时再按 **E**。左键和空格也行。鱼会先试探浮漂再咬钩，这个交互参考了任天堂的钓鱼说明。把钓一尾鱼做成随时能插进种田和做饭之间的短活动，参考了《星布谷地》的日常节奏。[任天堂钓鱼说明](https://play.nintendo.com/news-tips/tips-tricks/fishing-new-horizons-tips-and-tricks/) · [《星布谷地》短时玩法介绍](https://planet.hoyoverse.com/en-us/news?detail=167105)

![SproutHarbor实机收获芦纹鱼](Images/FishingCatch.jpg)

## 从咬钩到出货

| 鱼 | 出现条件 | 单价 |
| --- | --- | ---: |
| 芦纹鱼 | 全天 | 6 枚 |
| 雨汀鱼 | 下雨 | 9 枚 |
| 暮灯鱼 | 18:00 至次日 02:00 | 11 枚 |

每个钓点有一份鱼群权重。抛竿时读取天气、时间和竹篮容量，抽定本次鱼种与咬钩节奏。收线成功后给一尾鱼并存档。全日共可收五尾，天亮后恢复额度。鱼沿用已有的物品与寄售规则，放入出货箱后按装箱单价结算。等待时走开、换工具或按 Esc 可以收起竿线，已经入篮的鱼会随存档保留。[鱼种与钓点](../Assets/_Game/Resources/FishingCatalog.json) · [收线和保存](../Assets/_Game/Scripts/HarborGame.Fishing.cs)

线从竿尖连到正在飞行的浮漂。漂落水后，松弛的线往下垂，咬钩时再拉直。试探只让漂抖一下。真正咬钩让漂下沉，亮圈和「E 收线」同时出现。靠近钓点并装备鱼竿时，正常跟随相机会把人物和抛竿处一起纳入取景。[Blender 模型与导出](../Tools/model_fishing_kit.py) · [相机跟随](../Assets/_Game/Scripts/HarborWorld.cs) · [鱼线和水面反馈](../Assets/_Game/Scripts/HarborFishingView.cs)

![轻碰与真咬钩，同机位截图的局部原像素](Images/FishingBite.jpg)

收线时先检查当前状态，再调用存档所用的物品接口。同一抛竿进入收线阶段后，再按键会被这一阶段接住，竹篮只增加一尾。

~~~csharp
if (cast.Phase == FishingPhase.Bite && !cast.Overdue && farm.LandFish(cast.Fish))
{
    cast.StartReel();
    Save();
}
~~~

## 两种委托

两位同档轻量子智能体分别写咬钩节奏。两版共用鱼种、操作、水面反馈和出货规则。Vibe 收到自然语言目标，自行决定停顿和等候时间。Spec 额外收到等候范围、轻碰间隔、最后一次轻碰与真咬钩的间隔，以及雨天收线余量。每种鱼为两版各跑 128 个固定种子，表中等候从浮漂入水算起。[自然语言版](../Assets/_Game/Experiments/Fishing/Vibe/VibeFishingCadence.cs) · [详细规格版](../Assets/_Game/Experiments/Fishing/Spec/SpecFishingCadence.cs) · [逐次数据](Measurements/FishingCadence.csv)

| 方案和鱼 | 等到真咬钩的中位时间 | 收线窗口 | 轻碰次数 |
| --- | ---: | ---: | ---: |
| Vibe 晴天芦纹鱼 | 5.328 秒 | 1.105 秒 | 2 |
| Spec 晴天芦纹鱼 | 2.911 秒 | 1.281 秒 | 1–3 |
| Vibe 雨汀鱼 | 4.516 秒 | 1.015 秒 | 3 |
| Spec 雨汀鱼 | 2.911 秒 | 1.242 秒 | 1–3 |
| Vibe 暮灯鱼 | 5.022 秒 | 0.935 秒 | 2 |
| Spec 暮灯鱼 | 2.911 秒 | 0.982 秒 | 1–3 |

正式版采用 Spec。等候较短，轻碰次数也会变化。Vibe 留出更长的水面等待，用晴雨区分轻碰次数。启动时加 **-harbor-fishing vibe** 可试玩 Vibe。

## 实机验收

Windows 1600 × 900 通过工具栏点击、两处抛竿、提前收线、错过咬钩、正常收鱼、切工具和走开取消。正常出货按钮可寄出芦纹鱼，重载后箱内还有该鱼，隔夜到账 6 枚并重置限额。雨汀鱼和暮灯鱼也分别在雨天和夜里完成了一次实机收获。

~~~powershell
.\Tools\BuildWindows.ps1
.\Builds\Windows\SproutHarbor.exe -harbor-fishing-study -force-d3d11 -screen-width 1600 -screen-height 900 -screen-fullscreen 0 -harbor-stills "Artifacts/FishingStudy" -logFile "Logs/FishingStudy.log"
~~~
