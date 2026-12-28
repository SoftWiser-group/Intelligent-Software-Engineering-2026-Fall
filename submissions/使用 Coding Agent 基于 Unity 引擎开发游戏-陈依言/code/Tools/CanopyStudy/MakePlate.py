"""Crop the same coordinates in the common camera frames for a three-way proof."""
import argparse
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from CompactCaptures import find_capture


def render(folder, dest):
    bg, ink = "#f7f2e6", "#363849"
    canvas = Image.new("RGB",(1496,766),bg)
    draw=ImageDraw.Draw(canvas)
    headline=ImageFont.truetype("C:/Windows/Fonts/msyhbd.ttc",27)
    font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",20)
    draw.text((20,9),"河湾果树  /  同一棵树的三种画面",font=headline,fill=ink)
    for n,(mode,label) in enumerate([("Original","原版"),("Spec","详细规格"),("Vibe","自然语言")]):
        x=16+n*492
        draw.text((x,57),label,font=font,fill=ink)
        with Image.open(find_capture(folder / f"Close-{mode}.png")) as src:
            near=src.convert("RGB").crop((444,35,1164,695)).resize((480,440),Image.Resampling.LANCZOS)
            canvas.paste(near,(x,87))
        with Image.open(find_capture(folder / f"Farm-{mode}.png")) as src:
            farm=src.convert("RGB").resize((384,216),Image.Resampling.LANCZOS)
            canvas.paste(farm,(x+48,541))
    dest.parent.mkdir(parents=True,exist_ok=True)
    canvas.save(dest, quality=90, subsampling=0, optimize=True)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("captures",type=Path);p.add_argument("destination",type=Path)
    args=p.parse_args();render(args.captures,args.destination)
