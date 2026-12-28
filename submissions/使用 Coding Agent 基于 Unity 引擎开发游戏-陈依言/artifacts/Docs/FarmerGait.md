# 农夫的脚怎样落地

旧步态把输入强度当成步幅，再按时间摆动大腿。人在直道走时，大腿会随步幅来回摆。按住前进顶着木屋时，胶囊控制器已经停下，输入仍然会把腿往前后摇。新版保留原来的走、跑和碰撞参数，从角色实际走出的水平距离推进动画。

```csharp
Vector3 before = Player.position;
controller.Move(desired + Vector3.down * (3f * dt));
var travel = Flat(Player.position - before);
rig.SetMotorTravel(travel);
```

Unity 的 CharacterController 会让碰撞约束 `Move` 请求。记录移动前后的位置，可以直接判断这一帧到底走了多少。按住 Shift 切换的是已有的角色跑速，脚步会跟着实际移动变化。[Unity 的 CharacterController.Move](https://docs.unity3d.com/6000.0/Documentation/ScriptReference/CharacterController.Move.html) · [SproutHarbor的角色移动](../Assets/_Game/Scripts/HarborGame.cs)

## 一只脚站稳，另一只脚往前

Blender 将每条腿整理为大腿、小腿和靴。Unity 保留原有髋轴，绑定膝和踝后用两个腿段去解靴底位置。膝部和靴筒有连续的重叠轮廓，在弯腿时能遮住接缝。靴底的接地高度和脚印尺寸沿用旧版，增加的四个网格供玩家角色使用。[Blender 模型制作](../Tools/model_harbor.py)

动作按两段走。支撑段锁住上一帧确定的世界坐标。摆动段从上一个支撑点抬起，逐渐靠近预计落点。走路的支撑时间长一些，跑步的支撑时间更短。转身过程中保留已经站稳的脚，下一脚的落点随新方向转过去。松手时，两只脚有短暂的先后归位，浇水和摘菜沿用自己的手部动作。[腿部和步态代码](../Assets/_Game/Scripts/FarmerRig.Gait.cs)

脚底接触地面时固定在世界空间，是 Kovar、Schreiner 与 Gleicher 用来处理滑步的基本约束。SproutHarbor以当前平坦河湾与菜畦的地面高度为输入，解两条短腿的姿态，并适当降低身体来覆盖支撑距离。[原研究与作者演示](https://research.cs.wisc.edu/graphics/Gallery/kovar.vol/Cleanup/)

## 同样走一段路，量的是靴底

Windows 验收在同一个正式模型上切两种算法。60 Hz 固定步进驱动真正的胶囊控制器，每条直线运行 1.70 秒。按新版的连续支撑时间窗，对新旧两组在相同帧的鞋底水平位移求和，再除以总触地时间。另有顶木屋前墙、松手回正和立即反向用例。对照图展示姿态，滑步数值来自每个采样帧鞋底绑定点的世界坐标。[可复跑的验收](../Assets/_Game/Validation/FarmerGaitAcceptance.cs)

停步测试初版把鞋底三维位置都减去了碰撞体根节点。这个用例中，根节点在行走后高出 4.5 厘米，两只鞋在世界里却已回到原来的高度和水平站姿。新版的判断直接使用世界鞋底高度，再单独量相对角色的水平位置，避免胶囊体高度影响鞋底结论。

![正式模型在匹配的跑步帧使用两种腿部算法](Images/FarmerGait.jpg)

| 同轨迹用例 | 角色实际前进 | 旧版鞋底水平速度 | 新版鞋底水平速度 |
| --- | ---: | ---: | ---: |
| 走路，1.70 秒 | 5.185 米 | 3.039 米/秒 | 0.000 米/秒 |
| 跑步，1.70 秒 | 8.330 米 | 4.943 米/秒 | 0.000 米/秒 |
| 持续顶住木屋，取后 0.60 秒 | 0 米 | 0.685 米/秒 | 0.000 米/秒 |

走、跑两行只统计共同的支撑时间窗。顶墙行统计两只靴子在取样期的平均横向速度。表中数值保留三位小数。旧、新两版的直线根轨迹在逐帧对照中相同。松手后，双靴在 0.20 秒内回到站姿容差内。反向仍在 22 帧内走出 1.118 米，最大单帧鞋位变化为 0.125 米。

把鞋底速度限制一直开着的中间版消除了反向的大跳，却让直线跑步支撑段仍滑了 2.516 米/秒。正式版只在急转及下一步的接续阶段接管落点速度，直线仍锁定支撑脚。这样留下快跑的腿部节奏，也能在新方向尚未站稳时接上前一步。[实现](../Assets/_Game/Scripts/FarmerRig.Gait.cs) · [验证](../Assets/_Game/Validation/FarmerGaitAcceptance.cs)
