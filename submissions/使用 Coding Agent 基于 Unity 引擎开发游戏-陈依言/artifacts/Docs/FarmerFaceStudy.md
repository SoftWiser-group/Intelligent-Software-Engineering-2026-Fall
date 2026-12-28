# SproutHarbor农夫的近景面部

农夫仍使用原来的圆脸比例。眼白、虹膜、瞳孔和双高光贴着脸面铺开，上眼睑沿眼形收尖。脸颊的颜色画进皮肤网格，小雀斑保留。在逆光和转身时，可以看到细窄的眼白和刘海下的明暗过渡。

![斜前光、背光和雨中转身的实机原像素对照](Images/FarmerFaceStudy.jpg)

## 从造型到受光

旧版把眼睛和红晕做成凸起的小球，近看会读出零件之间的接缝。新眼睛的各层使用同一条面部曲线计算深度。发束带弯曲的中线和圆截面，固定在顶端的发束沿自己的方向收尖。皮肤从额头向脸颊、下巴换色，阴影下也可以保留肤色走势。库洛公开说明其角色底色和遮罩里用了专门制作的渐变。这里使用网格面角颜色存储较宽的色块，适用于这个角色的小面积近景。 [农夫模型](../Tools/model_farmer_portrait.py) · [《鸣潮》制作访谈](https://www.unrealengine.com/developer-interviews/exploring-the-post-apocalyptic-charm-of-asg-open-worlds-in-wuthering-waves)

法线传给着色器时，决定表面对着灯有多正。对于圆脸，几何上朝外的脸颊法线转得比较快，阴影边界容易挤靠眼角。Spec 借用一个更宽、更高、正面厚度近似不变的椭球来求受光方向。只在脸部正面混入这个方向，越靠耳边、后脑和下颌，控制权越多交回原来的网格。Arc System Works 的公开技术美术演讲也展示了通过控制顶点法线塑造面部明暗的做法。 [Art Style of Guilty Gear Xrd，GDC 2015](https://media.gdcvault.com/gdc2015/presentations/Motomura_Junya_GuiltyGearXrd.pdf#page=21)

~~~python
# 局部坐标求椭球表面的法线，然后按脸部范围混合。
proxy = unit((x / (rx * rx), y / (ry * ry), z / (rz * rz)), native)
support = smoothstep(.06, .22, z)
support *= 1 - smoothstep(.19, .29, abs(x))
support *= smoothstep(-.21, -.09, y)
strength = .8 * support
shaped = tuple((1 - strength) * n + strength * p for n, p in zip(native, proxy))
~~~

Blender 在导出时写入自定义面角法线，Unity 导入并交给现有角色光照读取。这个处理发生在模型导出阶段。晴天和雨天头部仍使用同一个材质槽，太阳与帽檐投影照常参与每帧着色。 [法线脚本](../Tools/PortraitStudy/Spec.py) · [Blender 面角法线](https://docs.blender.org/api/5.1/bpy.types.Mesh.html#bpy.types.Mesh.normals_split_custom_set) · [Unity 法线导入](https://docs.unity3d.com/cn/6000.0/ScriptReference/ModelImporterNormals.html)

## 两种提示得到的结果

两位子智能体在同一份数据上独立给出法线函数。Vibe 收到「让圆脸更像绘本，转身时阴影柔顺」。它给脸颊、眉弓和下巴叠出浅起伏，再加很弱的纹理方向。Spec 还收到范围、法线夹角、保留侧脸边界和单材质槽的约束，使用较宽椭球与渐变权重。两份函数通过同一导出器转换轴向并归一化。候选导出的网格位置、面索引、面角颜色与第二套 UV 的合并哈希相同。两份都使用重做后的眼睛和头发。 [Vibe 函数](../Tools/PortraitStudy/Vibe.py) · [Spec 函数](../Tools/PortraitStudy/Spec.py)

| 近景肤色标记像素，8 位亮度 | 旧模型 | Vibe | Spec |
| --- | ---: | ---: | ---: |
| 斜前光，第 10 至第 90 百分位 | 157–208 | 147–206 | 156–206 |
| 背光，第 10 至第 90 百分位 | 136–177 | 129–175 | 133–173 |
| 雨天转身，均值 | 150.9 | 147.1 | 148.5 |

肤色标记覆盖脸和同镜头内可见的皮肤。两种法线的差别比造型更新小。Spec 在斜前光下保留较亮的暗部，第 90 百分位保持接近，法线也随位置逐渐交还网格，因此选作实装。这里的一次独立实验只覆盖农夫这一种脸型。 [近景像素数据](Measurements/FarmerFace-frames.csv)

## 实机与复测

原始 JPG 由 Windows 试玩按 **1600 × 900** 输出。三列用同一角色着色模式、机位、姿态与时间，拼图取原像素裁切。草帽头部 9,812 三角面，雨帽头部 8,324，单材质槽。春末草帽、下雨换帽、放晴预览、雨天读档和采收均通过。

Intel Iris Xe / D3D11 上，每份资产独立跑晴雨六轮。常规游玩机位 GPU 中位数分别为旧版 10.79 / 11.24 ms，Vibe 10.94 / 10.76 ms，Spec 10.11 / 10.51 ms。读数含整帧和进程间波动，适合核对量级。面部三组实机数据采集于本轮场景分区调色接入之前。 [帧时原始数据](Measurements/FarmerFace-timings.csv)

在 Blender 导出前，可将 `SPROUT_FARMER_NORMALS` 设为 `Vibe`、`Spec` 或 `Native`，晴帽和雨帽各导出一次。 `Native` 使用新模型的网格原始法线。用 `Tools/BuildWindows.ps1` 构建后，给试玩版传入 `-harbor-portrait-study -force-d3d11 -screen-width 1600 -screen-height 900 -screen-fullscreen 0 -harbor-stills Artifacts/FaceArt/Review`。 `portrait-frames.csv` 的 `mode` 表示现有运行时角色材质，这份对照始终取 `Spec`，法线候选由导出的模型决定。 [草帽工作台脚本](../Tools/model_harbor.py) · [雨帽脚本](../Tools/model_farmer_rain_hat.py)