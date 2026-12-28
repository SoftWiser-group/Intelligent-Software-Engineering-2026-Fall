"""Create one tiled, linear RGB brush mask for paths, stone and cultivated soil."""
from math import cos, pi
from pathlib import Path

from PIL import Image

from make_cottage_surfaces import noise_layer

SIZE = 256
OUTPUT = Path(__file__).resolve().parents[1] / "Assets/_Game/Resources/HarborArt/TerrainBrush.png"


def bake():
    wash = noise_layer(4, 5, 129)
    gravel = noise_layer(24, 25, 245)
    grains = noise_layer(56, 57, 626)
    layers = noise_layer(6, 7, 208)
    minerals = noise_layer(15, 21, 229)
    earth = noise_layer(12, 14, 275)
    image = Image.new("RGB", (SIZE, SIZE))
    pixels = image.load()
    for y in range(SIZE):
        for x in range(SIZE):
            u, v = (x + .5) / SIZE, (y + .5) / SIZE
            low = wash(u, v)
            mid = gravel(u, v)
            fine = grains(u, v)
            chips = max(0, mid + .35 * fine - .42)
            # Keep colour on the compacted surface broad and quiet. Relief renders the chips.
            path = .47 * low + .12 * mid + .055 * fine - .38 * chips
            warp = layers(u, v)
            strata = cos(2 * pi * (3 * v + .13 * warp + .03 * low))
            fleck = minerals(u,v)
            seam = max(0, strata)**12
            stone = .32*warp + .13*strata + .20*fleck + .065*fine
            stone += .09*seam - .23*max(0,-fleck-.22)
            clods = earth(u, v)
            soil = .35 * low + .38 * clods + .16 * mid + .09 * fine
            soil -= .46 * max(0, -mid - .30) ** 1.2
            pixels[x, y] = tuple(round(127.5 * (1 + max(-1, min(1, n)))) for n in (path, stone, soil))
    return image



RELIEF_OUTPUT = OUTPUT.with_name("TerrainRelief.png")


def bake_relief():
    """Pack three independent, periodic height fields into the RGB channels."""
    wash = noise_layer(4, 5, 129)
    gravel = noise_layer(24, 25, 245)
    mineral = noise_layer(15, 21, 229)
    layers = noise_layer(6, 7, 208)
    earth = noise_layer(12, 14, 275)
    grains = noise_layer(38, 41, 626)
    image = Image.new("RGB", (128, 128))
    pixels = image.load()
    for y in range(image.height):
        for x in range(image.width):
            u, v = (x + .5) / image.width, (y + .5) / image.height
            low = wash(u, v)
            mid = gravel(u, v)
            fine = grains(u, v)
            bed = earth(u, v)
            stratum = cos(2 * pi * (3 * v + .13 * layers(u, v) + .03 * low))
            # Traffic packs the surface flat and leaves only isolated embedded chips.
            dirt = .083 * low + .056 * mid + .025 * fine + .36 * max(0, mid + .16 * fine - .36)
            # Stone keeps broad ledges and a few shallow splits across the existing brush bands.
            flake = mineral(u, v)
            stone = .16 * stratum + .082 * flake - .23 * max(0, -stratum - .60) - .095 * max(0, -flake - .32)
            # Rounded clods rise above the finer soil stuck in the troughs.
            clod = max(0, bed + .23 * mid - .05)
            soil = .21 * bed + .36 * clod * clod + .051 * mid + .024 * fine
            pixels[x, y] = tuple(round(255 * max(0, min(1, .5 + h))) for h in (dirt, stone, soil))
    return image


if __name__ == "__main__":
    bake().save(OUTPUT, optimize=True)
    bake_relief().save(RELIEF_OUTPUT, optimize=True)
