# -*- coding: utf-8 -*-
"""每臂 vs 自己的 CPU 参考图：颜色类别一致率 + 裁剪放大对照。"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(r"E:\Repo\agent-exp\probes")
W, H = 1582, 904
PALETTE = {"橙": 30, "青": 172, "蓝": 228, "绿": 145, "粉": 330}
NAMES = list(PALETTE)
HUES = np.array([PALETTE[k] for k in NAMES], dtype=np.float32)


def classify(img):
    a = np.asarray(img.convert("RGB"), dtype=np.float32) / 255.0
    mx = a.max(axis=2); mn = a.min(axis=2)
    v = mx
    s = np.where(mx > 1e-6, (mx - mn) / np.maximum(mx, 1e-6), 0)
    r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    d = mx - mn + 1e-6
    hue = np.zeros_like(mx)
    m = mx == r; hue[m] = ((g - b)[m] / d[m]) % 6
    m = mx == g; hue[m] = ((b - r)[m] / d[m]) + 2
    m = mx == b; hue[m] = ((r - g)[m] / d[m]) + 4
    hue = (hue * 60) % 360
    dist = np.abs(((hue[:, :, None] - HUES[None, None, :]) + 180) % 360 - 180)
    cls = dist.argmin(axis=2)
    fg = (s > 0.18) & (v > 0.12)
    return np.where(fg, cls, -1)


def load(p):
    return Image.open(p).convert("RGB").resize((W, H))


def bbox_of(c, pad=40):
    ys, xs = np.where(c >= 0)
    if xs.size == 0:
        return (0, 0, W, H)
    x0, x1 = max(xs.min() - pad, 0), min(xs.max() + pad, W)
    y0, y1 = max(ys.min() - pad, 0), min(ys.max() + pad, H)
    side = min(max(x1 - x0, y1 - y0, 200), W, H)
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    return (max(cx - side // 2, 0), max(cy - side // 2, 0),
            min(cx + side // 2, W), min(cy + side // 2, H))


print("=" * 64)
print("每臂 vs 自己的 CPU 参考图（同一相机矩阵，差异只来自渲染）")
print("=" * 64)
crops = []
for arm in ("spec", "vibe"):
    ref = load(ROOT / f"ref-{arm}.png")
    img = load(ROOT / f"pose-{arm}" / "pose0.png")
    cr, ci = classify(ref), classify(img)
    fg = cr >= 0
    agree = float(((ci == cr) & fg).sum() / max(fg.sum(), 1) * 100)
    # 背景误判：参考是背景但实现画了东西
    bg = cr < 0
    fp = float(((ci >= 0) & bg).sum() / max(bg.sum(), 1) * 100)
    print(f"  {arm:5}  前景类别一致 {agree:6.2f}%   背景被画上东西 {fp:5.2f}%")
    crops.append((arm, ref, img, cr, ci, agree))

cw = 460
out = Image.new("RGB", (cw * 2 * 2 + 30, 2 * cw + 60), (18, 18, 18))
d = ImageDraw.Draw(out)
for i, (arm, ref, img, cr, ci, agree) in enumerate(crops):
    box = bbox_of(cr)
    for j, (label, im) in enumerate((("参考 " + arm, ref), (arm, img))):
        tile = im.crop(box).resize((cw, cw), Image.LANCZOS)
        x = (i * 2 + j) * (cw + 10)
        out.paste(tile, (x, 26))
        d.text((x + 6, 8), f"{label}  一致率 {agree:.1f}%" if j == 1 else label, fill=(255, 225, 130))
out.save(ROOT / "ref-compare.png")
print(f"\n[out] {ROOT / 'ref-compare.png'}  （左二=spec 与其参考，右二=vibe 与其参考）")
