# SproutHarbor角色细描边研究

## 结论与建议

先做**反壳扩张**作为人物主轮廓的试验基线。为角色渲染器加一遍背面壳体，沿顶点法线扩张并用深度测试压住被角色自身遮挡的部分。把顶点色单通道作为线宽或抑制权重，先用于脸部、手脚和帽檐，再比较全角色统一宽度。Arc System Works 在《Guilty Gear Xrd》GDC 2015 分享中明确采用反壳，在顶点着色器按镜头距离和顶点色调整线宽，并以顶点色调整深度偏移。分享中还指出可在模型视图预览，能逐处收窄或擦除线条。[GDC 2015 原始讲稿，第 24 页](https://media.gdcvault.com/gdc2015/presentations/Motomura_Junya_GuiltyGearXrd.pdf#page=24)

讲义里的顶点权重是美术可以绘制的轮廓遮罩。应用到SproutHarbor时，先检查 FBX 的法线和顶点属性，再决定哪些部件需要一张线宽遮罩。把遮罩或参数挂到材质上，新增同类角色时可沿用。

## 对本工程的适配

项目使用 Unity 6000.6.6f1。主游戏相机为正交投影，默认 orthographicSize 为 6.05，镜头以斜俯视角观察场景。[HarborWorld.cs](../Assets/_Game/Scripts/HarborWorld.cs) 当前角色有多部件网格。农夫晴雨帽通过替换同一头部 MeshFilter 的网格实现，水獭雨帽则是单独挂到头部的模型。[FarmerRig.cs](../Assets/_Game/Scripts/FarmerRig.cs) [HarborMarketReceiving.cs](../Assets/_Game/Scripts/HarborMarketReceiving.cs) 这样既能测帽檐轮廓，也能暴露分件壳体在接缝、重叠和穿插处变粗或漏线的情况。

场景围栏位于角色活动区域后方，农夫移动时会与栏杆形成投影重叠。工程已有前景遮挡裁切逻辑和验收入口，可把栏杆、树冠、屋檐作为遮挡样本，观察角色描边是否穿透遮挡，以及前景裁切开关是否让外轮廓突然消失。[HarborWorld.cs](../Assets/_Game/Scripts/HarborWorld.cs) [ForegroundCutawayStudy.cs](../Assets/_Game/Validation/ForegroundCutawayStudy.cs)

## 三类实现的取舍

| 方法 | 适合承担的效果 | 主要局限 |
| --- | --- | --- |
| 反壳扩张 | 人物外轮廓，按顶点色控制局部线宽 | 法线方向扩张在硬边、窄缝和帽檐薄片处可能断线或鼓包。角色和帽子分别绘制时，接缝可能出现双线。线宽默认受模型缩放影响。 |
| 内侧线色或网格线 | 需要作者精确指定的脸部、衣褶、帽饰结构线 | 需要额外 UV、颜色遮罩或专用几何数据。透视和姿势变化时需检查线条粘附、拉伸及遮挡。GDC 的内线方案使用贴在多边形表面的轴对齐线束和 UV 控制宽度，属于内容制作规则，不是自动法线边缘检测。[GDC 2015 原始讲稿，第 25 页](https://media.gdcvault.com/gdc2015/presentations/Motomura_Junya_GuiltyGearXrd.pdf#page=25) |
| 深度与法线屏幕空间后处理 | 给场景不同物体间的轮廓、接触边界增加统一线条 | 依赖深度和法线纹理及其渲染时序。边缘厚度按屏幕像素计，改变分辨率或窗口尺寸后视觉粗细可能变化。物体自身法线变化也会产生边缘，阈值需要抑制噪声。透明物、位移顶点或未写入深度法线通道的自定义材质可能缺边。 |

Unity 官方 Toon Shader 提供沿网格法线外扩或整体缩放两种反壳轮廓，也提供宽度贴图、颜色混合、摄像机距离调节和深度偏移，可作为 URP 着色器实现参考。它的宽度值依赖模型导入缩放，官方说明也建议按实际模型尺度调参。[Unity Toon Shader 轮廓说明](https://github.com/Unity-Technologies/com.unity.toonshader/blob/master/com.unity.toonshader/Documentation~/Outline.md) Unity Toon Shader 的功能表列出各渲染管线与版本要求。这里采用其轮廓通道与材质参数的思路，实机由项目当前的 URP 构建复核。[Unity Toon Shader 功能矩阵](https://github.com/Unity-Technologies/com.unity.toonshader/blob/master/com.unity.toonshader/Documentation~/FeatureModel_en.md)

屏幕空间方案可参考开发者公开实现：Robinseibold 的 URP Renderer Feature 使用 Roberts Cross 采样，并提供深度、法线和斜角阈值。项目说明记录了位移着色器生成的法线纹理不包含位移结果，以及 MSAA 不兼容这两项限制。[公开代码](https://github.com/Robinseibold/Unity-URP-Outlines/blob/main/Outlines/Scripts/RendererFeatures/ScreenSpaceOutlines.cs) [项目限制说明](https://github.com/Robinseibold/Unity-URP-Outlines/blob/main/README.md) Unity 6 URP 自定义深度着色器需正确提供 DepthOnly 和 DepthNormals Pass。顶点位移、Alpha Clip 等逻辑要在颜色和深度相关 Pass 间保持一致，否则屏幕空间边界与画面轮廓会错位。[Unity 6 URP 深度 Pass 文档](https://docs.unity3d.com/6000.0/Manual/urp/writing-shaders-urp-depth-only.html)

## Unity 6 的尺寸与剔除要点

Camera.cullingMask 只选择摄像机参与剔除的 Layer。角色壳体若用单独 GameObject 或专用 Layer，需确保游戏相机包含该 Layer，且壳体共享原角色的遮挡关系。相机 API 同时提供 pixelRect，可用于处理摄像机视口而非整窗的目标尺寸。[Unity 6 Camera API](https://docs.unity3d.com/6000.0/ScriptReference/Camera.html)

着色器全屏采样可用 _ScreenParams.xy 取得当前摄像机目标纹理的像素宽高，以其倒数构造单像素采样偏移。unity_OrthoParams.w 可区分正交与透视相机，.xy 表示正交视野宽高。[Unity 着色器内置变量说明](https://docs.unity3d.com/2023.2/Documentation/Manual/SL-UnityShaderVariables.html) 若验收使用 RenderTexture 或缩放窗口，记录实际目标纹理宽高和 pixelRect，不要把桌面显示分辨率当成着色器实际采样尺寸。

## 可复现的比较指标

做对照时先固定姿势、相机、材质和输出尺寸。把默认远景、角色近景、晴雨帽与不同朝向纳入机位，另挑实际会经过的围栏、树冠和屋檐检查遮挡。

1. **轮廓宽度**：在人物无遮挡的轮廓直线段量像素厚度，报告中位数、95 百分位和段间变异系数。对反壳同时记录角色占画面尺寸变化后的像素宽度。
2. **轮廓完整性**：统计期望外轮廓上缺口总长度与最长连续缺口，单独标记帽檐和手臂间隙。
3. **误描边面积**：统计角色内部误触发的描边像素，以及相邻帽子、衣片接缝处双线像素。
4. **遮挡正确率**：在围栏、树冠和屋檐覆盖人物的参考区域，计算描边错误穿到遮挡物前方的像素数。启用、关闭前景裁切各测一遍。
5. **时间稳定性与成本**：固定路线采样帧间轮廓掩码变化量，并记录 GPU 帧时、额外 Draw Call、深度法线 Pass 和目标纹理分辨率。

SproutHarbor先在实际的角色、晴雨和栏杆下验证反壳。眼线、衣褶等内部细线适合留给美术原色或单独的局部遮罩。[两种委托首稿与实机复验](CharacterLineStudy.md)
