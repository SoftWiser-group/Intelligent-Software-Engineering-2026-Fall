# 河畔小屋的窗光

进屋后，晴天的窗格光斑会在柜沿、茶桌和地板间移动。阴雨时光斑变淡、颜色偏冷，入夜后让位给书柜上的台灯。「画风 → 小屋窗光」可以随时切换。绘本室内也压低了晴天底光，让浅色木地板和窗边暖光之间留出明暗层次。

![SproutHarbor正午窗光，Windows 1600 × 900 实机](Images/CottageWindowLight.jpg)

## 一束窗光怎样落在家具上

常见的窗影做法是给聚光灯加透光遮罩，也就是 light cookie。SproutHarbor把同样的遮罩概念用在自定义 URP Pass。相机先渲染房间，再用深度纹理找回画面中每个可见表面的空间位置。把这个位置沿光线倒推到窗平面，就能知道光穿过玻璃、窗棂还是窗外。地板、墙和家具都使用这一个判定。[Unity 光照遮罩说明](https://docs.unity.com/en-us/engine/6000.3/manual/lighting-overview/lighting-light-sources/cookies/introduction) · [Unity URP 深度位置重建](https://docs.unity3d.com/6000.0/Documentation/Manual/urp/writing-shaders-urp-reconstruct-world-position.html)

```hlsl
float inward = _WindowAperture.z - worldPosition.z;
float2 windowPosition = worldPosition.xy - _WindowAperture.xy - inward * _WindowLean.xy;
float2 pane = windowPosition / _WindowOpening.xy;
float transmission = WindowPane(pane, _WindowOpening.zw, softness);
```

光斑叠在已有材质上，可以继续看见木纹和地毯。用相邻像素的深度估计表面朝向，让朝向窗户的面更亮。家具和角色使用简化的盒状遮挡，所以光斑会从它们背后退开，轮廓的精度由碰撞盒决定。[窗光 Shader](../Assets/_Game/Shaders/HarborWindowLight.hlsl) · [小屋布局](../Assets/_Game/Resources/CottageLayout.json)

空气光走另一条采样路径。把相机射线裁到窗光体积与可见场景深度之间，在这段内取六个中点。接近窗格时颜色稍亮，沿途缓慢衰减，到了最前面的不透明物体就停止。窗光最多只画一个覆盖这束光的屏幕矩形。配置给移动渲染路径留了四步，实测在 Windows 桌面完成。[GPU Gems 体积渲染](https://developer.nvidia.com/gpugems/gpugems3/part-v-physics-simulation/chapter-30-real-time-simulation-and-rendering-3d-fluids) · [RenderGraph 通道](../Assets/_Game/Scripts/HarborWindowLightFeature.cs)

## 两种窗格处理

自然语言组收到「做一束能看出窗棂的绘本日光，边缘柔和」。它让光斑从窗框和窗棂向玻璃内部平滑渐亮。详细规格组收到每条窗棂半宽、滤波窗口、对称性和零宽边界约定。它先分别算两个轴上滤波区间与玻璃的重叠比例，再相乘，得到画面像素的透光覆盖。默认用详细规格组，窗格边缘在保持形状的同时保留了连续的过渡。[自然语言组](../Assets/_Game/Experiments/WindowLight/Vibe.hlsl) · [详细规格组](../Assets/_Game/Experiments/WindowLight/Spec.hlsl)

两份 Shader 使用同一窗、同一机位、同一光强、同一房间。正午按亮度至少相差四级计数，Vibe 改变 42,697 个像素，Spec 改变 47,791 个，两个开启方案相差 4,424 个像素。从 09:24 到 16:12，提亮区域的屏幕重心移动 100.8 像素。晴天的同一块地板被角色遮挡后，原本约 56 级的提亮降到了约 9 级。雨天累计提亮约为晴天的 16%，夜晚与出门后的开关对照均为 0 个超阈值像素。[实机验收代码](../Assets/_Game/Validation/CottageWindowAcceptance.cs)

## 性能与复跑

正午只提交覆盖屏幕约 **9.5%** 的矩形，光束采样在达到已有场景深度时截止，夜晚和室外跳过通道。Windows Iris Xe 的隐藏验收窗口取得的是渲染加同步读回的联合计时。交错四轮，每轮每组 15 次，关闭为 9.787–11.710 毫秒，自然语言组为 8.630–12.293 毫秒，详细规格组为 8.777–10.016 毫秒。各组区间重叠，独立 GPU 帧时在本轮没有有效样本。[逐轮计时](Measurements/CottageWindowTiming.csv)

```powershell
& .\Tools\BuildWindows.ps1
& .\Tools\TestWindowLight.ps1 -Stills -Timing
```

验收在同一 Windows 试玩包输出关闭、自然语言、详细规格、午后四张 1600 × 900 JPEG。复跑数据在 `Logs/CottageWindow.log`。
