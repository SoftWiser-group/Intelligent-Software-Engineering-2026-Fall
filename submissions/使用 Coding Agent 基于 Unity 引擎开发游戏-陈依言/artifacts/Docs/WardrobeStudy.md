# 小屋换装与雨衣

在木屋门口按 **E**，点「换衣」。三张卡片可以选择工作服、油布雨衣或随天气。点「转身」能查看衣服侧面。默认晴天穿工作服，雨天换上油布雨衣、雨帽和雨靴。手动选择的服装会跨天保留，重启也会恢复。任天堂把角色外观调整放进生活场景的家具，《星布谷地》则把服装做成可搭配的套装。SproutHarbor把换装留在小屋，并把晴雨交给同一套选择规则。 [任天堂外观调整说明](https://www.nintendo.com/de-de/Support/Kaufe-und-Mitgliedschaften/Spiele/Kann-ich-das-Aussehen-meines-Charakters-anpassen-Animal-Crossing-New-Horizons--1747981.html) · [《星布谷地》服装说明](https://planet.hoyoverse.com/m/en-us/news?detail=167465)

![同一场夏雨中的角色服装对照](Images/FarmerOilskin.jpg)

## 服装怎样跟随动作和光线

雨衣在 Blender 里用逐层截面做出肩部起伏、衣摆厚度和雨靴的收口。门襟、铜扣、口袋和雨袖都是网格的一部分。七个服装部件合计 5,458 个三角形。导出时用农夫已有的关节坐标，Unity 只用这些部件的网格和材质更新原有 Renderer。同一双脚的落点和弯腰动作继续驱动雨靴与袖口。 [Blender 工作台](../ArtSource/FarmerOilskin.blend) · [建模脚本](../Tools/model_farmer_oilskin.py) · [角色接入](../Assets/_Game/Scripts/FarmerRig.Attire.cs)

模型用第二套 UV 的第一分量标出皮肤和油布。角色着色器读取这些浮点标签，为皮肤保留柔和的明暗过渡，为油布加入方向性的高光和掠射角处的冷色天光。第一轮实机里，雨衣继承了工作服的织纹，看起来像普通棉布。最后采用平滑底材，保留油布和皮肤的标记，让转身时的亮边来自现有角色光照。 [角色表面标签](../Assets/_Game/Shaders/HarborPaint.shader) · [油布光泽](../Assets/_Game/Shaders/Portrait/Spec.hlsl)

存档写入玩家选择的 ID。旧档没有该字段时，会自动使用「随天气」。晴雨事件和读档完成后都会重新确认当前服装。新的整套服装可用同名关节部件和衣服图标接入目录，晴雨对应关系也写在目录里。 [服装目录](../Assets/_Game/Resources/FarmerOutfits.json)

~~~csharp
var selected = FarmerOutfitCatalog.Current.Resolve(
    game.State.OutfitSelection, world.RainVisible);
if (activeAttire == selected.id) return;
~~~

## 两种换装布局的实机实验

两个独立的轻量子智能体在同一内容上做界面设计。共同需求是左侧纸质面板、三个直接选择、右侧实景预览，使用同样的图标、文字、角色、镜头与点击行为。自然语言组自行决定尺寸、间距和选中颜色。详细规格组还收到 396–448 像素面板宽、76–92 像素卡高、9–14 像素间距、44 像素最小点击高度以及右侧状态对齐要求。首稿中两组的状态区都越界 28 像素。补充右侧留 12 像素和文字安全间隔后，自然语言组修正一轮，详细规格组修正两轮。 [两份布局数据](../Assets/_Game/Resources/WardrobeLayouts.json)

![使用同一角色与镜头的自然语言和详细规格界面](Images/WardrobeLayouts.jpg)

| Windows 1600 × 900 实机 | 自然语言 | 详细规格 |
| --- | ---: | ---: |
| 面板宽度 | 352 px | 424 px |
| 一屏完整可见卡片 | 3 | 3 |
| 最小点击高度 | 76 px | 84 px |
| 面板到角色屏幕包围盒 | 约 515 px | 约 443 px |
| 选中样式 | 暖金色卡片，窄状态标签 | 蓝灰卡片，状态标签较宽 |

自然语言版多留出 72 像素的场景宽度，暖色选中态也与雨衣接近。详细规格版的名字更接近图标的垂直中心，已选状态空间更宽，作为默认。两组使用的是一套运行时逻辑，因此这里能比较的是布局和收敛过程。规格里的尺寸范围仍需要结合最终卡片宽度检查，两组都从实际合成结果里发现了同一个越界问题。 [换装实机验收](../Assets/_Game/Validation/WardrobeAcceptance.cs)

Windows 实机覆盖晴天手动选雨衣、雨天手动保留工作服、切回随天气、同天气重新读档和原地连续转身。整套雨具也通过了晴转雨再放晴的流程。 用独立磁盘存档退出再启动，晴天仍会恢复手动选择的雨衣。农夫穿雨衣弯腰采收，测得最大弯腰角度约 83°，仍能拔出萝卜并正常入篮。 [雨天采收验收](../Assets/_Game/Validation/RainwearAcceptance.cs)

~~~powershell
.\Builds\Windows\SproutHarbor.exe -harbor-wardrobe-check -harbor-wardrobe-layout vibe -harbor-slice-look storybook -force-d3d11 -screen-width 1600 -screen-height 900 -screen-fullscreen 0 -harbor-stills "Artifacts/Wardrobe/vibe"
~~~

把 `vibe` 换成 `spec` 可复测默认布局。
