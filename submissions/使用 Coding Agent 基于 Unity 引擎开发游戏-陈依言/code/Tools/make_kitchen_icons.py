"""Render the kitchen and orchard icons on the harbor toolbar's 72-unit grid."""
from pathlib import Path
from PIL import Image, ImageDraw

OUTPUT = Path(__file__).resolve().parents[1] / "Assets/_Game/Resources/Interface"
SCALE = 5
INK = "#484154"
CREAM = "#ffe8c5"
LEAF = "#668a67"


class Icon:
    def __init__(self):
        self.image = Image.new("RGBA", (72 * SCALE, 72 * SCALE))
        self.draw = ImageDraw.Draw(self.image)

    @staticmethod
    def coords(values):
        return tuple(round(v * SCALE) for v in values)

    def oval(self, box, fill, edge=None, weight=2):
        self.draw.ellipse(self.coords(box), fill=fill, outline=edge, width=round(weight * SCALE))

    def line(self, points, color, width):
        self.draw.line(self.coords(points), fill=color, width=round(width * SCALE), joint="curve")

    def shape(self, points, fill, edge=INK, weight=2):
        scaled = self.coords(points)
        self.draw.polygon(scaled, fill=fill)
        if edge:
            self.draw.line(scaled + scaled[:2], fill=edge, width=round(weight * SCALE), joint="curve")

    def write(self, name):
        self.image.resize((96, 96), Image.Resampling.LANCZOS).save(OUTPUT / (name + ".png"))


def kitchen():
    icon = Icon()
    # Two end grain rings and a flame mark the stove, even at toolbar scale.
    icon.line((16, 56, 52, 62), INK, 8)
    icon.line((16, 56, 52, 62), "#ac7a58", 4)
    icon.line((18, 63, 54, 54), INK, 8)
    icon.line((18, 63, 54, 54), "#ca9467", 4)
    icon.oval((14, 59, 21, 67), "#e8b782", INK, 1)
    icon.shape((23, 53, 24, 44, 29, 48, 37, 39, 39, 48, 45, 43, 48, 54, 39, 59, 30, 58), "#ec9160")
    icon.shape((31, 55, 36, 48, 40, 54, 38, 58, 32, 58), "#ffd184", None)
    icon.oval((4, 31, 23, 41), "#597f78", INK)
    icon.oval((50, 31, 68, 41), "#597f78", INK)
    icon.shape((12, 32, 60, 32, 57, 46, 49, 51, 24, 51, 16, 45), "#66948b")
    icon.line((18, 42, 22, 46, 29, 47), "#aed0af", 2)
    icon.oval((11, 24, 61, 36), "#a4c1a8", INK)
    icon.shape((13, 29, 17, 24, 29, 20, 44, 20, 55, 24, 59, 29), "#86ac9c")
    icon.oval((31, 15, 41, 23), "#d4aa71", INK)
    icon.line((46, 19, 48, 14, 46, 11, 48, 6), "#8f8e97", 2)
    icon.write("kitchen")


def radish_soup():
    icon = Icon()
    # Celadon bowl, light broth and red-edged cross sections.
    icon.oval((25, 52, 49, 61), "#86aaaf", INK)
    icon.shape((7, 32, 64, 32, 60, 45, 54, 51, 44, 56, 30, 57, 18, 52, 10, 43), "#a8c4cc")
    icon.line((15, 44, 22, 50, 29, 52), "#f0e6cb", 3)
    icon.oval((6, 22, 65, 41), CREAM, INK)
    icon.oval((11, 26, 60, 37), "#ecbf83")
    icon.oval((19, 26, 31, 34), "#f6ebd0", "#cf7473", 2)
    icon.oval((35, 29, 45, 35), "#fcefd4", "#cf7473", 1)
    icon.shape((32, 30, 27, 25, 27, 21, 33, 23, 35, 28, 37, 23, 43, 21, 42, 26, 36, 31), LEAF, None)
    for x, y in ((25, 17), (39, 17)):
        icon.line((x, y, x + 2, y - 4, x, y - 7, x + 1, y - 10), "#9a8b92", 2)
    icon.write("radish_soup")


