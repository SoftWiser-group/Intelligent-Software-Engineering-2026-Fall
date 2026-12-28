"""Make a reading plate with the identical crop for all fruit states of each camera."""
import argparse
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from CompactCaptures import find_capture


def font(size):
    for name in ("C:/Windows/Fonts/msyh.ttc", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default()


def fruit_bounds(folder, view):
    boxes = []
    for slot in (1, 2, 3):
        with Image.open(find_capture(folder / f"{view}-painted-slot-{slot}-coverage.png", exact=True)) as photo:
            box = photo.convert("RGB").getbbox()
            if box:
                boxes.append(box)
    if not boxes:
        raise ValueError(f"No projected fruit in {view}")
    return (min(b[0] for b in boxes), min(b[1] for b in boxes),
            max(b[2] for b in boxes), max(b[3] for b in boxes))


def centered_crop(size, fruit, crop_width):
    # Include the canopy around the fruits and keep the original aspect in every thumbnail.
    w, h = size
    left, top, right, bottom = fruit
    width = min(w, crop_width)
    height = min(h, round(width * .77))
    x = max(0, min(w - width, round((left + right - width) / 2)))
    y = max(0, min(h - height, round((top + bottom) / 2 - height * .58)))
    return x, y, x + width, y + height


def make(folder, destination):
    bg, ink = "#f7f2e6", "#34392f"
    data = (("farm", "农场镜头"), ("close", "检视近景"))
    states = (("0", "空树"), ("1", "1 枚"), ("2", "2 枚"), ("3", "3 枚"), ("picked", "摘空"))
    cell, gap, header, row = 290, 10, 65, 271
    sheet = Image.new("RGB", (cell * 5 + gap * 6, header + row * 2), bg)
    draw = ImageDraw.Draw(sheet)
    draw.text((gap, 8), "西路橘树  ·  挂果与摘空（等比例裁切）", font=font(30), fill=ink)
    boxes = {view: fruit_bounds(folder, view) for view, _ in data}
    widest = max(box[2] - box[0] for box in boxes.values())
    crop_width = round(widest * 1.46)
    for iy, (view, label) in enumerate(data):
        y = header + iy * row
        draw.text((gap, y), label, font=font(19), fill=ink)
        box = boxes[view]
        for ix, (pose, title) in enumerate(states):
            x = gap + ix * (gap + cell)
            with Image.open(find_capture(folder / f"{view}-painted-{pose}.png")) as source:
                crop = source.convert("RGB").crop(centered_crop(source.size, box, crop_width))
                tile = ImageOps.contain(crop, (cell, 208), Image.Resampling.LANCZOS)
            sheet.paste(tile, (x + (cell - tile.width) // 2, y + 29))
            draw.text((x + cell // 2, y + 246), title, anchor="mm", font=font(18), fill=ink)
    destination.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(destination, quality=90, subsampling=0, optimize=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("captures", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    make(args.captures, args.destination)
