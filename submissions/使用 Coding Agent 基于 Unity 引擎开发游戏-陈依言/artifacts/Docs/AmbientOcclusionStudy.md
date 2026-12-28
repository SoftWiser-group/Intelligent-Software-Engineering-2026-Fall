# SproutHarbor的屏幕空间环境遮蔽

桌面试玩的「画风 → 环境遮蔽」会开关 URP 的 SSAO。鸡舍栏脚、坡道底和农舍门阶适合对照这些附近表面怎样相互压暗。这个开关会记住选择，单独控制渲染器的 SSAO 通道。地面已有的手绘接地影仍由「接地阴影」开关控制。[玩家设置](../Assets/_Game/Scripts/HarborGame.AmbientOcclusion.cs) · [桌面渲染器](../Assets/Settings/PC_Renderer.asset)

![鸡舍和农舍的原生 1600×900 实机帧裁切对照](Images/AmbientOcclusion.jpg)

## 深度图怎样变成暗部

游戏先绘制相机看到的表面深度。靠近墙角或栏脚时，同一个像素周围有更多离它很近的表面，天空和远处环境发来的光更难填进缝里。SSAO 从深度估算表面方向，再用周围几个深度样本近似这个遮挡。首轮实验以半分辨率的 800 × 450 中间图和八采样计算。当前 Windows 默认在 1600 × 900 主画面下用同分辨率的遮蔽图和十二采样。双边过滤把采样痕迹柔化，同时利用表面方向让过滤尽量停在轮廓附近。[Unity 的深度来源、采样和过滤设置](https://docs.unity.com/en-us/engine/6000.0/manual/lighting-overview/lighting/shadows-in-urp/post-processing-ssao/ssao-renderer-feature-reference)

绘本材质读出遮蔽值后，用它调整天空和地面补光。同一处已有手绘接地影时，着色器选两种因子的较大值。人物用较弱的屏幕遮蔽，避免皮肤与衣服的交界过重。[绘本着色代码](../Assets/_Game/Shaders/HarborPaint.shader)

```hlsl
AmbientOcclusionFactor ao = GetScreenSpaceAmbientOcclusion(GetNormalizedScreenSpaceUV(i.positionCS));
half screenContact = (1.0h - ao.indirectAmbientOcclusion) * lerp(.86h, .36h, _HarborCharacterResponse);
half skyContact = max(contact, screenContact);
indirect *= 1.0h - skyContact * half3(.53h, .43h, .31h);
```

蓝噪声方案逐帧换取样图和偏移，静止几何的估算结果也会轻微变化。交错梯度噪声用屏幕坐标和样本序号决定取样方向，固定镜头时取样能重复。平移后，原来同一根栏柱落在屏幕上的位置改变，固定模式依然会有少量跳动。[Unity 的两种噪声选项](https://docs.unity.com/en-us/engine/6000.0/manual/lighting-overview/lighting/shadows-in-urp/post-processing-ssao/ssao-renderer-feature-reference) · [Jimenez 在 SIGGRAPH 分享的交错梯度取样](https://www.iryoku.com/next-generation-post-processing-in-call-of-duty-advanced-warfare/)

## 两份委托的交付和接入

两个独立子智能体使用相同的轻量模型，分别交付内置 SSAO 的配置。在主工程依次应用每套配置，用同一条 Windows 构建和验收路线比较。

- **Vibe** 只收到玩家目标，要求栏脚等处有自然的暗部、镜头停下时画面干净、帧率稳。它选了蓝噪声、很短的半径、偏高的强度和深度法线。首稿的鸡舍和农舍机位，达到 2 个亮度码值的暗化像素数都是 **0**。绘本材质有 `DepthOnly`，没有它要求的 `DepthNormals` Pass。主会话只改法线来源，让 URP 从已有的深度重建法线。暗部出现了，效果仍集中在很窄的一圈。
- **Spec** 同时收到与工程已有做法匹配的法线来源、半分辨率、八采样、双边过滤和静止画面验收条件。它选交错梯度取样。此版本 URP 对蓝噪声的半径标量乘 1.5，故界面里的 0.28 对应 0.42。用 0.42 作为固定取样的起点，两种内核的取样距离分布仍有差异。

| 配置 | 取样 | 法线来源 | 半径界面值 | 样本 | 强度 |
| --- | --- | --- | ---: | ---: | ---: |
| 原版 | 蓝噪声 | 深度重建 | 0.28 | 8 | 0.78 |
| Vibe 首稿 | 蓝噪声 | 深度法线通道 | 0.08 | 8 | 1.10 |
| Vibe 接入后 | 蓝噪声 | 深度重建 | 0.08 | 8 | 1.10 |
| Spec | 交错梯度 | 深度重建 | 0.42 | 8 | 0.78 |
| 主会话补测 | 交错梯度 | 深度重建 | 0.36 | 4 | 0.78 |

## 同机位怎样看稳定性

鸡舍、农舍各取八帧静止画面，再以正交相机每帧平移一个输出像素取八帧。每个位置当帧分别在 SSAO 关闭和开启时读回颜色，以两张图的亮度差表示遮蔽贡献。平移时先对齐同一个世界位置，跳过关闭画面本身亮度变化大于 1/255 的像素，再比较 AO 层。下表暗化数取静止序列中位数，稳定性取七个相邻帧对的中位数。原图保存为 JPEG，数值来自压缩前的像素。[验收代码](../Assets/_Game/Validation/HarborLightStudy.AmbientOcclusion.cs) · [逐帧数据](Measurements/AmbientOcclusion-frames.csv)

| 配置 | 鸡舍暗化 ≥ 2/255 的像素 | 农舍暗化 ≥ 2/255 的像素 | 静止平均波动，鸡舍 / 农舍 | 平移平均波动，鸡舍 / 农舍 |
| --- | ---: | ---: | ---: | ---: |
| 原版 | 159,498 | 205,918 | 0.365 / 0.431 | 0.442 / 0.556 |
| Vibe 首稿 | 0 | 0 | 无可测遮蔽 | 无可测遮蔽 |
| Vibe 接入后 | 184 | 601 | 0.449 / 0.540 | 0.490 / 0.601 |
| Spec · 正式版 | 278,501 | 321,377 | 0.000 / 0.000 | 0.219 / 0.383 |
| 四采样补测 | 249,787 | 286,664 | 0.000 / 0.000 | 0.236 / 0.387 |

静止和移镜的波动以 0–255 亮度码值为单位。范围太小的配置会只影响很少的像素，所以同时看暗部覆盖和波动。固定取样在这两处静止机位的遮蔽贡献逐帧相同，缓慢平移时也比原版稳定。范围较窄的 Vibe 在当前正交视距下仍很浅。

## 画面与 GPU 取舍

在 Intel Iris Xe、Direct3D 11、1600 × 900、渲染比例 1 下，每种天气各做六轮开启与关闭的交替配对。每轮预热后取最多 64 帧的 GPU 中位数。表中开销为同一轮先用开启减关闭，再对六轮取中位数。Vibe 首稿只用于检查接入，GPU 比较使用能产生遮蔽的修正版。[逐轮计时](Measurements/AmbientOcclusion-timings.csv)

| 配置 | 晴天开销 | 雨天开销 |
| --- | ---: | ---: |
| 原版 | +3.15 ms | +1.38 ms |
| Vibe 接入后 | +1.38 ms | +1.88 ms |
| Spec · 正式版 | +2.26 ms | +1.73 ms |
| 四采样补测 | +2.16 ms | +1.50 ms |

正式版采用八采样固定取样。相同配置的另一次配对测得晴天 1.72 ms、雨天 1.99 ms。本机四采样版本与八采样的帧时区间有交叉，八采样在两处移镜测试的波动都更低。这个结论覆盖当前 Windows 试玩、晴雨的农场全景计时和两处晴天的近景漂移。玩家可按自己的机器在「画风」关闭它。

```powershell
.\Tools\BuildWindows.ps1
.\Builds\Windows\SproutHarbor.exe -harbor-ao-study -force-d3d11 -screen-width 1600 -screen-height 900 -screen-fullscreen 0 -harbor-stills "Artifacts/AmbientOcclusion/Local" -logFile "Logs/AmbientOcclusion-Local.log"
```

普通游玩可用 `-harbor-ssao off` 或 `-harbor-ssao on` 临时指定启动状态。对照文中的其它配置时，在同一个主工程改桌面渲染器的 SSAO 属性并重新构建，即可用同一命令复拍。GPU 计时使用可见的玩家窗口。
