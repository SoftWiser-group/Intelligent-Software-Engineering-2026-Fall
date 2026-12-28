"""Lay out genuine player captures without altering their colors."""
import argparse
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def make_pair(items, output, view_width, view_height):
    gap, margin = 12, 16
    result = Image.new("RGB", (margin*2 + view_width*2 + gap, view_height + 73), "#f7f1e4")
    title = ImageFont.truetype("C:/Windows/Fonts/msyhbd.ttc", 21)
    draw = ImageDraw.Draw(result)
    for index, (name, path) in enumerate(items):
        x = margin + index * (view_width + gap)
        draw.text((x, 10), name, fill="#39364a", font=title)
        with Image.open(path) as shot:
            if shot.width * view_height != shot.height * view_width:
                raise ValueError(f"Unexpected viewport {shot.size} in {path}")
            view = shot.convert("RGB").resize((view_width, view_height), Image.Resampling.LANCZOS)
            result.paste(view, (x, 48))
    output.parent.mkdir(parents=True, exist_ok=True)
    result.save(output, quality=95, subsampling=0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("standard", type=Path)
    parser.add_argument("compact", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    make_pair([("灶台食谱", args.standard / "08-RecipeBook.jpg"),("早市出售成品", args.standard / "10-MarketDishes.jpg")],
              args.output / "KitchenMarket.jpg", 704, 396)
    make_pair([("沿用整屏缩放", args.compact / "Menu-Fixed.jpg"),("小窗口食谱", args.compact / "Menu-Responsive.jpg")],
              args.output / "SmallRecipeMenu.jpg", 640, 360)
