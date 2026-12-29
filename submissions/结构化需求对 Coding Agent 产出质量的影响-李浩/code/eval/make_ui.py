from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(r"E:\Repo\agent-exp\probes")
BOX = (0, 0, 520, 620)     # 左上角控制面板区域

tiles = []
for arm, label in (("pose-spec", "spec"), ("pose-vibe", "vibe")):
    im = Image.open(ROOT / arm / "ui.png").convert("RGB")
    tiles.append((label, im.crop(BOX)))

w, h = tiles[0][1].size
SC = 1.3
w2, h2 = int(w * SC), int(h * SC)
out = Image.new("RGB", (w2 * 2 + 24, h2 + 34), (16, 16, 16))
d = ImageDraw.Draw(out)
for i, (label, t) in enumerate(tiles):
    out.paste(t.resize((w2, h2), Image.LANCZOS), (i * (w2 + 16), 30))
    d.text((i * (w2 + 16) + 6, 8), f"{label} 控制面板", fill=(255, 225, 130))
out.save(ROOT / "ui-compare.png")
print(ROOT / "ui-compare.png", out.size)
