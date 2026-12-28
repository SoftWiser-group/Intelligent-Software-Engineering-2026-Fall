# 河岸采集、木工台与风鱼

沿河岸和南草坪能拾到漂木与河石。走近并面向材料按 E，东西就进了竹篮。小屋西侧的木工台能把材料做成家具。做好的家具可以摆进庭院，也能像买来的家具一样搬走、旋转和重摆。

《动物森友会》把在户外找材料、按配方制作和布置岛屿连成一条线。《星布谷地》的官方介绍也把岸边拾取和布置家园放进日常活动。SproutHarbor沿用了这条活动顺序，木工台、材料和风鱼的造型由本项目设计。 [《动物森友会》的工作台玩法](https://animalcrossing.nintendo.com/new-horizons/create/) · [《星布谷地》发行方的玩法介绍](https://play.google.com/store/apps/details?id=com.HoYoverse.Planet)

## 制作和存档

| 物件 | 漂木 | 河石 |
| --- | ---: | ---: |
| 河湾风鱼 | 2 | 1 |
| 木花箱 | 1 | 2 |
| 木长椅 | 3 | 1 |

六处拾取点各有固定 ID。捡过的位置记录到当天存档，重新进入仍是空的。睡到第二天，各点重新出料。材料沿用已有竹篮库存，也能每件卖 2 枚。木工台先算材料与家具容量都允许制作，随后一次扣料并添加家具。新配方可以沿用相同的目录和交互。全流程验收时，把最南侧的河石移离蜜橘树的交互范围，保留采果入口。 [材料与配方目录](../Assets/_Game/Resources/WorkshopCatalog.json) · [存档和制作代码](../Assets/_Game/Scripts/WorkshopCatalog.cs)

首个位置的台面被右侧屋檐挡了一截，台钳也靠进了阴影。把台放到侧院入口后，从常用机位能看清板材、木槌和台钳。漂木、鹅卵石、木工台和风鱼都用 Blender 建模，沿用游戏的绘本色板和木纹材质。 [Blender 源文件](../ArtSource/HarborCarpentry.blend) · [模型生成脚本](../Tools/model_harbor_carpentry.py)

![SproutHarbor的木制风鱼与侧院木工台](Images/RiversideWindFish.jpg)

## 让木鱼随风摆动

支架固定在地面。第一处转轴在绳结，带整条鱼摆动。第二处转轴在鱼尾铰链，鱼身转快时尾巴会稍晚跟上。场景风用低频摆动叠加少量高频扰动。风鱼直接读取草叶使用的风力强度，雨天的风力输入是晴天的 1.6 倍。两处转轴沿用 Unity 的 Transform，场景光照和阴影会随模型姿态变化。 [风鱼运行时代码](../Assets/_Game/Scripts/WindFishMotion.cs) · [程序化风的层级分法](https://developer.nvidia.com/gpugems/gpugems3/part-iii-rendering/chapter-16-vegetation-procedural-animation-and-shading-crysis)

两份实现都用阻尼弹簧来保留角速度。假设一小段时间内目标角度固定，可以直接求出这一帧的角度和角速度。鱼尾的目标角度随鱼身角速度反向偏移，表现连接件在转动时的惯性。正式版的这段代码如下。 [阻尼弹簧推导](https://www.ryanjuckett.com/damped-springs/)

~~~csharp
Body.Advance(ref pose.Body, ref pose.BodyVelocity, 23f * gust, dt);
Limit(ref pose.Body, ref pose.BodyVelocity, 30);
float tailTarget = Math.Clamp(9f * gust - .08f * pose.BodyVelocity, -16, 16);
Tail.Advance(ref pose.Tail, ref pose.TailVelocity, tailTarget, dt);
~~~

## 两种委托的实测

两位子代理使用同一模型、同一输入和更新接口。自然语言委托强调弱风轻摆和阵风的余晃，两根弹簧用较轻阻尼，按需拆步，尾巴跟随鱼身的角速度。详细规格明确频率、阻尼、角度限位和时间步，鱼身和尾巴各更新一次。接进主工程时，两份方案共用了解析积分代码，并保留各自的受力和步进规则。

Windows 玩家在 60 Hz 固定步长下输入 1.5 秒阵风，然后恢复静风。240 次采样的结果如下。回稳判定是两处角度都到零位 1° 以内，角速度都在 5°/秒以内，并保持到采样结束。CPU 时间取五组交替运行的中位数，每组计算 38,400 次同样的步进。 [验收及测量代码](../Assets/_Game/Validation/WorkshopAcceptance.cs)

| 指标 | 自然语言 | 详细规格 |
| --- | ---: | ---: |
| 鱼身最大角度 | 21.68° | 19.23° |
| 鱼尾最大相对角度 | 14.53° | 7.49° |
| 风停后回稳 | 1.133 秒 | 0.633 秒 |
| 每次更新的求解 CPU 时间 | 约 230 纳秒 | 约 120 纳秒 |

自然语言方案的尾摆更醒目。SproutHarbor选择详细规格的回摆，用更短的余晃表现木制铰链。两套动效在运行时用同一模型和材质。表里的 CPU 时间只覆盖弹簧求解，画面比较仍看实际摆幅和回稳过程。

在主工程构建后用 `Tools/TestGarden.ps1 -Workshop -Stills` 复跑。两种动效各完成拾取、制作、摆放和跨夜，另有一次关闭玩家后重新读档。可选的截图是 1600 × 900 JPG，输出到 `Artifacts/Carpentry`。 [Windows 验收脚本](../Tools/TestGarden.ps1)
