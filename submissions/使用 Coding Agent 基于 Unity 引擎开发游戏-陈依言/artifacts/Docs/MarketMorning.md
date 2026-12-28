# 河湾早市 · 两分钟实机切片

春天最后一天，汤摊挂出一张 33 枚的采购笺：一份萝卜清汤，一颗南瓜。农夫兜里只有 4 枚，田里有两株成熟萝卜和一颗南瓜。这笔生意够换两袋草莓种，也可以用更少的钱混种萝卜和南瓜。两条路线把今天的收成接到夏天。

**[自己玩](../Play-MarketMorning.cmd)　[观看实机演示](../Watch-MarketMorning.cmd)**

同一条路线也用星布晴野和星野晴牧分别跑到了夏雨。两套画风可从游戏里的「画风」菜单选到。[星布谷地画风实机对照](PlanetLookAgentStudy.md)

两种入口使用同一个 Windows 试玩版、同一场景和同一份开场配置。自己玩时可以先摘果、先收南瓜，或随时打开画风菜单。观看时按 Esc 可以接手。再次启动切片会回到春末早晨。

| 在河湾做什么 | 玩家怎样操作 |
| --- | --- |
| 照料小麦 | 从木屋往西南走，靠近栏边鸡窝按 E。晴天放小麦去草场，次晨会有一枚鸡蛋。[鸡舍界面与交易](RanchUiStudy.md) |
| 拔出两株红肩萝卜，摘下旁边的熟南瓜 | WASD 移动，金色折角标出 E 会收的作物。拿「收获」工具也可点击采收，点到可达范围内稍远的萝卜时，农夫会先走近。 |
| 把两颗萝卜煮成清汤 | 走到田北面的露天灶台，按 E，选「萝卜清汤」。看农夫搅锅和端出一碗汤，再带着鲜南瓜去早市。 |
| 交货，再安排下一茬 | 到早市木牌按 E 交货，领 33 枚。看着南瓜和汤落到桌上，再找阿芦选种，然后从竹篮选种，在空畦播种。 |
| 给新苗浇水，到小屋过夜 | 选长嘴水壶，朝一排地按住再松开。可以沿南岸采蜜橘，为明日订单熬果酱，再回家看预报。 |
| 走进夏天 | 夏日第一天有雨，门口原来的木花箱开出蓝紫绣球。经过第一个湿夜的种子长成小苗，走近时叶片会舒展开。 |
| 收下第一枚鸡蛋 | 昨天照料过小麦的话，路边的稻草窝里会有一枚蛋。靠近按 E，再点「收鸡蛋」。今天是否添谷料，由你自己决定。 |

树冠、草地和河水使用当前场景的实时渲染。演示会在同一个夏日雨景切换「海岸日光」和「芽湾绘本」，随后走去鸡舍收蛋。玩家也可用 F4 换画风。晴雨和季节分别改变光照及植物颜色。四季会从存档的绝对日继续轮转，每季 28 天。角色、果实和商品袋的配色保留，黄叶与薄霜只落在标记为植被的表面。

