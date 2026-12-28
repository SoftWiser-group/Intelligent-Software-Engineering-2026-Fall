# 小麦的鸡舍与两种绘制界面

## 为什么要留出鸡舍

最初的试玩让玩家照顾菜地，用第一篮收成让早市开张。开张后能买到新种子，也能把同一批原料做成料理，或者留给次日的订单。这部分乐趣来自今天选哪件事、明早能看到什么变化。鸡舍把这个循环延伸到天气和养殖。晴天可以免费放小麦进草场，雨天可以花两枚添谷料。照料后的早晨，鸡窝会出现一枚蛋。鸡蛋可直接卖六枚，也可和一颗小萝卜做成十三枚的萝卜蒸蛋。

这套安排参考《牧场物语》鸡舍手册里晴天放牧、笼内喂食和收蛋的关系。SproutHarbor的价格和过夜规则按自己的简短游戏日设计。从木屋往西南走，靠近鸡舍东边的稻草窝按 E。鸡巢能留三枚蛋，竹篮满了可以稍后取。[《牧场物语》官方鸡舍手册](https://www.storyofseasons.com/awl/manuals/ps5/12/) · [《风之繁华集市》官方放牧规则](https://www.storyofseasons.com/grandbazaar/manuals/ps5/01/)

小麦的头、两脚和身体分开制作。晴天照料后，她会走到围栏内的草场，按实际步幅抬脚。雨日会在棚下，添过谷料就向食槽啄食。鸡舍、围栏、蛋和蒸蛋用本机 Blender 建模，源模型和 FBX 随主工程保存。本轮 Blender MCP 握手中断，实际导出从本机 Blender 命令行完成。[可编辑鸡舍模型](../ArtSource/ChickenYard.blend) · [建模与导出](../Tools/model_chicken_yard.py)

## 同题绘制

同型号 GPT-6 Luna 子智能体各自从 `3c34d1f` 起步。两组共用小麦的外形、操作文案、动态文本入口和照料规则。共同的产品请求是「给小麦的鸡舍画一个有设计感的游戏界面，让玩家打开就知道怎么照料小鸡、怎么收蛋。画面有轻松的田园感觉，画法和布局自己判断。」作者的画稿包含底板、插画和绘制按钮。标题、巢中的数量、可用状态和点击由游戏实时处理。

| 观察项 | Vibe 首版 | Spec 首版 |
| --- | --- | --- |
| 版式 | 640 × 480，左侧是小麦和鸡舍，右侧上下排列状态与操作 | 520 × 400，上方为插画，下方两列分别对应照料与收蛋 |
| 配色 | 奶油纸、橄榄色照料按钮和暖橙色收蛋按钮 | 奶油纸、赭橙照料按钮和浅麦色收蛋按钮 |
| 1600 × 900 界面中的按钮高度 | 照料 65、收蛋 60、关闭 44 像素 | 照料 66、收蛋 66、关闭 45 像素 |
| 实机评审发现 | 较大的插画把视觉重点放在小麦，面板占窗口宽度 40% | 面板占窗口宽度 32.5%，标题起笔和三根麦穗挤在一起 |

Spec 额外收到宽高范围、状态与操作一一对应、三处热区至少 44 像素、关键文案留白和暖色画面等规格。首轮两张卡都把实景小麦挡在后面，因此验收加入了屏幕投影检查。打开面板时让镜头把鸡舍缓慢移到右边，玩家能同时看到面板与鸡舍。Spec 的标题向右挪了 16 像素，留出麦穗；画稿本身保留。默认采用更紧凑的 Spec。两组 UI 连接同一套存档、照料、收蛋和交易代码。[Vibe 绘图源码](../Tools/RanchUiStudy/DrawVibe.py) · [Spec 绘图源码](../Tools/RanchUiStudy/DrawSpec.py)

料理的首轮场景验收还发现，灶台按作物目录查鸡蛋，打开蒸蛋食谱时报错。修复后，灶台、份数弹窗、卖货和寄售从同一个农产品定义读取鸡蛋。这是共用接入发现的问题。验收从实际走到栅栏门牌开始，使用原来的 UGUI 点击路径进入晴雨操作，独立检查重复喂食、竹篮满格、空一夜和卖货余额。[照料与过夜规则](../Assets/_Game/Scripts/RanchState.cs) · [实机验收](../Assets/_Game/Validation/RanchAcceptance.cs)

## 雨天实机对照

同一天、同一机位，鸡窝里有一枚蛋，两张卡都允许添谷料和收蛋。最终两组的文字都完整显示，小麦的屏幕位置都在卡片外。Vibe 的插画兼顾天气、鸡舍和小麦，画面更像一页图画书。Spec 把「雨天·待添谷料」放在付费按钮正上方，把鸡窝状态放在收蛋按钮上方，并给场景多留了 120 像素宽。实机走查后选 Spec 作为默认，Vibe 保留为同场景可玩的实验版本。

![栏边托盘有鸡蛋时的两套鸡舍画稿](Images/RanchUiComparison.jpg)

两组在 Windows 1600 × 900 下完成同一条路线。春末晴天免费放牧，夏初下雨后花两枚添料，两个受照料的夜晚各留下一枚蛋。实机验证满篮时蛋留在窝里，漏照料的一晚没有产蛋，取出的两枚蛋分别做了一份蒸蛋和卖了六枚。Vibe 最终版首跑在走向鸡舍时超时，画稿尚未打开，同一版本重跑通过。这次对照记录了同一路径的操作结果和构图评审，尚未量测玩家找到按钮的时间。[鸡舍实机近景](Images/ChickenYard.jpg) · [Spec 验收日志](../Logs/RanchUi-Final-spec.log) · [Vibe 验收日志](../Logs/RanchUi-Final-vibe-retry.log)

## 把季节变化变成一次收获

原先的鸡窝在围栏深处，雨天从路侧开菜单时，前景树冠挡住了地面上的蛋。把稻草托盘抬高到靠路栏杆后，两套界面都能同时看到小麦和托盘。木托盘的模型原点也是三个蛋槽的基准，调位置时一起移动。巢里有蛋时，靠近会显示对应的 E 键提示。[木托盘导出源](../Tools/model_chicken_yard.py) · [Spec 复验](../Logs/Ranch-Tray-spec.log) · [Vibe 复验](../Logs/Ranch-Tray-vibe.log)

春末放牧，次日去鸡舍取回产物。约第 116 秒用游戏内按钮收下第一枚蛋，实景托盘变空、竹篮增加一枚，雨天谷料费仍可由玩家决定是否支付。把养殖产物留在场景供玩家收取，再交给料理和出售，是《牧场物语：橄榄镇与希望的大地》已有的经营连接方式。SproutHarbor使用自己的鸡舍、画稿和日程。[两分钟路线](MarketMorning.md) · [实机日志](../Logs/Ranch-Finale-Verified.log) · [《橄榄镇与希望的大地》官方畜牧说明](https://www.storyofseasons.com/PoOT/buildyourfarm/)

## 复拍

```powershell
./Tools/BuildWindows.ps1
foreach ($arm in 'spec','vibe') {
    $stills = Join-Path $PWD "Artifacts/RanchUiStudy/Final/$arm"
    $log = Join-Path $PWD "Logs/RanchUi-Final-$arm.log"
    & ./Builds/Windows/SproutHarbor.exe -harbor-ranch-check -harbor-ranch-ui $arm -force-d3d11 -screen-width 1600 -screen-height 900 -screen-fullscreen 0 -harbor-stills $stills -logFile $log
}
./Tools/TestMarketMorning.ps1
```
