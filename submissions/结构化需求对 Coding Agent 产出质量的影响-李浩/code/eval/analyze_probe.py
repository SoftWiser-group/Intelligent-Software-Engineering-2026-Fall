# -*- coding: utf-8 -*-
"""分析 probe 截图：相机控制是否生效 + 两臂同机位差异。"""
from pathlib import Path
from PIL import Image, ImageChops
import numpy as np

ROOT = Path(r"E:\Repo\agent-exp\probes")


def load(p):
    return Image.open(p).convert("RGB")


def diff_frac(a, b, tol=8):
    """两图差异像素占比"""
    x = np.asarray(a, dtype=np.int16)
    y = np.asarray(b, dtype=np.int16)
    d = np.abs(x - y).max(axis=2)
    return float((d > tol).mean() * 100), d


print("=" * 62)
print("【一】相机控制：滚轮 / 右键平移 是否真的改变画面")
print("=" * 62)
print(f"{'臂':6} {'动作':10} {'变化像素占比':>12}  判定")
print("-" * 62)
results = {}
for arm in ("spec", "vibe"):
    base = load(ROOT / arm / "pose0.png")
    for name, label in (("wheel-in", "滚轮向内"), ("wheel-out", "滚轮向外"), ("pan", "右键平移")):
        p = ROOT / arm / f"{name}.png"
        if not p.exists():
            continue
        frac, _ = diff_frac(base, load(p))
        ok = "生效" if frac >= 1.0 else ("几乎无变化" if frac < 0.1 else "轻微")
        results[(arm, name)] = frac
        print(f"{arm:6} {label:10} {frac:11.2f}%  {ok}")

print()
print("=" * 62)
print("【二】同机位（fov=50, 同一相机位姿）两臂差异")
print("=" * 62)
a = load(ROOT / "spec" / "pose0.png")
b = load(ROOT / "vibe" / "pose0.png")
frac, d = diff_frac(a, b)
print(f"像素差异占比：{frac:.2f}%   （同一相机、同一场景，差异只能来自渲染）")

# 差异图：红色标出不一致的地方
vis = np.asarray(a).copy()
mask = d > 24
vis[mask] = [255, 40, 40]
Image.fromarray(vis).save(ROOT / "diff-spec-vs-vibe.png")

# 并排图
w, h = a.size
side = Image.new("RGB", (w * 2 + 12, h), (20, 20, 20))
side.paste(a, (0, 0))
side.paste(b, (w + 12, 0))
side.save(ROOT / "side-pose0.png")

print()
print("=" * 62)
print("【三】遮挡一致性：绕 Y 轴每 3° 一帧，帧间差异")
print("=" * 62)
print("正确的深度排序：帧间差异应随角度平滑变化。")
print("无排序：遮挡翻转会造成某一帧突跳。")
print()
print(f"{'臂':6} " + " ".join(f"{i*3:>3}°" for i in range(1, 8)))
print("-" * 62)
for arm in ("spec", "vibe"):
    prev = load(ROOT / arm / "pose0.png")
    vals = []
    for i in range(1, 8):
        cur = load(ROOT / arm / f"strip-{i}.png")
        f, _ = diff_frac(prev, cur, tol=8)
        vals.append(f)
        prev = cur
    mx = max(vals)
    ratio = mx / (sum(vals) / len(vals))
    print(f"{arm:6} " + " ".join(f"{v:5.1f}" for v in vals) + f"   峰值/均值={ratio:.2f}")
