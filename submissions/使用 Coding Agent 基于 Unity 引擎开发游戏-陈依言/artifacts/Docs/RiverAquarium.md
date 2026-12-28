# 河湾鱼册和鱼箱

从早市沿石板往河边走，到鱼箱正面按 E。鱼上钩后自动进入鱼册，打开鱼册能查看它的出没条件。第一次捐展会从竹篮扣一尾，同一时刻能在对应的箱里看见鱼游动。旧存档里仍在竹篮或出货箱的鱼也会进入鱼册。做法参考了《集合啦！动物森友会》的图鉴和博物馆捐赠，鱼种和路线对应SproutHarbor自己的天气和昼夜系统。 [任天堂的岛屿玩法](https://animalcrossing.nintendo.com/new-horizons/explore/)

## 同一功能的两种界面做法

![鱼册两种窗口的同机位实机图](Images/FishAlbums.jpg)

两位子智能体用同一种模型。两组都收到鱼种条目、状态和操作接口，使用相同的插画、文案和捐展规则。

| 委托方式 | 需求表达 | 首屏可见的操作位 | 按钮高度 | 窗口宽度 |
| --- | --- | ---: | ---: | ---: |
| Vibe | 用自然语言描述沿河翻鱼册和捐展的体验 | 2 / 3 | 52 px | 720 px |
| Spec | 明确单列布局、宽度范围、点击区域和鱼箱要留在画面里 | 3 / 3 | 44 px | 420 px |

选择 Spec 作为日常鱼册。它让三种鱼在 1600 × 900 的同一屏可见，也保留右侧的鱼箱。实机测量覆盖这个窗口尺寸，操作速度仍需玩家试玩验证。 [宽版数据](../Assets/_Game/Resources/FishAlbum/Vibe.json) · [单列数据](../Assets/_Game/Resources/FishAlbum/Spec.json)

## 透明玻璃和会游动的鱼

![三种鱼已收录并捐展的实机近景](Images/RiverAquarium.jpg)

先画木架、缸底和鱼，再混合前玻璃、侧玻璃和水面。正眼看玻璃时，鱼和水草的颜色比较清楚。斜着看时，浅蓝的反光占比上升。短波纹在水面上移动，缸底的小石和鱼照常在深度测试中互相遮挡。

~~~hlsl
half grazing = 1.0h - saturate(dot(normalize(input.normal),
    GetWorldSpaceNormalizeViewDir(input.world)));
half reflected = grazing * grazing * grazing;
// color 与 alpha 已经用水面或玻璃的配方算好。
return half4(color * alpha, alpha);
~~~

ShaderLab 用 `Blend One OneMinusSrcAlpha` 接收这份预乘颜色。一个柜用了 3,108 个不透明三角形，前后不同的视角复用同一套材质和网格，玻璃与水面合计 8 个三角形。 [玻璃着色器](../Assets/_Game/Shaders/HarborAquarium.shader) · [Unity 混合指令](https://docs.unity3d.com/6000.0/Documentation/Manual/SL-Blend.html)

两种界面都走过晴天、雨天和夜钓，捕获四尾后实际点按钮捐展三尾，再载入存档。剩下一尾芦纹鱼，三个展示状态恢复，原有出货单的鱼也能进册。另抽取 48 个游动时刻检查鱼身与玻璃的间隙。 [鱼册验收](../Assets/_Game/Validation/AquariumAcceptance.cs)