def pumpkin_stew():
    icon = Icon()
    # Oval terracotta casserole, squash wedges and a wooden serving spoon.
    icon.line((46, 29, 59, 11), INK, 6)
    icon.line((46, 29, 59, 11), "#c19968", 3)
    icon.oval((3, 32, 19, 42), "#c48064", INK)
    icon.oval((54, 32, 69, 42), "#c48064", INK)
    icon.shape((11, 32, 61, 32, 58, 50, 50, 57, 24, 57, 15, 51), "#ce8866")
    icon.line((18, 45, 20, 50, 27, 53), "#efb88b", 3)
    icon.oval((10, 24, 62, 41), CREAM, INK)
    icon.oval((14, 26, 58, 37), "#b86b48")
    icon.shape((18, 29, 28, 19, 39, 25, 32, 33, 22, 34), "#edac56")
    icon.shape((18, 29, 22, 34, 32, 33, 34, 30, 22, 31), "#7c8a5b", None)
    icon.shape((35, 28, 46, 21, 53, 29, 48, 35, 38, 35), "#f5b966")
    icon.line((38, 33, 47, 33, 51, 29), "#80895a", 2)
    icon.oval((29, 29, 36, 34), "#f5ddbd", "#cf7770", 1)
    icon.line((22, 17, 24, 14, 22, 11, 24, 7), "#9a8b92", 2)
    icon.write("pumpkin_stew")


def mandarin():
    icon = Icon()
    icon.oval((10, 24, 62, 61), "#dc813f", INK)
    icon.oval((12, 25, 58, 55), "#f6a750")
    icon.line((18, 37, 20, 33, 24, 31), "#ffe2a0", 3)
    for x, y in ((48, 48), (53, 44), (42, 51)):
        icon.oval((x, y, x + 1.7, y + 1.3), "#d78343")
    icon.line((31, 27, 36, 28, 41, 26), "#94704b", 2)
    icon.line((36, 27, 39, 18, 43, 13), INK, 3)
    icon.shape((38, 21, 29, 22, 22, 18, 17, 11, 25, 10, 32, 12, 37, 16), "#83a66e")
    icon.line((22, 13, 31, 17, 36, 20), "#b2be83", 1.2)
    icon.write("mandarin")


def strawberry():
    icon = Icon()
    icon.shape((13,28,17,23,24,20,35,21,42,20,52,22,59,28,61,35,58,44,
                52,51,44,58,37,62,32,62,24,57,17,49,12,41,11,34), "#db5c60")
    icon.shape((14,31,20,25,28,23,39,25,47,22,54,25,55,31,50,40,39,49,
                29,51,19,45,14,39), "#ef7875", None)
    for x,y in ((21,33),(32,29),(46,30),(54,34),(26,40),(39,36),
                (48,42),(34,46),(22,47),(41,50),(34,55)):
        icon.line((x,y,x-.6,y+2.4),"#ffdf98",1.9)
    icon.line((35,25,39,16,45,11),INK,3.6)
    icon.line((36,24,39,18,44,12),"#81a066",1.8)
    icon.shape((34,22,29,16,22,15,25,21,16,20,20,25,27,27,24,32,
                32,30,36,26,41,30,46,31,43,25,52,24,46,20,39,21,36,23),"#71965d",INK,1.4)
    icon.line((28,20,34,24,39,23),"#acba79",1.2)
    icon.write("strawberry")


def shipping_receipt():
    icon = Icon()
    # A folded dock slip with a clipped corner and a stamped scallop emblem.
    icon.shape((12,13,48,9,59,18,62,56,58,61,53,59,49,63,43,61,38,65,
                32,63,26,66,21,63,16,65,10,20), "#d6ac80", INK, 2)
    icon.shape((14,15,47,11,57,19,60,54,56,57,51,55,47,59,42,57,37,61,
                32,59,27,62,22,59,18,61,12,21), "#fff1d2", None)
    icon.shape((46,11,47,21,57,20), "#edc58e", "#9a725e", 1.4)
    icon.line((19,24,37,22), "#805e55", 2.8)
    icon.line((20,31,40,29), "#af9276", 2.1)
    icon.line((21,38,32,37), "#af9276", 1.8)
    icon.line((22,47,29,46), "#af9276", 1.8)
    icon.oval((34,34,55,55), "#e7a18a", "#a14f48", 1.4)
    icon.oval((36.5,36.5,52.5,52.5), "#c36c5e")
    icon.shape((38,43,39,41,41,41,42,39,44,40,46,38,48,40,50,40,51,43,
                46,49,44,50,42,49), "#fff0ca", None)
    icon.write("shipping_receipt")


