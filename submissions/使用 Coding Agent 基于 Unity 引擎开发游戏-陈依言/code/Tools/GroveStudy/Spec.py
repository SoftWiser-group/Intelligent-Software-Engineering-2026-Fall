"""Shore crowns with arching mass, continuous leaf color, and hanging sprays."""
from math import cos, pi, sin
from pathlib import Path
from runpy import run_path

from mathutils import Vector

fold_leaf = run_path(str(Path(__file__).resolve().parents[1] / "model_orchard.py"))["folded_leaf"]


def lobe_point(lobe, angle, latitude):
    center, rx, rz, depth, lean_x, phase = lobe
    profile = max(.012, cos(latitude)) ** .83
    rise = sin(latitude)
    scallops = .107 * sin(3 * angle + phase) + .046 * cos(5 * angle - phase)
    edge = profile * (1 + scallops * profile)
    return Vector((center[0] + lean_x * rise + rx * edge * cos(angle),
                   center[1] + depth * rise + .095 * sin(2 * angle - phase) * profile,
                   center[2] + rz * edge * sin(angle)))


def rgb(pigment):
    return tuple(int(pigment[i:i+2], 16) / 255 for i in (0, 2, 4))


def crown_lobe(tree, lobe, colors, sides=16, rings=8):
    start = len(tree.verts)
    bottom, middle, top = [Vector(rgb(color)) for color in colors]
    for j in range(rings + 1):
        latitude = -pi / 2 + pi * j / rings
        weight = (sin(latitude) + 1) * .5
        tint = bottom.lerp(middle, weight / .56) if weight < .56 else middle.lerp(top, (weight - .56) / .44)
        for k in range(sides):
            angle = 2 * pi * k / sides
            x, y, z = lobe_point(lobe, angle, latitude)
            tree.leaf_colors[len(tree.verts)] = (*tint, 1.0)
            tree.verts.append((x, -z, y))

    for j in range(rings):
        for k in range(sides):
            a = start + j * sides + k
            b = start + j * sides + (k + 1) % sides
            tree.face((a, a + sides, b + sides, b), colors[1], True)

    tree.face(range(start, start + sides), colors[0])
    cap = start + rings * sides
    tree.face(reversed(range(cap, cap + sides)), colors[2])


def leaf_sprays(tree, lobes, sites, colors, droop):
    # The base of each fold sits just below the crown surface.
    for index, angle, latitude, length in sites:
        radial = Vector((cos(angle), 0, sin(angle)))
        origin = lobe_point(lobes[index], angle, latitude) - radial * .052
        for turn, size in ((-.33, .83), (.04, 1.0), (.39, .74)):
            a = angle + turn
            tip = Vector((cos(a), droop + turn * .48, sin(a))).normalized()
            fold_leaf(tree, origin, tip * (length * size), length * .21, colors)


def build_crown(tree, species):
    if species == "willow":
        colors = ("4b7257", "709770", "9bbb89")
        lobes = (
            ((0.26, 2.65,  .04), 1.20, .75, .50, .23, 0.0),
            ((-.27, 2.90, -.08), .68, .58, .52, .25, .8),
            (( .89, 2.81, -.14), .75, .71, .42, .30, 1.6),
            ((-.81, 2.20, -.15), .36, .32, .53, -.18, 2.4),
            ((-.35, 2.30,  .42), .34, .33, .51, .05, 3.1),
            (( .49, 2.29,  .39), .35, .30, .59, .20, 4.0),
            (( 1.15, 2.25, -.14), .31, .35, .55, .22, 4.8),
        )
        sites = ((0, 2.81, -.20, .43), (0, -1.60, -.16, .36), (1, -2.40, .06, .32),
                 (2, -.33, -.27, .43), (3, -2.71, -.57, .37), (4, 2.18, -.43, .38),
                 (5, 1.17, -.44, .40), (6, -.86, -.54, .43))
        leaf_sprays(tree, lobes, sites, ("89aa7e", "6c966d", "4e7459"), -1.42)
    elif species == "alder":
        colors = ("516d43", "759251", "a5b873")
        lobes = (
            ((-.10, 2.50,  .07), 1.09, .80, .45, -.04, .4),
            ((-.18, 2.73, -.13), .78, .67, .55, .08, 1.2),
            (( .65, 2.51,  .29), .71, .57, .43, .15, 2.1),
            (( .91, 2.40, -.24), .46, .45, .40, .10, 2.9),
            ((-1.02, 2.26,  .18), .49, .37, .36, -.09, 3.6),
            ((-.45, 2.16, -.53), .43, .40, .33, .03, 4.3),
            (( .49, 2.16,  .48), .43, .44, .35, .10, 5.1),
        )
        sites = ((0, 1.99, -.12, .29), (0, -1.22, -.18, .29), (1, -2.53, .12, .30),
                 (2, .66, -.24, .34), (3, -.82, -.37, .29), (4, 2.97, -.15, .32),
                 (5, -1.53, -.03, .31), (6, 1.24, -.28, .30))
        leaf_sprays(tree, lobes, sites, ("91ad69", "769755", "566f44"), -.65)
    else:
        raise ValueError(f"Unsupported tree species: {species}")

    for lobe in lobes:
        crown_lobe(tree, lobe, colors)
