"""Print one transparent inventory seed packet for each illustrated field crop in the catalog."""
import json
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1] / "Assets/_Game/Resources"
PAPER = "#fff0cf"
INK = "#575062"
SEALS = {"radish": "#809bb2", "pumpkin": "#d39353", "strawberry": "#b96f7e"}


def paint(crop):
    key = crop["id"]
    with Image.open(ROOT / "Interface" / (key+".png")) as src:
        emblem = src.convert("RGBA")
    emblem = emblem.crop(emblem.getchannel("A").getbbox())
    side = 4
    packet = Image.new("RGBA", (72*side,72*side))
    pen = ImageDraw.Draw(packet)
    def polygon(points, color, outline=None, width=1.5):
        points = [(round(x*side),round(y*side)) for x,y in points]
        pen.polygon(points,fill=color)
        if outline: pen.line(points+[points[0]],fill=outline,width=round(width*side),joint="curve")
    def line(points, color, width):
        pen.line([(round(x*side),round(y*side)) for x,y in points],fill=color,width=round(width*side),joint="curve")
    band = SEALS.get(key,"#8a8db2")
    polygon([(11,7),(61,7),(63,61),(59,66),(13,66),(9,62)],PAPER,INK,2)
    polygon([(12,15),(16,20),(15,58),(12,63)],"#ddc8ac")
    polygon([(56,17),(60,14),(61,59),(57,61)],"#e5d3b5")
    polygon([(10,7),(61,7),(60,14),(57,18),(15,18),(11,15)],band,INK,1.6)
    line([(16,10),(54,10)],"#f4e2c6",1.3)
    line([(16,61),(55,61)],band,2)
    # At a 32 px shop size the crop must occupy most of the plain paper face.
    emblem.thumbnail((41*side,39*side),Image.Resampling.LANCZOS)
    packet.alpha_composite(emblem,(int(36*side-emblem.width/2),int(39.5*side-emblem.height/2)))
    packet.resize((96,96),Image.Resampling.LANCZOS).save(ROOT/"Interface"/(key+"_seed.png"),optimize=True)


if __name__=="__main__":
    catalog=json.loads((ROOT/"CropCatalog.json").read_text(encoding="utf-8"))
    for crop in catalog["crops"]:
        if not crop.get("treeYield",0):
            paint(crop)