def strawberry_jam():
    icon = Icon()
    # Broad glass heel, ladled preserve and a cream paper label.
    icon.shape((20,22,51,22,53,29,59,33,62,38,62,53,58,59,50,62,
                22,62,14,59,10,54,10,37,13,32,19,29), "#c6ada3")
    icon.shape((13,38,18,34,25,35,34,33,43,34,54,33,59,37,59,53,
                55,57,48,59,22,59,16,56,13,52), "#a33950", None)
    icon.shape((14,40,18,37,25,36,24,57,18,55,14,51), "#cb5662", None)
    icon.line((14,39,14,45), "#ffe6d3", 2.1)
    icon.line((53,55,57,52,58,47), "#d47c79", 1.6)
    icon.shape((23,38,29,36,44,36,49,39,48,51,42,55,29,55,23,51), "#fff0ce", "#85475a", 1.5)
    # The large strawberry silhouette survives downsampling in the inventory.
    icon.shape((29,44,31,41,35,41,37,42,39,40,43,42,44,45,42,48,36,52,31,49), "#c44858", None)
    icon.shape((35,42,31,40,35,40,36,38,38,41,41,39,40,42,37,44), "#637953", None)
    icon.line((33,45,33,46), "#ffd996", 1.4)
    icon.line((38,46,37,47), "#ffd996", 1.4)
    # A fluted linen cover and a side knot give the jar a different silhouette from citrus jam.
    icon.shape((17,17,21,14,32,12,47,13,53,16,56,21,61,27,58,30,53,28,
                49,31,44,28,39,31,34,29,29,31,24,28,20,30,16,28,12,30,10,27), "#f5dfb7", INK, 2)
    icon.oval((18,12,53,22), "#fff0ce", "#b79580", 1.3)
    for x in (18,27,42,51):
        icon.line((x,23,x-1,26), "#cfad8f", 1.2)
    icon.line((15,22,26,24,42,24,55,21), "#865b48", 2.5)
    icon.line((46,25,51,29,53,33), "#785044", 1.7)
    icon.oval((49,21,55,25), "#c39c6f", "#795042", 1)
    icon.write("strawberry_jam")


def mandarin_jam():
    icon = Icon()
    # A squat preserve jar with a gingham lid and a citrus-slice label.
    icon.shape((20, 23, 52, 23, 52, 29, 57, 34, 57, 56, 54, 61, 47, 63,
                25, 63, 18, 60, 15, 55, 15, 34, 20, 29), "#e4b99a")
    icon.shape((18, 39, 23, 36, 31, 38, 42, 36, 49, 37, 54, 35, 54, 55,
                51, 59, 24, 59, 18, 55), "#df8446", None)
    icon.line((19, 35, 23, 31, 23, 27), "#fff1cc", 2)
    icon.line((20, 49, 20, 54, 23, 57), "#ffd293", 2)
    icon.shape((18, 14, 52, 14, 57, 21, 56, 27, 50, 25, 45, 27, 40, 25,
                33, 27, 27, 25, 22, 28, 15, 25, 15, 21), "#e7af90")
    icon.oval((17, 11, 54, 20), "#f3d6aa", INK)
    icon.line((23, 21, 51, 20), "#ac715d", 2)
    for x in (22, 31, 41, 50):
        icon.line((x, 22, x - 1, 25), "#c58173", 2)
    icon.oval((25, 36, 48, 56), "#ffedce", "#a56951", 1)
    icon.oval((29, 39, 44, 53), "#ed9d4f", "#dc8743", 1)
    for x, y in ((31, 42), (40, 41), (42, 48), (35, 51)):
        icon.line((36, 46, x, y), "#ffe6ad", 1.2)
    icon.write("mandarin_jam")


def sprinkler():
    icon = Icon()
    brass, honey, blue = "#c8995b", "#f0c887", "#83bec5"
    icon.shape((14,53,35,44,56,53,56,59,35,68,14,59),"#53757b")
    icon.shape((14,52,35,44,56,52,35,62),blue)
    icon.oval((26,49,45,58),brass,INK)
    icon.shape((31,28,40,28,42,50,36,54,29,50),blue)
    icon.line((31,46,36,48,40,46),"#d0e1d7",2)
    # Show the back nozzles before the hub and the nearer pair across its foot.
    for ex,ey,front in ((12,18,False),(57,18,False),(13,40,True),(60,37,True)):
        dx=1 if ex>35 else -1
        underside=(35,28,ex-dx*5,ey+4,ex,ey)
        icon.line(underside,INK,6.5)
        icon.line(underside,brass,3.6)
        icon.line((ex-dx*3,ey+3,ex,ey),honey,5)
        icon.oval((ex-3.1,ey-2.1,ex+3.1,ey+2.1),INK)
        if not front and ex==57:
            icon.oval((27,21,44,32),blue,INK)
            icon.oval((30,19,41,26),honey,INK,1)
            icon.oval((33,17,38,22),"#c67752",INK,1)
    icon.write("sprinkler")


if __name__ == "__main__":
    kitchen()
    radish_soup()
    pumpkin_stew()
    mandarin()
    mandarin_jam()
    strawberry_jam()
    shipping_receipt()
    strawberry()
    sprinkler()
