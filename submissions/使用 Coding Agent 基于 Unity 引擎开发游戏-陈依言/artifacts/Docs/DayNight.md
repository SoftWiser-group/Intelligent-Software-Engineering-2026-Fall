# 农场的时间与昼夜

SproutHarbor每天从 **07:00** 开始。在田里活动时，每 24 秒经过游戏里的一小时，日期卡每隔 10 个游戏分钟更新。打开背包、商店等界面时暂停计时。半夜跨过 00:00 后，日期仍属于正在玩的这一天。玩家回家休息，或在次日 02:00 到达作息上限时，走同一套过夜流程，回到下一天的 07:00。[时钟换算](../Assets/_Game/Scripts/FarmClock.cs) · [游玩与休息入口](../Assets/_Game/Scripts/HarborGame.DayNight.cs)

存档记录的是从早晨开始经过的分钟数。旧存档没有这项时，分钟数的默认值是 0，从当天早晨开始读档。过夜仍由 `FarmState.Sleep` 一次更新灌溉、作物、牧场和出货，并把分钟数归零。读档和睡醒会同步刷新时钟和光照。[农场数据与存档](../Assets/_Game/Scripts/FarmState.cs) · [过夜流程](../Assets/_Game/Scripts/HarborGame.cs)

## 太阳怎样推动画面变暖和变暗

实时主光沿曲线改变高度和方向，早晚的树影比正午长。傍晚降低直射光中的蓝绿分量，约 18:24 至 20:06 在暖色斜照与冷色夜景之间平滑混合。夜间沿用同一盏方向光模拟较弱的月光，农舍的窗格按玻璃标记亮起。环境光和河水颜色随时段变化，雨天沿用本身更柔、更冷的光线。[昼夜光照计算](../Assets/_Game/Scripts/HarborDayNightLighting.cs) · [Unity 方向光](https://docs.unity.com/en-us/engine/6000.5/manual/lighting-overview/lighting-light-sources/components/lighting)

```csharp
float hour = minute / 60f;
float arc = Mathf.Clamp01((hour - 6f) / 13f);
float altitude = Mathf.Sin(Mathf.PI * arc);
var sun = Quaternion.Euler(Mathf.Lerp(10f, atNoon.x, altitude),
    atNoon.y + (arc - .5f) * 118f, 0);
frame.SunRotation = Quaternion.Slerp(sun, moon, night);
```

`atNoon` 来自所选画风的主光方向。先按画风和天气拼出光照，再叠加当前时段的权重，所以晚上换画风时，时钟、雨和窗灯会继续按当时状态显示。游玩中每经过半个游戏分钟更新一次灯光，约每秒五次，渲染沿用场景的主光和已有材质。[画风、雨与时段的合成](../Assets/_Game/Scripts/HarborSceneLooks.cs) · [窗格着色](../Assets/_Game/Shaders/HarborPaint.shader)

## Windows 实机

下图是时钟系统的初次验收。当前版本的夜间灯具和实时投影见[夜间照明实机](NightLightingStudy.md)。

![Windows 实机的早晨、正午、黄昏与夜间](Images/DayNight.jpg)

固定同一机位在原生 1600 × 900 采集，正午画面的平均亮度是 134.3，22:00 为 80.8。仅暂时关闭窗格发光再比较，同一夜景里有 **12,384 个像素**亮度相差至少 10 个码值。雨天切到海岸画风时，仍处于 22:00 的光照状态，雨线和树冠也随夜色变暗。[原始测量](Measurements/DayNight-frames.csv)

存档测试加载旧档确认了当天早晨的默认时间，又实测保存 22:37、读档恢复后在 HUD 显示 22:30、背包打开时停钟、午夜日期保持、02:00 自动休息。被浇过水的作物只增长一夜，读档后日期和作物结算保持一致。另通过完整的种田和集市流程验收。[验收代码](../Assets/_Game/Validation/HarborLightStudy.DayNight.cs)

```powershell
.\Tools\BuildWindows.ps1
.\Builds\Windows\SproutHarbor.exe -harbor-day-night-study -force-d3d11 -screen-width 1600 -screen-height 900 -screen-fullscreen 0 -harbor-stills "Artifacts/DayNight/Local" -logFile "Logs/DayNight-Local.log"
```
