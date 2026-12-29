# -*- coding: utf-8 -*-
"""把 probe 的 8 帧裁到中央物体，拼成接触表：同一物体绕 Y 轴 21° 的过程。"""
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(r"E:\Repo\agent-exp\probes")
BOX = (560, 200, 1060, 620)   # 中央物体区域（1600x1000 画布上）
COLS = 4


def sheet(arm):
    frames = [Image.open(ROOT / arm / "pose0.png").convert("RGB").crop(BOX)]
    for i in range(1, 8):
        frames.append(Image.open(ROOT / arm / f"strip-{i}.png").convert("RGB").crop(BOX))
    w, h = frames[0].size
    rows = (len(frames) + COLS - 1) // COLS
    sh = Image.new("RGB", (w * COLS + 8 * (COLS + 1), h * rows + 8 * (rows + 1) + 26), (18, 18, 18))
    d = ImageDraw.Draw(sh)
    d.text((8, 6), f"{arm}: 同一相机绕 Y 轴每 3 度（0/3/6/.../21）", fill=(235, 235, 235))
    for i, f in enumerate(frames):
        c, r = i % COLS, i // COLS
        x = 8 + c * (w + 8)
        y = 26 + 8 + r * (h + 8)
        sh.paste(f, (x, y))
        d.text((x + 6, y + 4), f"{i*3}deg", fill=(255, 220, 120))
    out = ROOT / f"sheet-{arm}.png"
    sh.save(out)
    print(out, sh.size)


for arm in ("spec", "vibe"):
    sheet(arm)
