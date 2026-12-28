# 鸡舍的日常行为与落脚实验

从农舍往西南走，到鸡舍旁按 E。晴天放小麦进草场，她会走到不同草丛，停下来啄两下。靠近围栏可以看到她抬头打量玩家。雨天小麦待在棚下，添谷料后就会低头啄食。游戏时间到 **18:30**，她会转身、沿木梯上坡、低头进窝。第二天再出来。鸡蛋仍在路边的托盘里收取，继续接入料理、卖货和出货。

《牧场物语》的手册给了晴天放牧、棚内喂食的玩法参考。《星布谷地》对云果靠近时会吃惊的介绍，也提示了一个表现原则，让居民通过动作回应眼前发生的事。SproutHarbor把这些线索用在自有角色小麦身上。 [《风之繁华集市》官方养殖说明](https://www.storyofseasons.com/grandbazaar/manuals/ps5/01/) · [《星布谷地》云果介绍](https://planet.hoyoverse.com/zh-tw/home?tab=1)

![旧版与新版鸡舍，同机位及晴雨归舍实机](Images/HenLife.jpg)

## 把日程接到模型上

气候、当天是否照料和农场时钟决定小麦的活动处。草场的停止点和回窝时间在数据里配置。归舍先回到栏内小路，再沿坡脚、门槛、屋内的顺序走。晴雨转换也沿同一路线下坡。在短而固定的围栏里，明确的路径点足以约束活动范围。脚落在哪一段木梯，就取那块梯板的高度。身体沿坡面平滑升降，两脚各自读脚下的台阶。

在 Blender 中重做了翅膀、尾羽和身体的过渡。将头、翅膀、尾巴和两脚各绑到自己的枢轴，身体压低时可以收翅，走路时翅、尾跟着重心轻摆。给喙尖放一个空物体作为接触基准。啄食后半段朝草梗或谷料转头，让喙尖抵近目标。灰米色羽根和暖白羽尖通过模型面角颜色存入 FBX。鸡从四个网格变为七个网格，三角面从 **7,900 减到 6,940**。修长坡道和草场则为鸡舍增加 **1,916** 个三角面。 [Blender 模型源](../ArtSource/ChickenYard.blend) · [模型导出](../Tools/model_chicken_yard.py) · [日程与路线](../Assets/_Game/Scripts/HarborHenRoutine.cs) · [运行时关节](../Assets/_Game/Scripts/HarborChickenYard.cs)

## 同一只鸡的两种落脚做法

让两个使用同型号的子智能体各自给出一个脚步函数。两份都用身体实际走过的距离驱动相位。Vibe 收到的是「走起来轻快、有踩到地的感觉，停下来也自然」，它用正弦摆动求脚的前后位置和抬脚。Spec 还收到步长、支撑阶段和地面约束，先把脚固定在地面，再让脚从后往前摆。接入时共用模型、路径、停走混合和朝向规则。 [Vibe 源码](../Assets/_Game/Experiments/HenGait/VibeHenGait.cs) · [Spec 源码](../Assets/_Game/Experiments/HenGait/SpecHenGait.cs)

![同一段直线时两种步态的实机姿势](Images/HenGait.jpg)

脚相对身体的前后位置要与身体前进抵消。比如身体向前走 2 厘米，处在支撑相的脚就相对身体向后挪 2 厘米。世界坐标中的脚尖停在同一处。这沿用了角色动画中对脚掌接触位置施加约束的思路。SproutHarbor的短步在运行时直接用步相求位置。 [威斯康星大学图形组的 Footskate Cleanup 论文](https://graphics.cs.wisc.edu/Papers/2002/KSG02/)

~~~csharp
float phase = Mathf.Repeat(distance / .30f + (right ? 0f : .5f), 1f);
if (phase < .60f)
{
    float t = phase / .60f;
    return new HenFootPose(Mathf.Lerp(.09f, -.09f, t), 0f, 0f);
}
~~~

## 实机测量

Windows 试玩在 **1600 × 900** 下运行两种步态。仿真实验用 1/120 秒固定间隔采样，在身体向前而且两次采样的脚都处在支撑相时，读 Unity 场景中该脚的位置。比率是这些样本里脚移过的距离之和，除以同批样本里身体移过的距离之和。两种支撑相定义不同，所以样本数也不同。

| 直走支撑阶段 | Vibe | Spec |
| --- | ---: | ---: |
| 相邻接地样本数 | 284 | 336 |
| 支撑脚滑动相对身体位移 | 49.87% | < 0.01% |
| 单样本最大水平滑动 | 5.64 mm | < 0.01 mm |

常规试玩采用 Spec。转身时先朝下一段路对齐再加速，坡道另检查通过门槛、到屋内，以及次晨沿坡去食槽。喙尖与选定接触点的距离分别为晴天 **< 0.1 mm**、雨天 **< 0.1 mm**。脚滑统计限定在直走的支撑阶段。 [实机验收源码](../Assets/_Game/Validation/HenLifeAcceptance.cs) · [原始读数](Measurements/HenGait.csv)

按项目的 Windows 构建流程打包后，指定 `-harbor-ranch-check -harbor-hen-study -harbor-hen-gait spec -force-d3d11 -screen-width 1600 -screen-height 900 -screen-fullscreen 0` 可复测。把 `spec` 换成 `vibe` 切换步态，添加 `-harbor-stills Artifacts/HenArt/Review` 可保留 JPG。