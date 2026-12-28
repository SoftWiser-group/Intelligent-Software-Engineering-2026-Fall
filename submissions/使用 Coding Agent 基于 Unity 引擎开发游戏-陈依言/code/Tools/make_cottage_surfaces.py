"""Bake a seamless linear RGBA mask for timber, fired clay, lime render and canvas."""
import math
from pathlib import Path
import random

from PIL import Image

SIZE = 256
OUTPUT = Path(__file__).resolve().parents[1] / "Assets/_Game/Resources/HarborArt/CottageSurfaces.png"
TAU = math.tau


def noise_layer(columns, rows, seed):
    """Periodic smooth value field; integer extents make each image edge tile."""
    rng = random.Random(seed)
    grid = [[rng.uniform(-1.0, 1.0) for _ in range(columns)] for _ in range(rows)]

    def sample(u, v):
        x, y = u * columns, v * rows
        ix, iy = math.floor(x), math.floor(y)
        a, b = x - ix, y - iy
        a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b)
        top, bottom = grid[iy % rows], grid[(iy + 1) % rows]
        left, right = ix % columns, (ix + 1) % columns
        first = top[left] + a * (top[right] - top[left])
        last = bottom[left] + a * (bottom[right] - bottom[left])
        return first + b * (last - first)
    return sample


def wrap_offset(d):
    return d - math.floor(d + 0.5)


def bake():
    flow = noise_layer(3, 5, 52)
    broken = noise_layer(8, 27, 17)
    wash = noise_layer(5, 7, 110)
    kiln = noise_layer(4, 3, 136)
    clay = noise_layer(18, 14, 31)
    lime = noise_layer(11, 13, 152)
    pores = noise_layer(48, 53, 210)
    dye = noise_layer(5, 4, 404)
    fibres = noise_layer(25, 25, 502)
    rng = random.Random(271)
    image = Image.new("RGBA", (SIZE, SIZE))
    pixels = image.load()
    for y in range(SIZE):
        for x in range(SIZE):
            u, v = (x + 0.5) / SIZE, (y + 0.5) / SIZE
            # Dark latewood ribbons turn and part around the knots. Fine grain follows them.
            bend = 0.027 * flow(u, v) + 0.012 * math.sin(TAU * (u + v))
            eye = 0
            for cx, cy, lean in ((0.26, 0.31, 0.22), (0.77, 0.74, -0.15)):
                dx, dy = wrap_offset(u - cx), wrap_offset(v - cy)
                dy += lean * dx
                r = (dx / 0.15) ** 2 + (dy / 0.042) ** 2
                bend += 0.080 * (dy / 0.042) * math.exp(-0.75 * r)
                eye -= 0.49 * math.exp(-6 * r)
            cross = v + bend
            rings = math.cos(TAU * (11 * cross + 0.18 * flow(u, v)))
            hairline = max(0.0, math.cos(TAU * (27 * cross - 0.17 * flow(u, v)))) ** 8
            timber = (0.17 * rings - 0.50 * max(rings, 0.0) ** 6 - 0.14 * hairline
                      + 0.31 * wash(u, v) + 0.16 * broken(u, v) + eye + 0.13)
            # Clay retains a large uneven firing wash with occasional dark iron freckles.
            grit = pores(u, v)
            iron = max(0.0, -grit - 0.39) ** 1.4
            slip = math.cos(TAU * (4 * u + v + 0.29 * clay(u, v)))
            terra = 0.69 * kiln(u, v) + 0.23 * clay(u, v) + 0.13 * slip - 0.8 * iron
            # Broad overlapping trowel sweeps carry a sparse aggregate instead of grey static.
            trowel = max(0, math.cos(TAU * (2 * u - 4 * v + 0.35 * wash(u, v)))) ** 9
            plaster = 0.46 * wash(u, v) + 0.32 * lime(u, v) + 0.25 * trowel + 0.24 * grit
            plaster -= 1.10 * max(0.0, -grit - 0.39)
            fleck = rng.uniform(-0.06, 0.06)
            # Coarse dye clouds remain visible at play distance. Crossed threads stay in the near mips.
            warp = math.sin(TAU * (43 * u + 0.18 * fibres(u, v)))
            weft = math.sin(TAU * (43 * v - 0.15 * fibres(u, v)))
            canvas = 0.54 * dye(u, v) + 0.20 * wash(u, v) + 0.16 * (warp * weft) + 0.17 * fibres(u, v)
            channels = (timber + 0.5 * fleck, terra + fleck, plaster + 0.7 * fleck, canvas)
            pixels[x, y] = tuple(round(127.5 * (1 + max(-1, min(1, n)))) for n in channels)
    return image


if __name__ == "__main__":
    bake().save(OUTPUT, optimize=True)
