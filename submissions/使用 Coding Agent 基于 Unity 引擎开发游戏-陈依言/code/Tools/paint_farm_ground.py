"""Bake the farm's large landscape colour shapes into the existing meadow mesh."""
import json
from math import ceil, cos, exp, floor, radians, sin
from pathlib import Path
from random import Random


GRASS_EDGE = "95ad76"

# Broad paint washes, positioned to support the farm's gameplay landmarks.
WASHES = (
    (-8.0, 1.45, 4.7, 4.5, "769264", .78),  # orchard
    (-.30, 6.10, 7.3, 2.3, "738f69", .79),  # hedge and trees
    (6.95, -.72, 2.58, 4.55, "7c9d77", .84),  # river green
    (-.20, -.50, 3.75, 3.5, "b0b97d", .82),  # worked field
    (-1.3, -5.45, 5.1, 2.1, "88a46b", .69),  # foreground verge
    (-6.11, .73, 1.3, 2.36, "8d9e6d", .74),  # cottage verge
    (5.29, 1.92, 1.66, 1.30, "b2a47e", .74),  # warm, worn stall grounds
)


def blend(a, b, weight):
    result = []
    for i in (0, 2, 4):
        start, end = int(a[i:i+2], 16), int(b[i:i+2], 16)
        result.append(round(start + (end - start) * weight))
    return "".join(f"{channel:02x}" for channel in result)


def smoothstep(value):
    t = max(0.0, min(1.0, value))
    return t * t * (3 - 2 * t)


def planting_washes(root):
    planting = json.loads((root / "MeadowGrass.json").read_text(encoding="utf-8"))
    pigments = {item["id"]: tuple(int(item["ground"][i:i+2], 16) for i in (0, 2, 4))
                for item in planting["styles"]}
    for group in planting["groups"]:
        for patch in group["borderingPatches"]:
            yaw = radians(patch.get("yaw", 0))
            yield (patch["x"], patch["z"], patch["radiusX"] * 1.38, patch["radiusZ"] * 1.50,
                   cos(yaw), sin(yaw), pigments[patch["style"]])


def plant_bed_at(x, z, base, beds):
    density = 0.0
    pigment = [0.0, 0.0, 0.0]
    for cx, cz, rx, rz, c, s, tint in beds:
        dx, dz = x - cx, z - cz
        u, v = (dx*c + dz*s) / rx, (dz*c - dx*s) / rz
        weight = exp(-1.64 * (u*u + v*v))
        density += weight
        for i, channel in enumerate(tint):
            pigment[i] += weight * channel
    if density < .001:
        return base
    shade = "".join(f"{round(channel / density):02x}" for channel in pigment)
    return blend(base, shade, .54 * (1 - exp(-density)))


def wash_at(x, z):
    # Low-frequency drift keeps large shapes connected. The dirt and stones supply
    # the small-scale marks, so the background can sit behind the playable area.
    drift = round(3.2 * sin(.84 * x + .56 * z) + 2 * sin(.47 * x - 1.04 * z))
    color = "".join(f"{channel + drift:02x}" for channel in (152, 176, 115))
    for cx, cz, rx, rz, tint, amount in WASHES:
        distance_sq = ((x - cx) / rx) ** 2 + ((z - cz) / rz) ** 2
        color = blend(color, tint, exp(-distance_sq) * amount)
    return color


def paint_meadow(part, unity, outline):
    from mathutils import Vector
    from mathutils.geometry import delaunay_2d_cdt

    resources = Path(__file__).resolve().parents[1] / "Assets/_Game/Resources"
    beds = tuple(planting_washes(resources))
    boundary = list(zip(outline, outline[1:] + outline[:1]))

    def inside(x, z):
        intersections = 0
        for (ax, az), (bx, bz) in boundary:
            if (az > z) != (bz > z) and x < ax + (bx - ax) * (z - az) / (bz - az):
                intersections += 1
        return intersections % 2 != 0

    def distance_sq_to_edge(x, z):
        nearest = float("inf")
        for (ax, az), (bx, bz) in boundary:
            dx, dz = bx - ax, bz - az
            t = max(0, min(1, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz)))
            nearest = min(nearest, (x - ax - t * dx) ** 2 + (z - az - t * dz) ** 2)
        return nearest

    def pigment(x, z):
        # Match the top of the wet bank exactly, with a short transition inland.
        edge_weight = smoothstep(distance_sq_to_edge(x, z) ** .5 / .62)
        base = plant_bed_at(x, z, wash_at(x, z), beds)
        return blend(GRASS_EDGE, base, edge_weight)

    contour = [Vector(p) for p in outline]
    points = list(contour)
    stride = .59
    rng = Random(613)
    xs, zs = zip(*outline)
    for row in range(floor(min(zs) / stride), ceil(max(zs) / stride)):
        for column in range(floor(min(xs) / stride), ceil(max(xs) / stride)):
            x = (column + .22 * (row % 2) + rng.uniform(-.16, .16)) * stride
            z = (row + rng.uniform(-.16, .16)) * stride
            if inside(x, z) and distance_sq_to_edge(x, z) > .0064:
                points.append(Vector((x, z)))

    polygon = list(range(len(contour)))
    # CDT expects a counter-clockwise contour in the input XZ plane. Unity's
    # upward face uses the opposite winding after conversion into Blender space.
    verts, _, faces, *_ = delaunay_2d_cdt(points, [], [polygon], 1, .00001, False)
    start = len(part.verts)
    part.verts.extend(unity((x, 0, z)) for x, z in verts)
    colors = [pigment(x, z) for x, z in verts]
    # The material's swatch range also drives seasons and grass grain. Catch a
    # paint recipe that falls outside the range before it reaches the player.
    surfaces = json.loads((resources / "SceneLooks.json").read_text(encoding="utf-8"))["surfaces"]
    swatches = next(r["grass"] for r in surfaces if r["model"] == "Meadow" and r["node"] == "")
    for i in (0, 2, 4):
        channel = [int(color[i:i+2], 16) for color in colors]
        bounds = [int(color[i:i+2], 16) for color in swatches]
        if min(channel) < min(bounds) or max(channel) > max(bounds):
            raise ValueError("The Meadow grass swatches must cover the baked meadow pigments")
    for face in faces:
        corners = tuple(reversed(face))
        part.brush_faces[len(part.faces)] = (0, [colors[i] for i in corners])
        part.face((start + i for i in corners), GRASS_EDGE)
    return pigment
