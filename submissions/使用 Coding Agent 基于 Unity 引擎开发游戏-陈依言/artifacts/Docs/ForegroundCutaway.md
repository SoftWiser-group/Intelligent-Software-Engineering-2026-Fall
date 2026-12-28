# 让农夫在树冠和屋檐后仍然看得见

农夫走到西南果园的两棵树之间，原来的镜头已经把人物留在屏幕里。前面那棵树仍挡住脸和上身。绕到农舍后侧时，屋面甚至能盖住整个人。俯视游戏常把人物和可走区域的辨识度当作场景制作的一部分。《暗黑破坏神 IV》的场景制作说明提到，要从游玩镜头检查玩家活动区域的轮廓和细节密度。SproutHarbor用局部前景淡出解决这两个站位。 [暴雪的场景制作说明](https://news.blizzard.com/en-us/article/23788294/diablo-iv-quarterly-updatemarch-2022)

![SproutHarbor西南果园和农舍后侧的同机位遮挡对照](Images/ForegroundCutaway.jpg)

在右上角「画风」里切换「前景淡出」。它默认开启，独立于场景画风，普通游玩的选择会存到本机。树冠上可采的蜜橘保留自己的颜色和形状，穿过之后原来的树冠、屋面和棚布会恢复。

## 画面怎样变化

镜头定下来以后，以农夫的腿部到帽沿为范围，构造一个沿身体拉长的胶囊。先用扩张后的模型包围盒筛掉明显挡不到这块区域的物体。需要处理的模型暂时使用一个共享材质变体，原本的颜色、风动和投影材质都沿用。离开范围再还原。场景配置中的 `cameraOccluder` 让同类模型能复用这套做法。 [镜头与材质切换](../Assets/_Game/Scripts/HarborForegroundCutaway.cs) · [场景配置](../Assets/_Game/Resources/SceneLooks.json)

每个像素先算自己落在胶囊的什么位置，再按相机方向检查深度。身体中央露得更多，边缘逐渐保留更多前景。最后用固定的 4 × 4 阈值决定这个像素是否写入屏幕。Unity Shader Graph 的 Dither 节点同样使用屏幕像素和周期阈值来做覆盖。这里手写同类运算，色彩通道和 `DepthOnly` 调用同一个裁切函数。两个通道对同一像素得出同一结果，地面和人物仍接受原来的投影。 [Unity Dither 节点](https://docs.unity3d.com/Packages/com.unity.shadergraph@17.0/manual/Dither-Node.html) · [Unity URP 深度通道](https://docs.unity3d.com/6000.0/Documentation/Manual/urp/writing-shaders-urp-depth-only.html) · [SproutHarbor HLSL](../Assets/_Game/Shaders/HarborForegroundCutaway.hlsl)

核心计算可以简化成下面几行。`distanceSquared` 是像素到胶囊中轴在镜头平面上的距离平方，`fromActor.z` 越大表示像素越靠近相机。最后一行的参数小于零时，GPU 跳过这个像素。

~~~hlsl
float radial = 1.0 - smoothstep(0.52 * 0.52, 0.85 * 0.85, distanceSquared);
float front = smoothstep(0.07, 0.25, fromActor.z);
clip(1.0 - radial * front - HarborBayer4(pixels));
~~~

局部淡出让移动和采果时的构图连续，周围完整的屋顶和树冠仍给得出方向。拉近镜头时能看见边缘的细点，这是固定像素阈值的颗粒感，在「画风」中可以随时关闭。

## 同机位实测

Windows 1600 × 900，固定人物、相机、光照和风动时钟。每次先渲染正常画面，再让人物只投影以找出它原本可见的像素。无前景参考也保留了树木和建筑的投影。以任一 RGB 通道变化至少 8/255 为计数标准。图为这些原生画面的相同范围裁切。 [实机对照脚本](../Assets/_Game/Validation/ForegroundCutawayStudy.cs)

| 机位 | 关闭时可见的人物像素 | 开启时可见的人物像素 | 无前景参考 | 可见比例变化 |
| --- | ---: | ---: | ---: | --- |
| 西南果园 | 2,408 | 21,849 | 22,048 | 10.9% → 99.1% |
| 农舍后侧 | 0 | 21,668 | 22,024 | 0% → 98.4% |

在这两个机位，胶囊测试区外、重复取样、关回效果的差异均为零。开阔菜畦使用原来的材质，实机差异为零。把一枚蜜橘放进淡出范围的投影内做单独取样，圆冠、层叠叶冠和手绘叶冠三种模式的果实像素都没有变化。

Intel Iris Xe、Direct3D 11 下，同一果园机位交替先开或先关，做五对整帧计时。每次预热 14 帧，之后取 42 帧。开启减关闭的中位数为 **+0.046 毫秒**，五对范围是 **−0.404 至 +0.875 毫秒**。单对波动大于中位数，记录作为这台机器上的量级参考。 [原始配对记录](Measurements/ForegroundTiming.csv) · [复验入口](../Tools/TestForegroundWindows.ps1)