《牧场物语：来吧！风之繁华集市》的官方手册把四季、天气和农事放在同一日程中，雨天可以省去浇水。《集合啦！动物森友会》让玩家在熟悉的岛上观察时间与季节带来的变化。SproutHarbor把这个体验压进一次过夜，让玩家在相同地点看见自己刚种下的东西和新季节。订单金额、日程、天气表与镜头编排由本项目设定。[《风之繁华集市》农场手册](https://www.storyofseasons.com/grandbazaar/manuals/xbox/01/) · [《动物森友会》官方岛屿介绍](https://animalcrossing.nintendo.com/new-horizons/explore/)

![河湾早市实机中的放牧、田间收成、交单、换季和第一枚蛋](Images/MarketMorning.jpg)

自动演示在 Windows 1600 × 900 实测 120.01 秒。约 7 秒打开鸡舍，放小麦去草场。约 22 秒收完两颗萝卜和一颗南瓜，约 33 秒在灶台搅拌，36 秒看见清汤上桌，50 秒实收 33 枚。用其中 24 枚买回两袋草莓种，约 82 秒给新播的田格浇水。约 90 秒在南岸接住落下的蜜橘，约 92 秒在竹篮里看见备货提示，约 98 秒把熬好的果酱摆上灶台。约 106 秒来到夏日 01，草莓推进一个湿夜，鸡窝里多了一枚鸡蛋。约 113 秒完成画风切换，约 116 秒在栏边收蛋，再交还操作。手动试玩的用时由玩家决定。[Windows 验收脚本](../Tools/TestMarketMorning.ps1) · [本轮完整实机日志](../Logs/Ranch-Finale-Verified.log)

## 夏雨中的第一枚蛋

春末放牧之后，隔天可以来栏边收蛋。镜头里先看到稻草窝中那枚蛋，点「收鸡蛋」后，蛋进竹篮，托盘回到空巢。钱袋仍有 13 枚，雨天添料的按钮留给玩家下一步决定。[鸡舍两种画稿与验收](RanchUiStudy.md)

![夏雨里靠路的稻草窝与可收取的鸡蛋](Images/FirstEgg.jpg)

## 从春末休息到夏雨

回小屋时，蓝底标牌显示明天的天气。有菜畦正处于生长期、今天还没浇水时，旁边才出现「几畦待浇」。玩家可以回田补浇，也可以直接休息。夏日清晨的雨会润湿土，要到下一夜才帮助这一格长大。《牧场物语：来吧！风之繁华集市》也把休息当作进入次日的操作，并让下雨替代当天浇灌。SproutHarbor的睡前提醒和日期过场按两分钟试玩的节奏设计。[官方农场手册](https://www.storyofseasons.com/grandbazaar/manuals/ps5/01/)

![原来的睡前预报、带待浇提示的预报、夏日日期卡和雨中醒来](Images/SummerDawn.jpg)

同一份春末开档种了两株萝卜，只浇其中一株，还放了一颗萝卜进出货箱。Windows 1600 × 900 的两次运行都让浇过的萝卜长一晚、干着的萝卜停在种子阶段，并结算 4 枚。再睡一夜，昨晚没浇的萝卜凭早晨的雨长出新芽。[原版日志](../Logs/Dawn-Before.log) · [当前实机日志](../Logs/Dawn-After.log)

| 检查时点 | 原来 | 现在 |
| --- | --- | --- |
| 看睡前预报 | 显示「明日夏雨」 | 同一排还显示「4 畦待浇」。计数包含一格新种萝卜和三格正在生长的菜。 |
| 点击休息 | 按钮回调内直接改为夏日，下一帧已到雨天 | 点击时仍是春日。画面完全淡出后结算，换季时显示实际的日期和天气，再淡入夏雨。 |
| 在操作还没结束时重按或读档 | 确认即完成整晚结算 | 重按只推进一天。结算前读档回到春末，结算后读档恢复夏雨、作物和单笔到账。 |

待浇数和夜间生长沿用同一个作物判定，提醒只统计尚未成熟、今天又缺水的菜畦。首次尝试让遮罩接管指针，实机检测发现遮罩在完全透明的首帧拿不到命中。现在用 `CanvasGroup` 关闭农场界面交互，并在角色的输入入口暂停步行，直到场景淡入完成。颜色遮罩与日期卡都画在原有 HUD 上，出货提示在淡入后再显示。普通日走短淡出淡入，跨季时才停留展示日期。[夜间生长](../Assets/_Game/Scripts/FarmState.cs) · [换日与存档](../Assets/_Game/Scripts/HarborGame.cs) · [Unity Canvas Group](https://docs.unity3d.com/Packages/com.unity.ugui@2.0/manual/class-CanvasGroup.html)

换季过场接入整段试玩后，暖光 Vibe 在 120.01 秒、斜照 Spec 在 120.00 秒跑完。两档约在第 106 秒从日期卡淡入夏雨，随后都踩出了小屋门前的水纹，看见两株新苗展开，最后带着 13 枚回到可操作构图。[暖光切片日志](../Logs/Dawn-Showcase-Vibe.log) · [斜照切片日志](../Logs/Dawn-Showcase-Spec.log) · [Vibe 与 Spec 的首版光影对照](LightingAgentStudy.md#首版表现)

从项目根目录运行下面的专项检查，可重拍上图的新版三帧。

```powershell
$stills = Join-Path $PWD 'Artifacts/Dawn/After'
$log = Join-Path $PWD 'Logs/Dawn-After.log'
& ./Builds/Windows/SproutHarbor.exe -harbor-check -harbor-slice -harbor-dawn-check -force-d3d11 -screen-width 1600 -screen-height 900 -screen-fullscreen 0 -harbor-stills $stills -logFile $log
```

## 演示途中接着玩

左下角显示「Esc 接手」。在灶台里接手时，菜谱面板仍开着，角色、钱包和游戏日期留在原处。操作当即交给玩家，镜头用约 0.4 秒从特写拉回跟随机位。

![灶台接手前、镜头过渡中和返回操作机位的 Windows 实机图](Images/ShowcaseTakeover.jpg)

| 实机场景 | 修复前 | 修复后 |
| --- | --- | --- |
| 南岸果园回程，跑出约四分之三米时向游戏送入竹篮键 | 竹篮打开，跑步暂停，最终超时 | 竹篮保持收起。镜头临时转过 106° 以上，农夫仍在 0.70 秒内抵达，记录的横向偏离为 0.0000 米 |
| 在灶台特写中接手 | 镜头同帧跳了 10.418 米，视角变了 34.68° | 同帧位置、方向和正交缩放连续，随后回到操作构图 |
| 接手时恰好按着灶台关闭按钮 | 只清除指针记录时，按钮颜色仍停在按下状态 | 原按钮恰好收到一次抬起事件，灶台继续打开。玩家下一次完整点击才关上灶台，可以再按 B 或移动 |

自动走位向原来的角色控制器传地面目标，位置和碰撞继续由角色控制器处理。接手时先结束演示的按压，再把鼠标还给玩家，避免把脚本按下和玩家松开拼成一次点击。相机在角色更新后计算正常构图，从接手时已经渲染的位置、朝向和正交尺寸向它过渡。[原生验收](../Assets/_Game/Validation/HarborShowcase.Takeover.cs) · [输入交接](../Assets/_Game/Scripts/HarborInputModule.cs) · [Unity 相机过渡](https://docs.unity3d.com/Packages/com.unity.cinemachine@3.1/manual/concept-camera-control-transitions.html) · [Unity LateUpdate](https://docs.unity3d.com/6000.0/Documentation/ScriptReference/MonoBehaviour.LateUpdate.html)

回程验收在同一路段人为送入一次 B，验证了竹篮打开会造成的阻塞。之前偶发超时只留下位置记录，具体触发仍待确认。[旧回程日志](../Logs/HandoffBaseline-return.log) · [新回程日志](../Logs/Takeover-return.log) · [新接手日志](../Logs/Takeover-camera.log)

暖光 Vibe 与斜照 Spec 在 1600 × 900 下分别跑完 120.00 秒和 120.01 秒。两边均交货领到 33 枚、播下并浇湿两格，进入夏雨后看到两株新芽，最后从海岸日光切回芽湾绘本。[暖光切片日志](../Logs/Takeover-MarketMorning-Vibe.log) · [斜照切片日志](../Logs/Takeover-MarketMorning-Spec.log)

构建 Windows 试玩版后，从项目根目录运行下面两项短验收。

```powershell
$player = './Builds/Windows/SproutHarbor.exe'
foreach ($check in 'return','camera') {
    $log = Join-Path $PWD "Logs/Takeover-$check.log"
    & $player -harbor-handoff-study $check -force-d3d11 -screen-width 1600 -screen-height 900 -screen-fullscreen 0 -logFile $log
}
```

## 春末给夏日备货

交完「汤摊补货」，在采购笺的「明日早市」里点「记到竹篮」。春末的下一张单叫「河湾早餐」，要一罐蜜橘果酱和两个小萝卜。到河岸摘下三枚蜜橘后，竹篮提示「可去灶台做蜜橘果酱」，小萝卜一行继续显示还差两个。回灶台选「为明日备菜」，用两枚蜜橘熬成一罐，剩一枚还可拿去卖或留着。夏日醒来，竹篮中的同一张采购笺从「明日」变成「今日」，果酱已经备齐。 南岸近景能看到农夫举起竹篮，蜜橘沿枝头原位置脱离并落进篮里。 [果园动作和同一批收获的验收](OrchardHarvest.md#让果子从枝头接到竹篮里) [订单配置](../Assets/_Game/Resources/MarketOrders.json) · [菜谱配置](../Assets/_Game/Resources/RecipeCatalog.json)

![记录明日订单、在河岸查看备料，以及灶台上的蜜橘果酱](Images/BreakfastPrep.jpg)

《牧场物语：来吧！风之繁华集市》的随身菜单可以查询委托进度，玩家也会在开市前采集和加工商品。SproutHarbor把这两件事接起来，让采果为下一单备料。竹篮一次记录一张采购笺，玩家可在今日和明日的订单间切换。 [官方随身菜单手册](https://www.storyofseasons.com/grandbazaar/manuals/nsw/) · [官方集市备货手册](https://www.storyofseasons.com/grandbazaar/manuals/xbox/03/)

在同一套四日轮换里，夏 1 日有一张没交的早餐单。只凭订单 ID 在列表里查找，夏 5 日轮回早餐时会重新显示一次旧便笺。用约定日期和订单 ID 一起匹配，次日过期，之后重现次数为零。交付按当日的货单验货。实机用鼠标记录明日订单后，重放旧界面的取消操作，竹篮仍显示新便笺。读档恢复日期和进度，过夜自动从「明日」切换到「今日」。 [订单记录与结算](../Assets/_Game/Scripts/MarketOrders.cs) · [日期对照用例](../Assets/_Game/Validation/OrderPreparationStudy.cs) · [界面与过夜验收](../Assets/_Game/Validation/HarborAcceptance.cs)

```csharp
MarketOrder RecordableOrderOn(int dueDay)
{
    if (dueDay == day) return OrderDone ? null : TodayOrder;
    return (long)dueDay == (long)day+1 ? TomorrowOrder : null;
}
```

读取采购笺时先用这个方法找日期对应的订单，再核对保存的 ID。过夜以后，原来那张明日单通过代码里的第一条判断。错过约定日期的便笺会在换日时清掉。

## 交来的货摆上了桌

春末的清汤和南瓜交到木牌旁后，农夫先抬手递货。阿芦在桌角伸爪接住第一件样品，货物靠着台布放稳以后，再点头回到原位。收起账单后，货物会留在桌上直到第二天。下一天开市时，桌面空出来接新的货。《牧场物语：来吧！风之繁华集市》的摊位把商品摆在交易发生的地方，SproutHarbor也让完成订单在场景里留下可见的变化。 [《风之繁华集市》市集页](https://www.storyofseasons.com/grandbazaar/bazaar/)

![交单前的空桌，以及收起账单后桌上的南瓜和萝卜清汤](Images/MarketReceiving.jpg)

收货桌用 Blender 做了斜撑、榫钉和带折边的布巾，共 1,402 个三角形和一个材质槽。现有材质负责木纹与布纹。陈列的果蔬沿用田里和树上那批模型的果身，采下后剪短叶梗或移去藤蔓。汤碗和果酱罐直接用灶上出品的模型。最后一份料理交出时，对应的灶台预览会及时收起。桌面按尺寸排布货物，每种最多摆三个样品，账单继续记录实际数量。 [Blender 源模型](../ArtSource/MarketReceiving.blend) · [道具制作与导出](../Tools/model_market_receiving.py) · [桌面排布和落货动作](../Assets/_Game/Scripts/HarborMarketReceiving.cs)

旧版只有账单和收款提示。把交易结果接到场景时，试过按当前订单定义恢复内容的推导，容易把改过的配方显示成已经交收的货。在验收里把「河湾早餐」当前配置的小萝卜数量从 2 改到 8，直接读配置就会读出 8。实际到账时保存明细，读档后仍能恢复一罐蜜橘果酱和两颗小萝卜。没有成交快照的旧存档根据已付日期和当前订单目录恢复显示。 [订单结算](../Assets/_Game/Scripts/MarketOrders.cs) · [Windows 验收](../Assets/_Game/Validation/HarborAcceptance.cs)

| 实机操作 | 收货桌结果 |
| --- | --- |
| 缺货时尝试交单 | 仍为空桌 |
| 交清「河湾早餐」 | 动作播放一次，摆出一罐果酱和两颗小萝卜，灶台清掉最后一罐果酱的预览 |
| 同日读档、再打开账单 | 三件货在原位，金额仍是 28 枚 |
| 过夜后读档 | 桌面已经清空，显示下一张订单 |

## 让阿芦的爪碰到货物

旧收货桌位于摊主身后，落桌时能看见点头，但两者在空间上分开。本轮把收货桌移到摊位前侧，重新对齐木牌。阿芦收到货时转向桌角，把右爪伸到第一件样品的侧边。先有手部接触，再把样品放进陈列位置。相同的动作接线用在清汤、果酱和鲜货上。画面里可以看见货交给了谁。 [摊位与收货工具](../Tools/model_market_receiving.py) · [接货分段](../Assets/_Game/Scripts/HarborMarketReceiving.cs)

Blender 里把右臂拆成一个蒙皮网格，肩和肘附近的顶点按高度平滑分权，爪尖的关节用作接触点。Unity 用肩、肘、爪三点恢复两段长度，解出能靠近货物的肘位置。肘的弯曲方向朝身体外侧，避免从正面穿过围裙。交货这段才更新关节，播完后回到原姿。Unity 的 Two Bone IK 同样用肩、肘和末端，以及偏向肘侧的提示来决定手臂姿态。 [Blender 手臂蒙皮](../Tools/model_aru_detail.py) · [Unity Two Bone IK 手册](https://docs.unity3d.com/Packages/com.unity.animation.rigging@1.2/manual/constraints/TwoBoneIKConstraint.html) · [运行时接触计算](../Assets/_Game/Scripts/HarborAruArm.cs)

游戏仍在确认交单时一次结算金额和扣货。手部动作与陈列读取已付账单。读档会按账单还原桌上的货，也会结束正在播的姿势。这样玩家在动画中关掉账单或读档，仍能从已成交的状态继续。 [记录成交快照](../Assets/_Game/Scripts/MarketOrders.cs) · [正式订单回归](../Assets/_Game/Validation/HarborAcceptance.cs)

![Windows 实机中的递出、接住和放稳](Images/AruHandoff.jpg)

接触验收在实际清汤单和早餐单里分别记录爪尖的位置。把手臂保持为原姿，在相同站位和接触帧到目标的距离分别约为 67 和 70 厘米。启用关节求解后，两条订单的爪尖与接触目标的距离都小于 1 毫米。只按手臂朝外弯曲时，清汤单的肘关节中心落入桌沿的检测范围。改用远离桌沿的方向后，两条订单的肘关节中心都在范围外。三张截图裁自同一场 Windows 1600 × 900 实机。 [普通订单接触验收](../Logs/AruHandoffRegression.log) · [两分钟切片验收](../Logs/MarketMorning.log)

第一遍完整试玩抓到了摆位带来的后果。木牌移位后，从果园回灶台的旧路线停在碰撞边缘，离目标约 11 厘米。回程现在沿木牌的田地一侧绕行，走位按木牌的位置留出农夫需要的空间。近景从田埂一侧拍摄，能看到帽檐下方的接货动作。 复跑时发现，交单晚了几帧会让固定秒数的镜头在货物落稳前推进。收货镜头现在等桌面动作完成，再拍账单与陈列。 [切片走位和镜头](../Assets/_Game/Validation/HarborShowcase.cs)

## 用一笔货款买下一茬

早市的三款种袋使用有色封口和作物插画，阿芦面前的陈列架、选购界面和当前种子工具沿用同一套图案。陈列架经 Blender 制作，使用一份顶点色材质，共 903 个三角形。单袋购买仍可一键完成。选择多袋时可以逐袋调节、快速选满一排的四袋，或查看当前最多能买多少袋。确认之前，账单同时显示合计与付款后零钱。[摊位建模](../Tools/model_seed_tray.py) · [数量面板](../Assets/_Game/Scripts/HarborHUD.Seeds.cs)

演示在付款前给货架留出约 3.6 秒。三款种子的袋价、湿夜数、复收条件和卖价都能在同一个面板里读到。查看货架和报价时余额是 37 枚，确认购买两袋草莓后为 13 枚。 [货架实机验收](../Tools/TestMarketMorning.ps1)

![付钱前的三种种子报价和摊位陈列](Images/SeedMarket.jpg)

用同一份八枚零钱的存档，要求买三袋每袋三枚的小萝卜种。逐袋调用三次，会买到两袋并花六枚；整单校验会保留八枚零钱和原有库存。再用真实市场菜单购买三袋小萝卜种和一袋南瓜种，实际付十六枚，四袋都种进各自菜畦并随存档恢复。选单取消、旧确认重放和余额在确认前变化均已跑过。每一种种子最多放 99 袋。[实机与边界用例](../Assets/_Game/Validation/SeedShopAcceptance.cs)

[同样两格田的夏季回款对照](PlantingChoices.md)

## 从场景色块到看得出材质的早市

这里记录第一轮市集资产实验。当前版本的曲面布篷、竹篮、土畦和农夫上衣有新的同机位对比。 [最新实机美术对照](FarmArtDetail.md)

早期摊位用直板、方柱和条纹盒子快速定出比例。主视角能看出哪里是摊位，近景却看不出木材如何拼接、棚布怎样挂在架上。《风之繁华集市》的官方画面把顶篷和商品陈列作为摊位的识别线索。SproutHarbor保留了原有的浅黄和鼠尾草绿轮廓，在下方把柜门、商品和结构分开，腾出靠前的种子托架。[《风之繁华集市》市集页](https://www.storyofseasons.com/grandbazaar/bazaar/)

斜撑、框板、拼接柜面、深浅错开的帆布折面和卷边会改变轮廓或投影，直接用网格做。细木纹、木节、染色和交错纱线小得多，用一张 256 × 256 的线性贴图装四类灰度纹理。原木纹、陶瓦和石灰墙的 RGB 三通道逐像素保留，第四个通道提供布纹。模型的第一组 UV 决定纹理朝向，第二组给每个面标明从哪个通道取样。木纹顺着每个构件，顶篷的纹样顺着布面。所有颜色纹理都在光照前乘到材质颜色上，所以切换场景画风时仍能看出木和布的区别。[木摊建模](../Tools/model_market_stall.py) · [布篷建模](../Tools/model_market_canopy.py) · [纹理烘焙](../Tools/make_cottage_surfaces.py) · [URP 着色](../Assets/_Game/Shaders/HarborPaint.shader)

新版木摊为 4,536 个三角形，布篷连同摆货筐为 4,152 个。两者各保留一个网格和一个材质槽。木摊外包围盒保持 2.65 × 1.48 × 2.47 米。蜜橘近景补上连续果皮色和少量油胞，以重新细分原果面表达颜色，保留原有果形和果柄风动锚点。[蜜橘建模](../Tools/model_orchard.py)

固定晴天近景，在同一帧把木摊和布篷的纹理逐一换成中性灰，形状与光照保持一致。按 RGB 任一通道至少变化 4/255 计数，木摊有 124,002 个像素达到阈值，篷布所在的上半区有 97,779 个。换回原纹理后全屏像素完全恢复。这样能单独确认木纹和布纹都到了屏幕上，开关两张原图在本机 Artifacts/MarketCraftStudy 中。[近景实机验收](../Assets/_Game/Validation/MarketCraftStudy.cs)

![旧版与新版摊位及新版近景](Images/MarketCraft.jpg)

## 先拔起来，再研究农具

开场近景里能同时看见两种目标。按 E 会先拔金色折角指向的萝卜，鼠标的浅色四角仍留在另一株上。入篮时就能接着走。 [采收实机对照与实现](HarvestFocus.md)

《牧场物语：来吧！风之繁华集市》的手册把徒手采收与装备农具列为不同操作。SproutHarbor让 E 对准农夫面前够得着的成熟作物，左键和空格照常使用选中的农具。灶台、木牌、果树一类的互动沿用原有优先级。实机验收把鼠标放在第二株萝卜上、热栏选水壶，执行与 E 同一路径的互动。面前第一株被拔入篮中，两格都没变湿，热栏仍选着水壶。[《风之繁华集市》农场手册](https://www.storyofseasons.com/grandbazaar/manuals/ps5/01/) · [SproutHarbor的互动与农具代码](../Assets/_Game/Scripts/HarborGame.cs)

| 玩家刚做完什么 | 旧便笺 | 新便笺 |
| --- | --- | --- |
| 买两袋草莓种，播下一袋 | 提示浇水 | 继续提示播第二袋 |
| 两格草莓都播下，只浇湿一格 | 提示回家 | 继续提示浇水 |
| 只买一袋并播完 | 提示浇水 | 提示浇水 |
| 两格都播完也都浇湿 | 提示回家 | 提示回家 |

旧列来自上一版本的判定。新版验收走实际买种、播种、浇水和过夜。两袋只播一袋来自实际操作，一袋种完和两格只湿一格是独立注入的状态检查，检查后恢复演示原状。灶上当前委托所缺的菜，按钮写「做委托菜」。先做其他菜导致当天材料不足时，便笺仍保留明日接单的提示。[早市实机验收](../Assets/_Game/Validation/HarborShowcase.cs)

草帽把厚块帽檐改成带弧度的薄檐和卷边，斜编和帽带针脚使用原有的顶点色材质。重新读入 FBX 核对了七个节点、原关节矩阵和头部材质槽。草帽增加 2,956 个三角形，宽深及帽顶高度保持原尺度。下图裁自前后两次 1600 × 900 的拔萝卜镜头。[Blender 制作源码](../Tools/model_harbor.py)

![拔萝卜近景中的草帽改造](Images/FarmerStrawHat.jpg)

## 雨落过的地方

围栏后的灌木和野花沿枝茎分段弯曲，雨天摆幅随天气增强。夏日镜头里的根部和花梢可在同机位对照。 [枝叶风动与根部对照](BorderWind.md)

切片在进入夏日后加了东岸近景，第 109 秒能看到摊篷落滴和河面雨圈。随后回到春末使用过的机位。远景同时能看见天气、农田和画风变化，东岸镜头让河面上的雨圈有足够的屏幕面积。农夫先穿过木屋前的土路，再走回菜畦。

河面用世界坐标安排落点。每次落点生成一条向外扩散的亮弧和一道弱回波，随时间变淡。两层错位的点阵避免雨圈排成同向网格，远处的窄弧按像素覆盖率收敛。这里沿用画风已有的河水颜色，在原河面着色里叠加局部亮暗。Lagarde 对雨天水面的讲解用随雨强变化的程序波纹，Tatarchuk 在 SIGGRAPH 展示了用落点激发水面、再用世界位置采样的做法。SproutHarbor用了适合手绘河面的简化亮暗弧。[Lagarde 的实时雨纹](https://seblagarde.wordpress.com/2013/01/03/water-drop-2b-dynamic-rain-and-its-effects/) · [Tatarchuk 的实时雨景方案](https://doi.org/10.1145/1185657.1185828) · [SproutHarbor河面雨纹](../Assets/_Game/Shaders/Water/RainRipples.hlsl)

屋檐和布篷按实际低边放置十四个出水点。水珠挂在边缘、加速下落，触地后短暂出现两段弧纹。未开市时，木屋还有十处出水点。水珠与雨丝共享同一张网格、材质和绘制，增加 112 个顶点和 56 个三角形，每帧由顶点着色器推进。菜畦的浅湿光由存档里的浇水状态启用，用现有网格高度将反光限制在两条沟底，晴天手动浇水也会出现。[屋檐雨水](../Assets/_Game/Shaders/EaveRunoff.hlsl) · [菜畦着色](../Assets/_Game/Shaders/HarborPaint.shader)

开关对照取自普通农场回归的一次春雨。验收把镜头、时间、雨丝和阴天光照锁住，依次切换河面雨圈、檐滴和湿田反光。河面像素取自同机位隐藏河面的差分，再用第二个时刻检验水圈在动。菜畦取已湿地作为测区，旁边没翻过的草地作对照。收篷和回晴也分别检查。[实机同帧对照](../Assets/_Game/Validation/WetWeatherAcceptance.cs)

![河湾雨圈、檐水和湿田的三个实机开关对照](Images/WetWeather.jpg)

1600 × 900 下，东岸机位有 722,561 个可见水面像素。其中 28,883 个在开关雨圈时颜色至少变化 4/255，河面掩码外为零。时间推进 0.24 秒，变化掩码中的 51,302 个像素改变了状态。早市篷滴和瓦檐近景的相同阈值分别计得 1,220 和 123 像素，单块湿田沟底计得 4,378 像素，对照草地为零。恢复开关后，取样帧最大误差为零。[实机取样](../Assets/_Game/Validation/WetWeatherAcceptance.cs)

性能量测同时开关三项，使用 Intel Iris Xe、Direct3D 11、原生 1600 × 900、URP 1.0 渲染比例和 1× MSAA。每个机位六对，交替先开与先关，每段预热 14 帧再采 48 帧。东岸近景的 GPU 配对增量中位数为 0.224 毫秒，范围 0.109 至 0.539 毫秒。早市近景的中位数为 0.026 毫秒，范围 −0.016 至 0.161 毫秒。早市差值接近该组采样波动，东岸的水面占比更大。这些是本机整帧 GPU 差值。[原始配对记录](Measurements/WetWeatherTiming.csv)

## 从木屋走过积水

原来的雨景里，河面有雨圈、田沟会反光，土路主要跟着阴天光照换色。现在先给受潮的泥地点深色，再在五处低洼位置叠一层浅水。浅水下仍能看到泥色，水面用画风自带的天光和掠射反光，雨点落到水面时出现更小的圈。为了让顶视的田园镜头也读得出湿亮，天空反光保留了一点基础亮度。《Remember Me》的雨景分享也把多孔表面变湿与表面蓄水分开处理。 [GDC 的湿表面讲解](https://www.gdcvault.com/play/1019260/The-Art-and-Rendering-of) · [Sébastien Lagarde 的湿表面与积水推导](https://seblagarde.wordpress.com/2013/04/14/water-drop-3b-physically-based-wet-surfaces/) · [土路着色](../Assets/_Game/Shaders/Water/TrailPuddles.hlsl)

道路和河岸本来共用泥土纹理编号。导入时用同一组 UV 的另一个分量标出真正的土路，石阶和田畦因此各用原有的表面处理。水洼的位置、大小和方向都从一个场景数据文件读取，再按世界坐标映射到标过的道路。效果在现有地形的绘制里完成。[积水位置](../Assets/_Game/Resources/TrailBasins.json) · [Blender 土路标记](../Tools/model_farm_lane.py)

脚印接到角色的落脚时刻。只有脚掌进入积水内部，才记录一次起点和时间，着色器让这一圈水纹扩散并消失。晴天关闭浅水和落脚响应。夏日醒来后先走过小屋前的水洼，再去看刚长出的苗，这两个画面分别说明雨怎样改变了路面和耕地。 [步态落脚](../Assets/_Game/Scripts/FarmerRig.Gait.cs) · [雨天状态与水纹记录](../Assets/_Game/Scripts/HarborTrailWater.cs)

## 跑到果树下，站稳再伸手

约第 89 秒，农夫走到前景树冠后。局部淡出露出农夫，枝头仍能数清三枚蜜橘。普通游玩可在「画风」中切换这一项。 [树冠和屋檐的同机位实验](ForegroundCutaway.md)

浇完草莓后，镜头从侧面跟随农夫。他沿南岸跑一段，再走到蜜橘树旁停下，随后伸手采果。角色控制器仍负责走、跑和碰撞，脚步按实际位移推进。用同一个角色和路线复放旧步态，可对照直线滑步、顶墙、急停和立即反向。[步态实现与实机对照](FarmerGait.md)


## 夏日早晨的新叶

夏日近景从蓝色油布雨帽、田垄到屋檐都能看清材质，远处沿河保留雨雾。同构图下沿视线拉远镜头时，雾仍以画面中央的地面为基准，近景的明暗由材质和光照决定。[夏雨前后对照和帧时](SceneLooks.md#夏雨中的近景与远景) · [晴雨换帽和弯腰拔菜](FarmArtDetail.md#夏雨里的蓝色油布帽)

花箱在同一夜从春日花苞换成夏日盛花。沿小屋门口的湿路走出时，能一起看到花球、落脚水纹和菜地的新苗。花箱仍可收回竹篮和重新摆放。[四季花箱实机对照](SeasonAgentStudy.md#木屋门前的四季)

旧版夏雨远景的两株草莓很小，湿土和雨丝容易遮住苗的形状。现在用两个三出复叶加一片刚抽出的嫩叶来表现草莓幼苗。叶片有锯齿、主叶脉和不同的倾角。叶柄固定在畦里，叶缘接入项目已有的风动材质。七片小叶共 1,542 个三角形，使用一个网格和一个材质。 [草莓植株形态](https://extension.umn.edu/agriculture/specialty-crops/commercial-fruit-production/strawberry-farming/how-strawberry-plants-grow) · [Blender 源模型](../ArtSource/StrawberrySprout.blend) · [叶片生成](../Tools/model_strawberry.py)

![夏雨全景中旧版和新版的嫩芽，以及本次试玩里的近景](Images/SummerSprouts.jpg)

春末时菜畦旁有一株已经开花、当天浇过水的草莓。到了夏雨，它结出一颗青果，旁边是玩家昨天刚种的两株新苗。按草莓品种数地块会得到三格，按实际播种记录则是两格。演示验收沿用便笺的播种记录，将这次种下和浇到的目标与原先就在田里的草莓区分开。本次切片用时 120.00 秒。[草莓青果实机对照](KitchenAndField.md#草莓从白花长到青果) · [Windows 夏雨验收](../Logs/BerryStages-MarketMorning.log)

耕地遇雨会变湿。作物等过完一个湿夜才推进生长。显示层在换日时识别从种子变成幼苗的地块，农夫走近会看到一次约 0.84 秒的舒展。动画只调整模型转角和比例，叶柄锚点稳定。读档直接恢复长好的样子。混种路线验证两个地块都能舒展完成，双草莓路线在舒展中途读档，验证恢复后两格仍各有一个湿夜，并处于舒展后的姿态。 [雨天规则参考](https://www.storyofseasons.com/grandbazaar/manuals/xbox/01/) · [新芽表现](../Assets/_Game/Scripts/HarborSproutReveal.cs) · [两条种植路线验收](../Assets/_Game/Validation/PlantingChoicesAcceptance.cs)
