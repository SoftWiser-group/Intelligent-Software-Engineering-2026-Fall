"""Paint compact field-guide illustrations for the harbor insects."""
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "Assets/_Game/Resources/Interface"


def butterfly(draw, dark, top, lower, spot, tails):
    wing = [(94,89),(74,52),(49,35),(25,40),(18,54),(19,76),(33,95),(44,109),
            (33,127),(35,148),(53,157),(71,151),(88,139),(94,118)]
    for flip in (1,-1):
        outline = [(96+flip*(x-96),y) for x,y in wing]
        if tails:
            outline[11]=(96+flip*(55-96),167)
        draw.polygon(outline,fill=dark)
        inside = [(96+(x-96)*.88, (y-96)*.87+96) for x,y in outline]
        draw.polygon(inside,fill=top)
        draw.polygon([inside[i] for i in range(7,14)],fill=lower)
        for x,y,r in ((41,54,5),(29,69,4),(62,53,3),(49,137,5),(65,143,3)):
            x=96+flip*(x-96)
            draw.ellipse((x-r,y-r*.72,x+r,y+r*.72),fill=spot)
        draw.line((96,82,84 if flip>0 else 108,65,71 if flip>0 else 121,59),fill=dark,width=4)
    draw.ellipse((90,71,102,133),fill="#514c55")
    draw.ellipse((89,66,103,82),fill="#67515a")


def firefly(draw):
    draw.ellipse((72,89,121,160),fill="#d3dca0")
    draw.ellipse((77,103,115,143),fill="#ebebb0")
    draw.ellipse((82,106,111,131),fill="#fff3af")
    for sign in (-1,1):
        points=[(96+sign*x,y) for x,y in ((6,85),(23,68),(45,62),(61,65),(60,80),(48,96),(29,108),(8,111))]
        draw.polygon(points,fill="#69888a")
        draw.line((96+sign*9,102,96+sign*49,74),fill="#bcd5cd",width=5)
    draw.ellipse((83,53,109,103),fill="#414e58")
    draw.ellipse((85,45,107,66),fill="#5e7673")
    for sign in (-1,1):
        draw.line((96+sign*5,53,96+sign*18,31,96+sign*26,28),fill="#414e58",width=5)


for name, palette in (
    ("insect_apricot",("#64495d","#dd8058","#eda46d","#fff0a9",False)),
    ("insect_river_blue",("#374362","#70adc1","#5573a1","#d9eff0",True)),
    ("insect_moss_lantern",None),
):
    icon = Image.new("RGBA",(192,192))
    brush = ImageDraw.Draw(icon)
    if palette:
        butterfly(brush,*palette)
    else:
        firefly(brush)
    icon.resize((128,128),Image.Resampling.LANCZOS).save(OUTPUT / (name + ".png"),optimize=True)
