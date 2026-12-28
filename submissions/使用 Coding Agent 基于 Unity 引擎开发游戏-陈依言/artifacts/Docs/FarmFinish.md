# SproutHarbor农场的材质与画面层次

之前的游戏机位里，草地大体是同一块黄绿色，土路从头到尾都有相近的亮度和纹理密度。磨损、地形和地面的表面颗粒彼此争夺注意力，去摊位的路也在柜台前断开。《星布谷地》的发行画面可以用来比较草地、铺装和交互物如何形成各自清楚的大色块。SproutHarbor沿用自己的农舍、摊位和斜俯视机位。[《星布谷地》发行方截图](https://play.google.com/store/apps/details?id=com.HoYoverse.Planet)

![同一相机、天气、时刻下的农场实机对照](Images/FarmFinish.jpg)

## 按相机距离组织材质

| 观察尺度 | 处理 |
| --- | --- |
| 整片农场 | 菜地周围留一块较暖的空地，果树下、围栏后和近岸各有自己的草色。颜色以游戏里的米为单位布置，角色移动时不会贴着屏幕滑动。 |
| 沿路行走 | 路心是踩实的暖色泥土，路肩逐渐混回当地草色。摊位外铺了 26 块手工配色的石板，保留不规则缝隙，蓝绣球放在石铺外。 |
| 走近观察 | 降低泥土、石和耕土的细纹反差，把较明显的变化留给压痕和石缝。河面把规律的亮纹压淡，拉开波纹的疏密，近岸的水深过渡和岸景倒影继续参与合成。 |

草地内部每隔约 0.72 米放置一个绘制颜色的顶点，再以原岸线为边界做约束三角剖分。顶点存储预先绘制的颜色，Unity 在三角形内部插值。颜色过渡和几何轮廓一起留在 Blender 源文件里。沙坡顶端共用同一草色，并从岸边平滑过渡到各区颜色。制作工具检查草地所有颜色都落在材质的草色范围内，季节更换时可以统一调色。[Blender 约束三角剖分](https://docs.blender.org/api/main/mathutils.geometry.html#mathutils.geometry.delaunay_2d_cdt) · [Unity 顶点色](https://docs.unity3d.com/6000.0/Documentation/ScriptReference/Mesh.SetColors.html)

下面一段是生成草地色块的核心。宽度和深度以米计，越靠近某处地标，局部颜色占比越大。道路外缘取同一位置的草色，避免出现一圈独立的描边。

~~~python
for cx, cz, rx, rz, tint, amount in WASHES:
    distance_sq = ((x - cx) / rx) ** 2 + ((z - cz) / rz) ** 2
    color = blend(color, tint, exp(-distance_sq) * amount)
~~~

[草地调色与导出](../Tools/paint_farm_ground.py) · [路肩和石铺](../Tools/model_farm_lane.py) · [路土和岩层贴图](../Tools/make_terrain_brush.py) · [绘本预设](../Assets/_Game/Resources/SceneLooks.json)

## 实机复核

两张总览使用同一位角色、12:30 的晴天、相同机位和渲染比例。原帧均为 1600 × 900，实机对比为 JPEG。浅滩、斜坡和深处的深度取样依次为 112、180、254，岸顶的行走碰撞检查通过。Windows 构建、地表材质、晴雨、昼夜和早市路线均通过，早市从春末拔萝卜走到夏雨中收蛋，用时 120 秒。

在 Intel Iris Xe、D3D11 下，以 1600 × 900 的同一近岸机位测量正式岸型。每种天气跑六轮，表中是各轮整帧 GPU 中位数的中位数。晴天两次新版读数差异较大，保留两次运行供比较。[逐轮帧时](Measurements/FarmFinishTimings.csv)

| 构建 | 晴天 | 雨天 |
| --- | ---: | ---: |
| 旧构建 | 7.85 ms | 7.93 ms |
| 新构建首测 | 9.58 ms | 7.87 ms |
| 新构建单独复测 | 7.37 ms | 7.46 ms |

林冠的叶团轮廓偏简化，人物在帽檐下的阴影偏硬。这两个问题在近景里更明显。

~~~powershell
.\Tools\BuildWindows.ps1
.\Builds\Windows\SproutHarbor.exe -harbor-bank-study -force-d3d11 -screen-width 1600 -screen-height 900 -screen-fullscreen 0 -harbor-stills "Artifacts/FarmFinish/Bank" -logFile "Logs/FarmFinish-Bank.log"
.\Tools\TestWindows.ps1 -LogName "FarmFinish-Gameplay.log"
.\Tools\TestMarketMorning.ps1 -LogName "FarmFinish-Market.log"
~~~
