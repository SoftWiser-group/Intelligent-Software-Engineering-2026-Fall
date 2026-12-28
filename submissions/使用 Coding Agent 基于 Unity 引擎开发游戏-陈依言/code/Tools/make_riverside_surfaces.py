"""Bake brush masks for bark, fired brick, glaze and folded linen."""
import math
from pathlib import Path

from PIL import Image

from make_cottage_surfaces import noise_layer, wrap_offset

SIZE = 256
OUTPUT = Path(__file__).resolve().parents[1] / "Assets/_Game/Resources/HarborArt/RiversideSurfaces.png"


def bake():
    wander = noise_layer(4,8,422)
    fibre = noise_layer(8,29,264)
    glaze = noise_layer(8,8,908)
    firing = noise_layer(5,6,794)
    grit = noise_layer(61,57,81)
    cloth = noise_layer(7,6,207)
    image = Image.new("RGBA", (SIZE, SIZE))
    pixels = image.load()
    for y in range(SIZE):
        v = (y+.5)/SIZE
        for x in range(SIZE):
            u = (x+.5)/SIZE
            stroke = v + .037*wander(u,v)
            seam = 0.0
            for center_u,center_v,skew in ((.32,.16,.35),(.76,.66,-.24)):
                fall = wrap_offset(u-center_u)
                across = wrap_offset(v-center_v) + fall*skew
                around = (fall/.148)**2 + (across/.059)**2
                stroke += .03*math.exp(-around)*across/.059
                seam -= .55*math.exp(-5*around)
            broken = .73 + .27*fibre(u,v)
            valley = max(0, math.cos(math.tau*(12*stroke+.16*fibre(u,v))))**7 * broken
            ridge = max(0, math.sin(math.tau*(12*stroke+.17*fibre(u,v))))**5
            broken_edge = max(0, math.sin(math.tau*(27*stroke+.2*wander(u,v))))**8
            bark = (.22*ridge - .62*valley - .16*broken_edge + .29*fibre(u,v)
                    + .25*wander(u,v) + .15*glaze(u,v) + seam + .08)
            pores = grit(u,v)
            clay = .65*firing(u,v) + .20*glaze(u,v) + .19*pores
            clay -= .92*max(0,-pores-.30)**1.35
            porcelain = .51*glaze(u,v) + .31*wander(u,v) - .61*max(0,-pores-.54)
            thread = math.sin(math.tau*45*u)*math.sin(math.tau*47*v)
            linen = .46*cloth(u,v) + .19*thread + .14*pores
            pixels[x,y] = tuple(round(127.5*(1+max(-1,min(1,mask)))) for mask in (bark,clay,porcelain,linen))
    return image


if __name__ == "__main__":
    bake().save(OUTPUT, optimize=True)
