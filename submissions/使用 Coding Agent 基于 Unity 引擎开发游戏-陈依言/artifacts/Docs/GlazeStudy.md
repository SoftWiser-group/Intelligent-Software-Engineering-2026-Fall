# 青瓷和搪瓷的釉面

河岸灶台的青瓷碗和搪瓷锅使用同一套釉面着色。碗身和锅壁随视角出现柔和亮带，汤面、木勺、黄铜装饰和露陶脚都按各自原有材质受光。木勺、案板和柜板也启用了已有的顺纹高光与晴雨处理，整项随「画风 → 场景材质」开关。[木纹做法](ShelterAndMaterials.md) · [材质配置](../Assets/_Game/Resources/SceneLooks.json)

## 从 Blender 标记到游戏像素

在 Blender 的第二组 UV 中，`x` 仍记录表面家族，`y` 记录上过釉的面角。独立控制锅与碗的釉强度和粗糙度，同类资产可以继续复用。重新导入 FBX 后逐个比较顶点位置和三角数，锅有 560 个釉面面角、碗有 1,152 个，几何检查一致。颜色纹理的蓝通道原本就是瓷面细纹，Shader 同一次采样得到它来稍微扰动釉层粗糙度。[Blender 源场景](../ArtSource/KitchenWorkshop.blend) · [上釉面标记脚本](../Tools/model_kitchen.py) · [游戏内接线](../Assets/_Game/Shaders/HarborPaint.shader)

## 两种代理方案

Vibe 按「好像有一层釉、随视角移动、雨天保留少量亮色」自行决定，用软天空反射和一笔方向高光叠在基色上。Spec 同时收到菲涅耳、粗糙度、局部混合和性能约束，用折射率约 1.5 的介电釉层近似，正向反射率从 0.04 起，掠视时提高反射并相应减少基色。两份初稿使用同一模型、同一面角遮罩、同一组场景光和相机。[Vibe 实现](../Assets/_Game/Shaders/Glaze/Vibe.hlsl) · [Spec 实现](../Assets/_Game/Shaders/Glaze/Spec.hlsl) · [Khronos 清漆层](https://github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khronos/KHR_materials_clearcoat/README.md#layering)

首轮的 Spec 把天空和地面估出的环境色又乘一次很窄的直射波瓣，掠看时波瓣几乎变成零，基色却继续被菲涅耳压暗。用均匀环境色 0.44、底色 0.22、釉强度 0.68 代入首稿，掠视得到约 0.070。把环境色视为已经滤过的入射光，修正后同条件是约 0.370。方向性波瓣只对太阳光使用。粗糙度越高，天空与地面交界在反射里越柔。SproutHarbor用这两个方向的颜色近似环境反射，并用有上限的余弦幂近似直射高光。[Filament 的清漆环境反射](https://google.github.io/filament/Filament.md.html#lighting/imagebasedlights/clearcoat)

```hlsl
half grazing = 1.0h - saturate(dot(i.normalWS, i.viewWS));
half coat = saturate(i.coverage) * (.04h + .96h * Pow4(grazing) * grazing);
half3 result = lerp(baseColor, environment + direct, coat);
```

## 农场实机

![青瓷碗和搪瓷锅的关闭、Vibe 与修正 Spec 实机对照](Images/KitchenGlaze.jpg)

同机位在原生 1600 × 900 读取压缩前的画面。同一帧先读取釉面遮罩，再分别关闭与开启效果。四个机位中，非釉面的显著变化均为 0。修正的 Spec 在晴天让亮度至少增加 4 个码值的釉面像素由首稿的 615 增到 **8,805**，也保留了雨天的亮带。海岸预设原先把锅壁高光按金属叠上去，釉层接管后锅身整体比原来深，掠视亮带仍随镜头移动。[逐帧原始数据](Measurements/KitchenGlaze-frames.csv) · [实机验收](../Assets/_Game/Validation/HarborLightStudy.Glaze.cs)

| 配置 | 晴天釉面平均亮度变化 | 雨天釉面平均亮度变化 |
| --- | ---: | ---: |
| Vibe | +3.43 | +3.42 |
| Spec 首稿 | -3.15 | -3.15 |
| Spec 修正后 | +3.84 | +3.77 |

正式版选修正的 Spec。Intel Iris Xe、D3D11 下，晴雨各六轮配对。正式版相对关闭的整帧 GPU 中位差为晴天 **+0.14 ms**、雨天 **-0.38 ms**，逐轮有波动。这个量级的测试适合检查开销有没有明显增长。两种版本沿用原有绘制和纹理采样。[逐轮 GPU 记录](Measurements/KitchenGlaze-timings.csv)

```powershell
.\Tools\BuildWindows.ps1
.\Builds\Windows\SproutHarbor.exe -harbor-glaze-study -force-d3d11 -screen-width 1600 -screen-height 900 -screen-fullscreen 0 -harbor-stills "Artifacts/GlazeStudy/Local" -logFile "Logs/Glaze-Local.log"
```
