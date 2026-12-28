# 西南牧棚与鲜奶经营

早市开张以后，从小麦的鸡舍往东南走，面向牧棚东侧的木牌按 E。用三份漂木、两份河石和 24 枚修好场地，豆花就会搬进来。鲜奶可以放进出货箱，每瓶 9 枚，也可以用一瓶鲜奶和两颗草莓在河岸灶台做一杯草莓鲜奶，出货价 26 枚。按基础出货价，三份原料分别出货合计 21 枚，做饮品能多收 5 枚。

![西南牧棚的晴天画面，Windows 1600 × 900 实机](Images/DairyYard.jpg)

| 当日选择 | 消耗 | 次晨鲜奶 |
| --- | --- | --- |
| 晴天放牧 | 免费 | 1 瓶 |
| 雨天添干草 | 2 枚 | 1 瓶 |
| 喂小萝卜 | 1 颗 | 2 瓶 |

每天可以选一种照料。架子最多留三瓶，喂食前要给整批产量留足位置。未取的瓶子会留在架上，取走后进入竹篮。豆花放牧时会停下来低头吃草，雨天和 18:45 以后进棚。添干草之后，槽里会出现本日的饲草。

晴天放牧、雨天喂料加挤奶借鉴《牧场物语》的日常。《集合啦！动物森友会》的广场建设把固定设施变成可投入资源的目标，《星布谷地》把种植、采集与料理并排放进经营循环。SproutHarbor的牧棚把这三段接起来，让漂木和河石有长期用途，田里也多一个使用萝卜和草莓的选择。产量、售价和解锁时机由SproutHarbor设定。[《牧场物语》官方农场手册](https://www.storyofseasons.com/grandbazaar/manuals/ps5/01/) · [任天堂广场设施介绍](https://play.nintendo.com/news-tips/news/animal-crossing-free-update-2/) · [《星布谷地》官方玩法介绍](https://planet.hoyoverse.com/en-us/news?detail=167332)

## 同一个照料规则，两种委托

两位独立的 GPT-6.2 Sol 子智能体使用相同的低推理设置，从同一批输入与输出类型开始。自然语言组收到晴雨饲喂、产量和一天一次的任务描述，由它决定如何组织判断。详细规格组另外收到容量必须整批容纳、非法天气与负数拒绝、需要扣库存时必须给出原料 ID 等验收条件。两份首稿各实现一个规则类，游戏共用同一套菜单、模型、存档和测试数据。

| 核对项 | 自然语言首稿 | 详细规格首稿 |
| --- | --- | --- |
| 384 种有效配置与状态组合 | 384 项一致，26 项允许照料 | 384 项一致，26 项允许照料 |
| 6 种异常配置 | 放行 1 项 | 全部拒绝 |
| Windows 经营流程 | 建棚、两种天气、次日结算、料理和出货均通过 | 同一流程通过，并通过退出后重进检查 |

差异出现在一份要求扣一件原料、却没写原料 ID 的记录。自然语言首稿只看提交的库存数字，详细规格首稿会检查 ID。正常游戏读配置时也会拦下这条记录。在本轮案例里，额外规格让这条边界直接体现在规则函数里，玩家能用到的照料选项保持一致。正式运行默认选详细规格版。[自然语言规则](../Assets/_Game/Experiments/Pasture/VibePastureCare.cs) · [详细规格规则](../Assets/_Game/Experiments/Pasture/SpecPastureCare.cs) · [测试矩阵和流程](../Assets/_Game/Validation/PastureAcceptance.cs)

## 从点击到隔夜产出

先根据游戏日、天气、库存和空位算出可用方案，菜单据此决定按钮可不可点。点击时，用此刻的状态再算一遍，然后扣除材料并记录隔夜产量。例如玩家先点击放牧，再触发一次同样的输入时，第二次会发现这天已经照料过。

```csharp
var plan = PlanPastureCare(pen, feed, vibe);
if (!plan.Available) return false;
coins -= plan.Coins;
if (plan.Stock > 0) Item(feed.ingredient).produce -= plan.Stock;
var memory = Pasture(pen);
memory.feed = feed.id;
memory.lastCare = day;
memory.pending = plan.Bottles;
```

就寝会把 `pending` 加到架子的 `ready`，挤奶与鸡舍捡蛋共用库存容量处理。菜谱和出货箱沿用原来的物品目录与结算规则。存档按牧棚 ID 记录状态，早期只有农田和鸡舍的存档会补一个待修建的牧棚。[牧棚配置](../Assets/_Game/Resources/PastureCatalog.json) · [农场状态实现](../Assets/_Game/Scripts/PastureState.cs) · [菜谱目录](../Assets/_Game/Resources/RecipeCatalog.json)

## 模型、光影与动作

豆花、板瓦棚、奶瓶、饮品杯都用 Blender 制作。牛的体表斑纹烘进顶点色，木板与棚瓦沿用项目现有的材质纹理。豆花使用角色描边通道，能和檐、围栏互相遮挡。步态跟随实际移动距离，停蹄以后还有呼吸、转头、甩尾和耳朵动作。晴天沿几个草点移动，回棚时经过入口附近的空地绕开料槽。[可编辑模型](../ArtSource/DairyYard.blend) · [Blender 生成与导出](../Tools/model_dairy_yard.py) · [角色动作](../Assets/_Game/Scripts/HarborPasture.cs)

## 复验

```powershell
.\Tools\BuildWindows.ps1
.\Tools\TestGarden.ps1 -Pasture -Stills
```

测试沿用同一份 Windows 成品。两套规则分别从春末的旧存档进入，实际走到牧棚，采漂木、建棚、晴日放牧、雨天喂料、收满三瓶、做饮品和出货。次日凭两件出货结算 35 枚，退出后重进还能读到棚、余额和剩下的两瓶鲜奶。日志在 `Logs/Pasture-*.log`，两张 1600 × 900 JPEG 在 `Artifacts/DairyYard/`。
