# 运动边缘与屋瓦接缝实验

## 哪些跳边来自渲染

栏杆、叶尖和帽檐横过像素中心时，覆盖的像素会改变。之前的 1600×900 试玩在原生比例使用 1× MSAA，也没有相机后处理抗锯齿。接近一像素的线条到了屏幕上，就容易在相邻帧里突然变粗、变细。Unity 17.6 的 SMAA 从当帧画面检测边缘，用面积与搜索查找表求出混合权重，然后混合边缘两侧的相邻像素。两档都沿用正交相机，没有使用上一帧的颜色缓存。[Unity URP 抗锯齿](https://docs.unity.com/en-us/engine/6000.0/manual/render-pipelines/universal-render-pipeline/anti-aliasing) · [SMAA 原论文和实现材料](https://iryoku.com/smaa/)

屋瓦内部还有一种跳边。在 Blender 中检查已保存的鸡舍发现，屋面有 **40 对**几何片在同一个深度平面上叠在一起。最大的几组平面重叠区域约为 3.6 cm × 26.3 cm。相机一动，同一个屏幕像素可能轮流显示相邻瓦片。遇到这种画面，要回模型处理深度关系。

## 两种委托的首稿

从 `ff00470` 启动两位 GPT-6 Luna 子智能体，给两组相同的目标。「让SproutHarbor在走动、拉近拉远时，屋檐、栏杆、草叶和角色外缘看起来更稳更干净，保留绘本画面的清晰度。方法你自己判断。」Vibe 只另外拿到文件边界与相机接口。Spec 另有原生 1600×900、使用 URP 原生 SMAA、优先细节、关注帧时、界面与其他画风保持独立等约束。Vibe 自行选了 SMAA High，Spec 在指定的算法里选了 Medium。Spec 首稿用的 `AntialiasingMode.SMAA` 与当前 API 的枚举名字不符，接入时改为 `SubpixelMorphologicalAntiAliasing`。

| 观察项 | Vibe | Spec |
| --- | --- | --- |
| 选择 | SMAA High | SMAA Medium |
| 鸡舍移镜残差，首轮 | 4.17 | 4.07 |
| 鸡舍边缘误差，首轮 | 11.67 | 11.66 |
| 鸡舍平坦区域亮度偏移，首轮 | 7.51 | 7.51 |

同机位关闭抗锯齿时，鸡舍移镜残差 5.91、边缘误差 5.05。两份首稿虽然减少了部分残差，整个画面仍被压暗，连平坦草地也变色。桌面和移动的 URP Asset 都引用了 Unity 示例的 Volume Profile，打开后处理时会一起打开 Neutral 色调映射、Bloom 和暗角。SproutHarbor的光照已经在自有着色器里完成，最终把两套管线上的示例 Profile 引用移开。两档抗锯齿和默认的天空、材质色分别控制。首轮的源码及实测以本地提交 `065037a` 保存。 [首轮像素数据](Measurements/EdgeStabilityFirst-frames.csv) · [首轮帧时](Measurements/EdgeStabilityFirst-timings.csv)

## 回到模型处理叠面

Blender MCP 按原屋顶坡向重建搭接。上排瓦片的下缘略微抬起，压在下一排上，瓦缝下面有连续屋板。重测主屋面 **同平面重叠从 40 对变成 0 对**。鸡舍主体从 4,720 增到 4,776 个三角面，连同料槽和蛋窝的导出共 7,056 个三角面。重新生成了可编辑 Blender 工作台，只重导出鸡舍 FBX，另外八个源网格的坐标、面索引和 UV 与原来一致。[建模脚本](../Tools/model_chicken_yard.py) · [Blender 源文件](../ArtSource/ChickenYard.blend)

## 移镜复验

![上排比较关闭抗锯齿时的旧屋瓦与新屋瓦，下排比较帽檐的抗锯齿开关](Images/EdgeStability.jpg)

测试是 Windows 1600×900 的本机画面，固定作物、风相位和角色动作。每个机位微移六次，步长为横向约 0.23 像素、纵向约 0.11 像素，同时稍微改变正交尺寸。每步取同一机位的四个子像素位置，用线性亮度平均制作覆盖率参考。先算每个档位的画面与参考相差多少，再看这个差在相邻帧之间变了多少。后者记为移镜残差，把物体本来就该随相机移动的部分从误差里分开。计算时固定了时间并关掉 SSAO 的蓝噪声路径，供观察抗锯齿自身的行为。帧时和试玩使用正常光影。[验收代码](../Assets/_Game/Validation/HarborLightStudy.EdgeStability.cs)

| 机位 | 关闭抗锯齿 | Vibe 的 SMAA High | Spec 的 SMAA Medium | 中档改善 |
| --- | ---: | ---: | ---: | ---: |
| 晴日农场全景 | 5.29 | 4.45 | 4.29 | 19% |
| 晴日鸡舍 | 5.84 | 4.75 | 4.57 | 22% |
| 雨天早市 | 4.91 | 3.91 | 3.80 | 23% |

表中是三个机位的移镜残差，线性亮度放大到 0–255 后计算，可用同一行比较。修正模板调色后，三处平坦区域的平均亮度偏移都低于 0.07；首轮鸡舍是 7.51。三档之间，背包标题的 10,592 个像素均未出现任何 RGB 通道达到 2 个码值的差异。画风菜单的点击测试也覆盖了三档循环。SMAA 中档仍能保留连续的帽檐和细雨纹理，在首轮的三个机位里移镜误差均略低，当时作为默认。 [逐机位数据](Measurements/EdgeStability-frames.csv)

## 帧耗时与游戏设置

相机设置只在启动和换档时更新，SMAA 的边缘检测、权重和混合通道由 URP 自己执行。Intel Iris Xe、D3D11、原生 1600×900 下，晴雨各六轮，交替三种档位，预热 24 帧后每次最多采 64 帧。关闭档位的 GPU 帧时中位数为 10.53 ms。开启中档后按同轮做差，GPU 帧时中位增量约 **0.81 ms**，高档约 **0.88 ms**。单轮的差值有波动，选档主要依据本轮实机边缘数据。 [原始帧时](Measurements/EdgeStability-timings.csv)

右上角「画风 → 抗锯齿」可切换「关」「均衡」「精细」。「均衡」对应 Medium，「精细」对应 High。当前 Windows 默认「精细」，移动档默认「均衡」。关闭会恢复相机原来的设置，选择保存在本机。Windows 测得上述帧时，移动设备还没有实测。

Windows 普通农场验收通过，首轮使用中档的两分钟路线用时 120.01 秒。试玩完成收获、做汤、订单、播种和夏雨取蛋，并走过开启抗锯齿的农场与鸡舍。

```powershell
$stills = Join-Path $PWD 'Artifacts/EdgeStability/Recheck'
$log = Join-Path $PWD 'Logs/EdgeStability-Recheck.log'
.\Builds\Windows\SproutHarbor.exe -harbor-edge-study -force-d3d11 -screen-width 1600 -screen-height 900 -screen-fullscreen 0 -harbor-stills $stills -logFile $log
```
