"""Bake one linear brush texture for Aru's coat, cap, muzzle and apron."""
from math import cos, sin, tau
from pathlib import Path

from PIL import Image

from make_cottage_surfaces import noise_layer

SIZE = 256
OUTPUT = Path(__file__).resolve().parents[1] / "Assets/_Game/Resources/HarborArt/AruSurfaces.png"


def bake():
    wash = noise_layer(6, 6, 193)
    clumps = noise_layer(23, 12, 714)
    bristle = noise_layer(53, 20, 521)
    dye = noise_layer(5, 7, 669)
    thread = noise_layer(32, 30, 824)
    image = Image.new("RGBA", (SIZE,SIZE))
    pixels = image.load()
    for y in range(SIZE):
        for x in range(SIZE):
            u,v = (x+.5)/SIZE,(y+.5)/SIZE
            cloud = wash(u,v)
            # The shorter lines follow the vertical flow of the coat. Larger
            # strokes survive in the mips used by the ordinary farm camera.
            flow = u + .013*sin(tau*v) + .009*cloud
            fine = bristle(flow,v)
            tufts = clumps(flow,v)
            fur = .22*cloud + .30*tufts + .16*fine - .15*max(0,-tufts-.24)
            strands = sin(tau*(38*u + .20*thread(u,v)))
            cross = sin(tau*(39*v - .14*thread(u,v)))
            weave = strands*cross
            pigment = dye(u,v)
            cap = .52*pigment + .22*weave + .15*thread(u,v)
            muzzle = .40*cloud + .23*tufts + .18*fine
            apron = .66*pigment + .18*weave + .18*thread(u,v)
            pixels[x,y] = tuple(round(127.5*(1+max(-1,min(1,n)))) for n in (fur,cap,muzzle,apron))
    return image


if __name__ == "__main__":
    bake().save(OUTPUT, optimize=True)
