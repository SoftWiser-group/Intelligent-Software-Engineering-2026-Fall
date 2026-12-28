"""Draw the pasture and milk item icons at the interface's native scale."""
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1] / "Assets/_Game/Resources/Interface"
S = 3


def icon(name, paint):
    target = Image.new("RGBA", (96*S, 96*S))
    draw = ImageDraw.Draw(target)

    def coords(a):
        return tuple(round(x*S) for x in a)

    def ellipse(a, color, ink=None, width=1):
        draw.ellipse(coords(a), fill=color, outline=ink, width=width*S)

    def box(a, radius, color, ink=None, width=1):
        draw.rounded_rectangle(coords(a), radius=radius*S, fill=color, outline=ink, width=width*S)

    def path(points, color, width):
        draw.line([coords(pair) for pair in points], fill=color, width=width*S, joint="curve")

    paint(ellipse, box, path)
    target.resize((96,96), Image.Resampling.LANCZOS).save(ROOT / (name+".png"), optimize=True)


INK = "#574653"
CREAM = "#f2d7b8"
ROSE = "#e9a9a0"
TEAL = "#658c94"


def cow(ell, box, line):
    line([(27,41),(20,20),(23,13)],"#d7a37b",9)
    line([(70,39),(76,20),(71,13)],"#d7a37b",9)
    ell((5,35,40,58),"#8b6877")
    ell((57,35,91,58),"#8b6877")
    ell((10,39,35,53),"#cb8c91")
    ell((63,39,85,53),"#cb8c91")
    ell((20,23,75,80),CREAM,INK,2)
    ell((20,24,42,57),"#957487")
    ell((38,22,57,32),"#aa8393")
    ell((31,42,42,55),INK)
    ell((54,42,65,55),INK)
    ell((33,44,37,47),"#fff4cd")
    ell((56,44,60,47),"#fff4cd")
    ell((26,55,70,81),ROSE,INK,2)
    ell((35,62,42,68),"#a96a72")
    ell((55,62,62,68),"#a96a72")
    line([(43,74),(48,75),(53,73)],"#965f65",2)
    box((33,78,64,85),4,TEAL)
    ell((43,81,53,92),"#d6a462",INK,1)


def milk(ell, box, line):
    box((27,24,70,83),12,CREAM,INK,3)
    box((37,16,60,32),6,CREAM,INK,2)
    box((35,12,62,22),5,TEAL,INK,2)
    line([(32,38),(32,66)],"#fff0d1",3)
    box((34,46,63,70),5,"#f8e9c9","#bd9b84",1)
    ell((44,52,54,64),TEAL)


def berries(ell, box, line):
    box((24,32,72,82),15,"#e8aba9",INK,3)
    ell((24,28,72,45),"#f1d2ca",INK,2)
    line([(58,34),(64,12),(74,10)],TEAL,6)
    ell((19,24,40,45),"#b96068",INK,1)
    line([(27,24),(29,19),(34,23)],"#769279",4)
    ell((25,29,28,32),CREAM)
    ell((32,35,34,38),CREAM)
    line([(30,49),(30,68)],"#f5d2c4",3)
    box((34,55,61,66),3,"#f3ddd0")


if __name__ == "__main__":
    icon("dairy_cow",cow)
    icon("fresh_milk",milk)
    icon("strawberry_milk",berries)
