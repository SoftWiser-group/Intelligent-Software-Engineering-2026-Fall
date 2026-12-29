# -*- coding: utf-8 -*-
"""两臂渲染对比图：各取 0°/9°/18° 三帧，按物体包围盒归一后上下对照。"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"E:\Repo\agent-exp\probes")
OUT = ROOT / "fig-render-compare.png"
FONT_PATH = r"C:\Windows\Fonts\msyh.ttc"

ANGLES = [0, 9, 18]
TW, TH = 400, 300          # 每格归一后的尺寸
PAD = 0.10                 # 包围盒外扩


def font(size):
    try:
        return ImageFont.truetype(FONT_PATH, size)
    except Exception:
        return ImageFont.load_default()


def crop_object(im):
    a = np.asarray(im.convert("RGB"), dtype=np.float32)
    lum = a.max(axis=2)
    m = lum > 26                      # 排除黑背景
    ys, xs = np.where(m)
    if xs.size == 0:
        return im
    x0, x1 = xs.min(), xs.max()
    y0, y1 = ys.min(), ys.max()
    w, h = x1 - x0, y1 - y0
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    side = max(w, h) * (1 + PAD * 2)
    x0 = max(int(cx - side / 2), 0); y0 = max(int(cy - side / 2), 0)
    x1 = min(int(cx + side / 2), im.width); y1 = min(int(cy + side / 2), im.height)
    return im.crop((x0, y0, x1, y1))


rows = []
for arm, label in (("spec", "规格臂"), ("vibe", "直接臂")):
    tiles = []
    for angstrom in ANGLES:
        name = "pose0.png" if angstrom == 0 else f"strip-{angstrom // 3}.png"
        im = Image.open(ROOT / arm / name).convert("RGB")
        im = crop_object(im).resize((TW, TH), Image.LANCZOS)
        tiles.append(im)
    rows.append((label, tiles))

gap = 10
left = 130
f_title = font(19)
f_lab = font(17)
f_small = font(15)

W = left + TW * 3 + gap * 2 + 18
H = TH * 2 + gap + 56
out = Image.new("RGB", (W, H), (22, 24, 28))
d = ImageDraw.Draw(out)

d.text((18, 14), "同一相机参数，绕目标旋转 0° / 9° / 18°", font=f_title, fill=(232, 232, 236))
for ri, (label, tiles) in enumerate(rows):
    y = 48 + ri * (TH + gap)
    d.text((18, y + TH // 2 - 10), label, font=f_lab, fill=(240, 176, 110) if ri == 0 else (130, 200, 235))
    for ci, t in enumerate(tiles):
        x = left + ci * (TW + gap)
        out.paste(t, (x, y))
        d.rectangle([x, y, x + TW - 1, y + TH - 1], outline=(60, 64, 72))
        d.text((x + 8, y + 6), f"{ANGLES[ci]}°", font=f_small, fill=(255, 220, 120))

out.save(OUT)
print(OUT, out.size)
