# -*- coding: utf-8 -*-
"""对比参考图与两臂：裁剪放大 + 颜色类别一致率（对色调映射不敏感）。"""
import colorsys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(r"E:\Repo\agent-exp\probes")
W, H = 1582, 904
CROP = (640, 210, 1180, 660)     # 中央柱/环交叉处

# 场景调色板（色相角度）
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
    return Image.open(p).convert("RGB")


ref = load(ROOT / "reference.png")
spec = load(ROOT / "pose-spec" / "pose0.png").resize((W, H))
vibe = load(ROOT / "pose-vibe" / "pose0.png").resize((W, H))

cr = classify(ref); cs = classify(spec); cv = classify(vibe)
both_fg = (cr >= 0) & ((cs >= 0) | (cv >= 0))

print("=" * 60)
print("颜色类别一致率（只统计参考图为前景的像素）")
print("=" * 60)
print(f"参考图前景像素: {int((cr >= 0).sum()):,}")
for name, c in (("spec", cs), ("vibe", cv)):
    agree = float(((c == cr) & (cr >= 0)).mean() / max((cr >= 0).mean(), 1e-9) * 100)
    print(f"  {name:5} 与参考一致: {agree:6.2f}%")

# 裁剪放大：参考 / spec / vibe 竖排
cw = CROP[2] - CROP[0]; ch = CROP[3] - CROP[1]
SC = 2
out = Image.new("RGB", (cw * SC * 3 + 20, ch * SC + 34), (18, 18, 18))
d = ImageDraw.Draw(out)
for i, (label, im) in enumerate((("参考(正确顺序)", ref), ("spec", spec), ("vibe", vibe))):
    tile = im.crop(CROP).resize((cw * SC, ch * SC), Image.NEAREST)
    x = i * (cw * SC + 10)
    out.paste(tile, (x, 30))
    d.text((x + 6, 8), label, fill=(255, 225, 130))
out.save(ROOT / "zoom-occlusion.png")
print(f"\n[out] {ROOT / 'zoom-occlusion.png'}")
