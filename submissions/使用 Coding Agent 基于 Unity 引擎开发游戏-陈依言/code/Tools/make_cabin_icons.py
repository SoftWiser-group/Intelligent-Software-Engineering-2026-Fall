"""Paint the two cabin furnishing icons for the basket."""

from pathlib import Path

from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parents[1] / "Assets/_Game/Resources/Interface"
SCALE = 4
INK, WOOD, GOLD, SAGE, LINEN = "#594641", "#99745e", "#d1ae85", "#73918b", "#ead8ae"


def canvas():
    im = Image.new("RGBA", (96*SCALE, 96*SCALE))
    draw = ImageDraw.Draw(im)

    def coords(box):
        return tuple(round(v*SCALE) for v in box)

    def rounded(box, radius, fill, stroke=INK):
        draw.rounded_rectangle(coords(box), radius*SCALE, fill, stroke, 2*SCALE if stroke else 0)

    def polygon(points, fill):
        draw.polygon([coords(p) for p in points], fill, outline=INK, width=2*SCALE)

    def ellipse(box, fill, stroke=INK):
        draw.ellipse(coords(box), fill, outline=stroke, width=2*SCALE)

    return im, rounded, polygon, ellipse


def chair():
    im, rect, poly, ellipse = canvas()
    ellipse((15,72,83,88),"#b5a28d64",None)
    for a,b in ((23,33),(61,69)):
        poly([(a,58),(b,58),(b-2,82),(a-4,82)],WOOD)
    rect((33,13,74,60),10,WOOD)
    rect((37,16,70,56),9,SAGE)
    for a,b in ((21,30),(67,77)):
        rect((a,41,b,63),5,GOLD)
    poly([(19,58),(68,50),(77,60),(63,71),(27,70)],WOOD)
    rect((24,51,69,63),5,SAGE)
    rect((42,26,56,43),4,LINEN,None)
    im.resize((96,96),Image.Resampling.LANCZOS).save(ROOT/"cabin_chair.png")


def table():
    im, rect, poly, ellipse = canvas()
    ellipse((9,66,87,83),"#b5a28d64",None)
    for x,y in ((19,55),(69,51),(35,54)):
        poly([(x,y),(x+9,y),(x+10,y+25),(x+3,y+25)],SAGE)
    poly([(12,45),(65,37),(84,50),(37,65),(13,53)],WOOD)
    poly([(12,43),(64,31),(84,48),(37,60)],GOLD)
    poly([(36,41),(61,35),(76,45),(51,53)],LINEN)
    ellipse((35,27,58,43),"#b77961")
    ellipse((40,25,53,31),"#d0a485")
    poly([(35,31),(28,32),(26,35),(36,37)],WOOD)
    ellipse((60,40,73,48),SAGE)
    ellipse((62,36,72,45),"#bfc1a6")
    im.resize((96,96),Image.Resampling.LANCZOS).save(ROOT/"cabin_tea_table.png")


if __name__ == "__main__":
    chair()
    table()
