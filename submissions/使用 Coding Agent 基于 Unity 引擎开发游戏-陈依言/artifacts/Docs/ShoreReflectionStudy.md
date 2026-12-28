# 河岸倒影

SproutHarbor在「画风 → 岸景倒影」可以开关这项效果。沿岸看水面，晴天能辨认树冠和棚顶，雨天的轮廓更淡，雨圈和河水颜色依然可读。

![市场和河湾同机位的原版、Vibe、Spec 对照](Images/ShoreReflection.jpg)

## 水下的虚像和镜像相机

站在岸上看树，从树来的光经水面一点折向眼睛。把眼睛关于水平水面对称到水下，再用直线连接树和镜像眼睛，这条线与水面的交点就是那个反射点。也可以把从眼睛出发的视线延长到水下，它会指向树的对称位置，也就是虚像。两种几何解释共享同一个交点。平面水和镜子的镜像相机是常用实现，额外开销来自从镜像视角再绘制一次场景。[Unity Boat Attack 示例](https://github.com/Unity-Technologies/BoatAttack/blob/master/Packages/com.verasl.water-system/Scripts/Rendering/PlanarReflections.cs) · [Epic 的平面倒影说明](https://dev.epicgames.com/documentation/unreal-engine/reflections-environment-in-unreal-engine)

```csharp
var virtualEye = new Vector3(eye.x, 2f * surfaceY - eye.y, eye.z);
var forward = Vector3.Reflect(view.transform.forward, Vector3.up);
var up = Vector3.Reflect(view.transform.up, Vector3.up);
mirror.transform.SetPositionAndRotation(virtualEye, Quaternion.LookRotation(forward, up));
```

SproutHarbor沿用星炬学院西池的镜像相机思路。镜像相机的近裁剪面贴着水面，水面以下的物体在这次绘制中被截掉。镜像相机按一张有透明背景的贴图输出，再由水面 Shader 把自己的每个位置投影到同一台相机里。比如某个水面像素在镜像相机中落到树冠所在的位置，Shader 就让相应的树色参与这一个水面像素的着色。[斜裁剪的推导](https://terathon.com/lengyel/Lengyel-Oblique.pdf) · [SproutHarbor镜像相机](../Assets/_Game/Scripts/HarborShoreReflection.cs)

```hlsl
float4 clip = mul(_HarborShoreVP, float4(surfaceWS, 1));
float2 uv = .5 + .5 * clip.xy / clip.w;
// 用轻微波纹扰动 UV，再取样镜像相机的颜色和覆盖率。
```

水面法线在变化，所以采样点也会随波纹轻轻移动。过滤时一起处理颜色和覆盖率，透明边缘仍能过渡到原有河水。Spec 按菲涅耳角度调节反射强度，并为俯视画面保留适度的美术权重。SSAO 同时用于SproutHarbor的桌面主画面，用相机深度推导邻近环境遮挡，绘本材质读取它来压暗接触处的间接光。岸景倒影使用单独的镜像画面。[水面投影和取样](../Assets/_Game/Shaders/Water/HarborShoreReflection.hlsl) · [反射的菲涅耳关系](https://pbr-book.org/4ed/Reflection_Models/Specular_Reflection_and_Transmission) · [SproutHarbor SSAO 实机记录](GroundContactAgentStudy.md)

## 两种委托共用同一张镜像图

两名独立子智能体使用相同轻量模型，只各自完成一段水面合成代码。主会话统一接入镜像画面、材质和实机路径。Vibe 根据画面描述选了对角三点过滤和蓝绿色调，雨天过滤更软。Spec 按详细规格使用三点横向过滤、角度权重和雨天减弱。Spec 初稿把接口已经换算过的掠射因子又取了一次补值，经校核修正为掠射时反射更强。下表和实机图使用修正后的代码。正式版采用 Spec 让雨天倒影退到雨圈下方。[Vibe 合成](../Assets/_Game/Shaders/Water/ShoreVibe.hlsl) · [Spec 合成](../Assets/_Game/Shaders/Water/ShoreSpec.hlsl)

实机只把市场棚顶从镜像相机的捕捉层移开，仍让主相机绘制原棚顶。水中有 **19,658** 个像素达到变化阈值，岸上变化为 **0**。测试方块横移后，倒影在捕捉图上位移 **26.64 像素**；沉到水下后，方块在捕捉图里对应的像素为 **0**。切回关闭可恢复原帧，镜头切到农舍门前时额外捕捉次数为 **0**。[实机判定](../Assets/_Game/Validation/HarborLightStudy.Shore.cs) · [原始画面测量](Measurements/ShoreReflection-frames.csv)

## 捕捉预算与实机帧时

以 **1600 × 900** 主画面为例，首轮镜像图是 **400 × 225**。当前桌面的默认 Spec 用 **600 × 338**，Vibe 继续使用 **400 × 225**。独立渲染器只捕捉标记过的岸景，避免为倒影计算阴影、SSAO 和后处理。河岸进入视野才更新，正常连续移动最频繁每秒更新 15 次，遇到镜头跃迁或画风切换会提前刷新；两次更新间沿用对应的图和投影矩阵。[捕捉预算与设置](../Assets/_Game/Scripts/HarborShoreReflection.cs) · [镜像渲染器](../Assets/Settings/ShoreReflection_Renderer.asset)

首轮在 Intel Iris Xe、Direct3D 11、原生 1600 × 900 下晴雨各六轮交替测量，使用的是 400 × 225 镜像图。表内是各轮 GPU 中位帧时的中位数。正式版同轮相对关闭的 GPU 增量中位数为晴天 **0.34 ms**、雨天 **0.30 ms**，各轮波动见原表。[逐轮计时](Measurements/ShoreReflection-timings.csv)

| 模式 | 晴天 GPU 中位帧时 | 雨天 GPU 中位帧时 |
| --- | ---: | ---: |
| 关闭 | 9.41 ms | 10.44 ms |
| Vibe | 9.47 ms | 11.97 ms |
| Spec | 9.40 ms | 10.74 ms |

```powershell
.\Tools\BuildWindows.ps1
.\Builds\Windows\SproutHarbor.exe -harbor-shore-study -force-d3d11 -screen-width 1600 -screen-height 900 -screen-fullscreen 0 -harbor-stills "Artifacts/ShoreReflection/Local" -logFile "Logs/ShoreReflection-Local.log"
```

启动试玩时，用 `-harbor-shore-reflection off`、`vibe` 或 `spec` 可以选择初始模式。
