# 河湾花丛和灌木怎样随风动

栅栏边和市集入口在常用镜头里一直可见。新版灌木用几组各有朝向的枝叶撑起轮廓，花丛有不同高度的花茎、花瓣和侧叶。背光时仍能看见花和叶的轮廓，走到近处可以辨认花心和叶片的折线。 [可编辑 Blender 模型](../ArtSource/BorderPlants.blend) · [建模脚本](../Tools/model_border_plants.py)

同样的 12 丛灌木和 17 丛花，三角形从 77,648 减到 60,384。给灌木增加的枝叶用低面数造出折面。花丛把原来的球形花瓣换成杯形轮廓，让三角形更多地用于剪影和弧度。

## 整株慢摆，枝梢快颤

《Crysis》把植物动画拆成整株的主弯曲和枝叶的细节弯曲。Unity 的风吹草木示例用 UV 遮罩固定底部。SproutHarbor把这两种做法放进同一个顶点函数。外层枝叶跟风摇，朝各方向展开的叶片再叠加一点局部快颤。 [Crytek 技术章节](https://developer.nvidia.com/gpugems/gpugems3/part-iii-rendering/chapter-16-vegetation-procedural-animation-and-shading-crysis) · [Unity 顶点动画示例](https://unity.com/blog/engine-platform/creating-animated-materials-with-shader-graph)

Blender 网格的第一个 UV 层装了这两组数据。U 是枝簇相位，给不同枝条错开颤动时机。同一朵花的花瓣跟着它的花茎走。V 是弯曲权重，根部与硬茎为 0，向枝梢递增。植株的世界位置再给整株摆动错开相位，所以重复用了同一个 FBX 的花丛也会先后摆动。颜色继续用原有的顶点色，季节照样能把叶片向秋色或冬色偏移。 [模型 UV](../Tools/model_border_plants.py) · [风动函数](../Assets/_Game/Shaders/BorderPlantWind.hlsl)

```hlsl
float mainBend = _HarborBorderWind * .075 * sway * weight * (.35 + .65 * weight);
float leafBend = _HarborBorderWind * .019 * flutter * weight * weight;
float3 offsetWS = float3(mainBend - .47 * leafBend,
                         -.12 * abs(mainBend),
                         .47 * mainBend + leafBend);
```

权重为 0 时三个方向的位移都为 0。函数先按世界米算位移，再转回对象空间。这样旋转一丛花时，现场的当地风向保持一致。晴天的强度倍率取 1，雨天取 1.6。正面、深度、投影都用同一个函数，裁剪盒给最远的枝梢留了余量。花丛和灌木继续各用一个网格和一个材质槽，GPU 推进摆动。 [URP 各通道](../Assets/_Game/Shaders/HarborPaint.shader) · [天气强度](../Assets/_Game/Scripts/HarborSceneLooks.cs)

![原模型与新版轮廓，以及同机位风动开关](Images/BorderWind.jpg)

## 实机怎么区分根部滑动与正常弯曲

固定 Windows 实机的晴天机位和画风，锁定树冠与水面时间，分别读两次枝叶风相。再原地关掉花丛和灌木各自的风动材质，核对两种植株都参与了变化。在侧面用正交相机读取根部轮廓。验证脚本还暂时模拟整株横移 7 厘米，让同一个视觉判定看到会把花根拖离原处的做法。 [同帧验收](../Assets/_Game/Validation/BorderWindAcceptance.cs) · [运行脚本](../Tools/TestWindows.ps1)

任一颜色通道相差至少 6/255 即计为变化。两次启用风动的完整画面相差 201,405 像素，包含枝叶和投影。关闭两组风材质以及恢复同一相位时，差异为零。两组根部的轮廓差异也是零。模拟的整株横移在灌木根部改变了 728 个像素，在花丛根部改变了 710 个像素。

| 测区 | 根部轮廓中的像素 | 正常弯曲时变化 | 整株平移 7 厘米时变化 |
| --- | ---: | ---: | ---: |
| 灌木 | 1,675 | 0 | 728 |
| 花丛 | 355 | 0 | 710 |
