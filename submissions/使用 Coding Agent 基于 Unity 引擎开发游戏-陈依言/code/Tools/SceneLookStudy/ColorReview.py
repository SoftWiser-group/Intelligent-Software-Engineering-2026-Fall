"""Compare two registered SceneLookStudy player captures. Requires Pillow."""
import argparse
import csv
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageStat

from Analyze import box, font, load_image, table


ROOT = Path(__file__).resolve().parents[2]
GRASS_RGB = (190, 194, 118)


def registered_photos(folder, view, look):
    names = [f"{view}-storybook.png", f"first-grade/{view}-{look}.png", f"{view}-{look}.png"]
    photos = [load_image(folder / name) for name in names]
    old_reference = load_image(folder / "first-grade" / names[0])
    if any(photo.size != old_reference.size for photo in photos):
        raise ValueError(f"{view}: capture dimensions differ")
    if ImageChops.difference(photos[0], old_reference).getbbox():
        raise ValueError(f"{view}: storybook references differ between captures")
    if not ImageChops.difference(photos[1], photos[2]).getbbox():
        raise ValueError(f"{view}: first and revised captures are identical")
    return names, photos


def skin_selection(folder, reference):
    region = next(row for row in table(folder / "regions.csv")
                  if (row["view"], row["subject"]) == ("close", "face"))
    bounds = box(region)
    face = reference.crop(bounds)
    mask_name = "close-face-mask.png"
    mask = load_image(folder / mask_name, "L")
    old_mask = load_image(folder / "first-grade" / mask_name, "L")
    if old_mask.size != mask.size or ImageChops.difference(old_mask, mask).getbbox():
        raise ValueError("Face visibility masks differ between captures")
    if mask.size != face.size:
        raise ValueError("Face region and visibility mask dimensions differ")
    for y in range(mask.height):
        for x in range(mask.width):
            r, g, b = face.getpixel((x, y))
            if mask.getpixel((x, y)) != 255 or not (r > 150 and r-g >= 18 and g-b >= 10):
                mask.putpixel((x, y), 0)
    # Keep the central patch of skin, excluding disconnected eye glints.
    center = mask.width // 2, mask.height // 2
    if mask.getpixel(center) != 255:
        raise ValueError("Face region center does not fall on storybook skin")
    ImageDraw.floodfill(mask, center, 128)
    return bounds, mask.point(lambda value: 255 if value == 128 else 0)


def grass_selection(reference):
    delta = ImageChops.difference(reference, Image.new("RGB", reference.size, GRASS_RGB))
    r, g, b = delta.split()
    return ImageChops.lighter(ImageChops.lighter(r, g), b).point(lambda v: 255 if v == 0 else 0)


def measure(names, samples, mask, subject, selection):
    pixels = mask.histogram()[255]
    if not pixels:
        raise ValueError(f"Empty selection for {subject}")
    rows = []
    for grade, name, sample in zip(("storybook", "first", "revised"), names, samples):
        r, g, b = ImageStat.Stat(sample, mask).mean
        if subject == "skin":
            formula, value = "R-B", r-b
        else:
            formula, value = "(R+G)/2-B", (r+g)/2-b
        rows.append(dict(subject=subject, grade=grade, file=name, selection=selection,
                         pixels=pixels, mean_r=round(r, 3), mean_g=round(g, 3), mean_b=round(b, 3),
                         srgb8_channel_formula=formula, index=round(value, 3)))
    return rows


def add_strip(canvas, top, title, detail, photos, crop, rows):
    draw = ImageDraw.Draw(canvas)
    draw.text((26, top), title, font=font(22), fill="#29372f", anchor="lt")
    draw.text((26, top+33), detail, font=font(16), fill="#49564d", anchor="lt")
    for column, (photo, row) in enumerate(zip(photos, rows)):
        left = 26 + column*436
        tile = photo.crop(crop).resize((420, 240), Image.Resampling.LANCZOS)
        canvas.paste(tile, (left, top+61))
        rgb = tuple(round(row[f"mean_{channel}"]) for channel in "rgb")
        draw.rectangle((left+1, top+314, left+30, top+336), fill=rgb, outline="#596154")
        label = f"平均 RGB {rgb}     指标 {row['index']:.2f}"
        draw.text((left+42, top+316), label, font=font(16), fill="#29372f", anchor="lt")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, nargs="?", default=ROOT / "Artifacts/SceneLookStudy")
    folder = parser.parse_args().folder
    face_names, faces = registered_photos(folder, "close", "endfield")
    grass_names, landscapes = registered_photos(folder, "farm", "genshin")
    bounds, skin = skin_selection(folder, faces[0])
    face_rows = measure(face_names, [photo.crop(bounds) for photo in faces], skin, "skin",
                        "close/face in regions.csv; visibility mask=255; storybook R>150, R-G>=18, "
                        "G-B>=10; 4-connected to region center")
    grass_rows = measure(grass_names, landscapes, grass_selection(landscapes[0]), "grass",
                         "full farm frame; storybook RGB=(190,194,118)")

    canvas = Image.new("RGB", (1344, 797), "#f6f2e9")
    draw = ImageDraw.Draw(canvas)
    for column, title in enumerate(("绘本 · 项目基线", "第一轮", "第二轮")):
        draw.text((236+436*column, 19), title, font=font(25), fill="#29372f", anchor="mt")
    cx, cy = (bounds[0]+bounds[2])//2, (bounds[1]+bounds[3])//2
    add_strip(canvas, 67, "终末地参考 ／ 面部肤色",
              f"暖色皮肤 {face_rows[0]['pixels']:,} 像素 · 红蓝差 R − B",
              faces, (cx-140, cy-80, cx+140, cy+80), face_rows)
    add_strip(canvas, 436, "原神参考 ／ 农场草地",
              f"全景绘本草地底色 {grass_rows[0]['pixels']:,} 像素 · 黄蓝差 (R + G) / 2 − B",
              landscapes, (80, 465, 640, 785), grass_rows)
    canvas.save(ROOT / "Docs/Images/SceneLookColorReview.jpg", quality=90, subsampling=0, optimize=True)
    with (ROOT / "Docs/Measurements/SceneLookColorReview.csv").open(
            "w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=face_rows[0])
        writer.writeheader()
        writer.writerows(face_rows + grass_rows)


if __name__ == "__main__":
    main()
