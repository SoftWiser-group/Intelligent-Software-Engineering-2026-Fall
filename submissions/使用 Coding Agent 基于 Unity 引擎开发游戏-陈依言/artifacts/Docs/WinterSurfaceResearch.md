# 冬日农场的积雪与脚印

用 [冬日试玩入口](../Play-WinterMorning.cmd) 可以直接进入冬日第三天。正式农场进入冬季时也会积雪。精细画质默认开启，右上角「画风」里可以独立切换「冬季积雪」。每次落脚会在可积雪的地面压出浅印，次日清晨清除旧脚印。试玩使用主工程的同一份 Windows 成品和临时农场。


## 参考资料

《集合啦！动物森友会》的官方冬季玩法让玩家在雪地上滚雪球，雪量随移动变化。SproutHarbor借鉴的是同一片雪地在走动后有可见反馈。[任天堂的冬季实机与玩法介绍](https://play.nintendo.com/news-tips/tips-tricks/how-to-make-a-snowboy-acnh/)

《星布谷地》的官方雪季活动用冬季星球作为创作主题。SproutHarbor把这个季节变化放在玩家经常经过的农舍、牧棚和石岸，沿用原有地形、作物位置和场景色调。[《星布谷地》官网的雪季活动公告](https://planet.hoyoverse.com/en-us/home/)

《蝙蝠侠：阿卡姆起源》的主渲染程序在 GDC 公开过雪面形变的生产方案。他们用低位正交相机捕捉角色和物体，更新地表高度图，再按高度混合未踩和压实的雪，PC 版本还能细分网格产生真实起伏。SproutHarbor沿用了「把脚印记录到地表的一张图」的思路，现有步态已经能给出鞋底落点，积雪材质使用同一张世界空间遮罩表现凹印。[Colin Barré-Brisebois 的 GDC 2014 讲义](https://media.gdcvault.com/GDC2014/Presentations/Barre-Brisebois_Colin_Deformable_Snow_Rendering.pdf#page=18)

《风之旅人》的作者也在 SIGGRAPH 介绍过动态沙丘、脚印和拖痕。两份实现都把接触变化落在地表坐标中，方便玩家绕回原处观察。SproutHarbor的厚雪屋脊由 Blender 单独建模，屋面和草地的薄雪用材质混合，鞋印只改变雪的压实颜色和边缘亮度。[John Edwards 的 SIGGRAPH 2012 讲义入口](https://advances.realtimerendering.com/s2012/index.html#Journey)
## 雪覆盖哪些地方

场景材质目录给适合积雪的表面标上草地、屋面、植被或石头，再按表面朝向和所在位置计算覆盖。草地与没翻过的地块接雪，道路和翻过的泥土保留底色，石阶和岩壁有露底，棚顶和朝上的树梢接雪。雪色在主光、阴影和调色之前混进底色，背阴处的雪跟随阴影变冷，阳光下仍能看见屋瓦和木墙的暖色。农舍的厚雪是另做的一块 1,720 三角形屋顶网格，和原瓦面有实际高度差。[材质接入](../Assets/_Game/Shaders/Winter/HarborWinterSurface.hlsl) · [表面目录](../Assets/_Game/Resources/SceneLooks.json) · [可编辑 Blender 模型](../ArtSource/WinterCottage.blend)

脚印共用角色现有的落脚时机和鞋底坐标。积雪开启时，脚印写入一张 512×512 的世界空间 R8 遮罩。每个鞋印有鞋掌和鞋跟两部分，沿脚的朝向投影。草地材质在雪区取样，鞋底中心把雪压暗，窄边抬一点亮度。单通道遮罩的原始纹素是 256 KiB，落脚时才上传。脚印用原地表的绘制通道，雪帽单独绘制。[落脚触发](../Assets/_Game/Scripts/FarmerRig.Gait.cs) · [脚印遮罩](../Assets/_Game/Scripts/HarborWinterSurface.cs)

```csharp
if (!field && world.WinterSurface.Covered)
    world.WinterSurface.LandStep(leg.Goal, heading, (int)leg.Side);
```

## 同一冬景的两种实现

两位子智能体用相同的 GPT-6.2 Sol 低推理设置，接收相同的世界坐标、法线、积雪量和表面类型。自然语言组只拿到「给冬天的草地、斜屋顶、树梢和河岸石头添一层自然的积雪」及可读性目标。详细规格组另外收到坡度范围、雪白上限、米级噪声、镜头稳定性和边缘过渡要求。屋顶模型、脚印、材质分类、光照和镜头共用，两个组分别提交一个 HLSL 文件。

自然语言首稿用三维噪声，让雪斑随表面高度和方向形成不同的纹理。接入首稿时，噪声函数的参数名 `point` 被 HLSL 编译器当作几何关键字，改名后通过编译。详细规格版用两层水平世界空间噪声，位置高度变化时斑块保持在同一水平坐标，树梢的雪层更轻。原始提交为本地 `3ae0967`。[自然语言组](../Assets/_Game/Shaders/Winter/Vibe.hlsl) · [详细规格组](../Assets/_Game/Shaders/Winter/Spec.hlsl)



## 脚步和耕作音效

角色鞋底从摆动进入支撑的那一帧，同时触发地表反馈和脚步音效。踩中雨水盆地、翻过的田、冬季地面与普通草地时，分别选用水洼、泥土、踩雪和草叶的短声。同一类落脚轮换多份声音。翻土、浇水、采收和交易在结果写进农场状态后播放一次。玩家在左下角「操作」里可以开关音效，选择保留到下次启动。[脚步触发](../Assets/_Game/Scripts/FarmerRig.Gait.cs) · [音效组件](../Assets/_Game/Scripts/HarborAudio.cs)

首批共有 19 段原创单声道音频。踩雪由短促的颗粒声和闷响叠成，水壶用连续细水声与随机落滴叠成，交易则用两下不同高度的短金属音。源 WAV 合计约 237 KiB，生成脚本和素材随主工程版本管理。[音效生成工具](../Tools/make_harbor_sounds.py) · [音效目录和音量](../Assets/_Game/Resources/HarborSounds.json)


## Windows 实机对照

![SproutHarbor的冬日农场，详细规格方案](Images/WinterSurface.jpg)

固定 1600 × 900 相机、姿势和晴天光照，记录关闭积雪与两组处理。RGB 任一通道变化至少 12/255 计入。自然语言版在草地留下大片间断斑块，规格版的地面雪更连贯，路和翻过的田仍保持清楚。精细画质选详细规格版。[两种覆盖实现](../Assets/_Game/Shaders/Winter/HarborWinterSurface.hlsl)

| 模式 | 相对关闭时变化的像素 | 同轮渲染与回读增量中位数 |
| --- | ---: | ---: |
| Vibe | 605,781 | +1.14 ms |
| Spec | 890,740 | +0.86 ms |

两套方案直接比较有 777,962 个变化像素。脚印开关在近景有 4,519 个变化像素。性能列是 Intel Iris Xe、D3D11 本机的渲染请求加同步像素回读。四轮顺序交替，每个模式每轮预热后采五次，取本轮中位数与关闭组配对。两套之间的差异小于轮间波动，默认值按雪面的连续程度选定。[逐轮测量](Measurements/WinterSurface-timings.csv)

用旧档从秋日 28 睡进冬日，走出六次落脚，再用菜单关闭和恢复。睡进冬日 02 时旧印清除，雪层仍在。音效实机另外记录了普通草地与冬地各六次落脚，翻土、浇水、采收与售卖各触发一次。静音时继续走动，播放次数保持原值。

```powershell
.\Tools\BuildWindows.ps1
.\Tools\TestWinter.ps1 -Stills -Timing
```

实机图保存在 `Artifacts/WinterSurface/`，包含关闭、Vibe、Spec 和脚印近景四张 1600 × 900 JPEG。验收日志在 `Logs/WinterSurface.log` 与 `Logs/HarborSound.log`。
