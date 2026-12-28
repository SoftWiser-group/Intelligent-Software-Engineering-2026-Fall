"""Editable branch curves with folded, painted leaves in metre space."""

from math import cos, sin, tau
from pathlib import Path
from random import Random
from runpy import run_path

from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
section = run_path(str(ROOT / "Tools/model_tree_trunk.py"))["section"]
UP = Vector((0, 1, 0))

# Roots connect to the shared trunk or its main forks. The handles raise the
# centre of the canopy and bend older growth out and down toward the bank.
WILLOW = (
    ((.34,2.26,.01), (.43,3.57,.09), (1.24,2.50,.32)),
    ((.36,2.24,.01), (.91,3.29,-.12), (1.39,2.16,-.19)),
    ((.45,2.01,-.14), (.88,2.93,-.50), (1.02,1.91,-.61)),
    ((.62,2.10,-.25), (.53,3.22,-.64), (.37,2.25,-.81)),
    ((.30,2.08,.31), (.87,3.05,.51), (.98,2.04,.83)),
    ((.40,2.10,.41), (.37,2.99,.92), (.25,1.93,.96)),
    ((.24,1.84,.17), (-.21,3.16,.89), (-.45,2.12,.70)),
    ((-.52,1.64,-.10), (-.73,2.89,.41), (-1.09,1.99,.43)),
    ((-.74,2.10,-.17), (-1.00,3.21,-.10), (-1.32,2.20,-.34)),
    ((-.72,2.01,-.16), (-.71,3.15,-.72), (-.72,2.17,-.78)),
    ((.18,1.90,.00), (-.34,3.60,-.48), (-.08,2.66,-.61)),
    ((.30,2.16,.00), (-.06,3.78,.22), (-.28,2.75,.35)),
    ((.23,1.99,-.03), (.22,3.52,-.29), (.73,2.64,-.40)),
    ((.40,2.07,.36), (.59,3.10,.56), (.81,2.31,.63)),
    ((-.61,1.88,-.12), (-.41,3.11,.09), (-.27,2.27,.52)),
    ((.49,2.03,-.23), (1.27,3.00,.05), (1.54,1.99,.15)),
)
ALDER = (
    ((-.31,2.19,.21), (-.58,3.19,.43), (-.75,2.93,.56)),
    ((-.30,2.22,.20), (-.12,3.45,-.02), (.10,3.23,-.15)),
    ((-.25,2.15,.21), (.43,3.26,.17), (.45,3.03,.39)),
    ((-.55,1.77,.19), (-1.07,2.92,.25), (-1.41,2.47,.28)),
    ((-.77,2.12,.15), (-1.23,2.63,-.34), (-1.20,2.42,-.55)),
    ((-.42,1.49,.19), (-.83,2.63,.77), (-.88,2.46,.88)),
    ((-.16,1.68,.19), (-.08,2.77,1.0), (-.16,2.49,1.11)),
    ((.49,2.14,-.13), (.42,2.81,-.88), (.51,2.53,-1.03)),
    ((.39,1.80,-.18), (.95,2.51,-.51), (1.30,2.36,-.39)),
    ((.70,2.02,.27), (1.19,2.74,.39), (1.37,2.45,.56)),
    ((.57,1.87,.23), (.84,2.78,.86), (.76,2.46,1.06)),
    ((-.19,1.91,.20), (-.57,2.93,-.58), (-.70,2.64,-.85)),
    ((-.23,2.00,.21), (.51,3.06,-.55), (.74,2.85,-.57)),
    ((-.23,1.94,.23), (-.74,2.96,.83), (-.43,2.82,.70)),
    ((.49,1.84,.19), (1.03,2.80,.03), (1.12,2.73,.06)),
    ((-.34,1.42,.18), (-.89,2.44,-.24), (-1.16,2.23,-.29)),
)
WILLOW_COLORS = ("507e6a", "659b80", "91b582")
ALDER_COLORS = ("657e50", "819c61", "aab97a")


def unity(point):
    return Vector((point.x, -point.z, point.y))


def rgb(hex_color):
    return Vector(tuple(int(hex_color[i:i+2],16)/255 for i in (0, 2, 4)))


def leaf(tree, origin, axis, width, roll, dark, lit, crown, willow, phase, root_bend):
    forward = axis.normalized()
    across = forward.cross(UP).normalized()
    side = across * cos(roll) + forward.cross(across) * sin(roll)
    front = side.cross(forward).normalized()
    if front.y < -.1:
        front = -front

    # Longer willow leaves narrow gradually. Alder has a broad shoulder and
    # a short tip. A folded, double-sided surface needs only one set of faces.
    outline = ((0,0,0),(.21,.65,.05),(.49,1,.03),(.80,.60,-.06),(1,0,-.29),
               (.78,-.61,-.19),(.50,-.91,-.07),(.21,-.57,.01)) if willow else (
               (0,0,0),(.21,.59,.01),(.47,.96,-.03),(.81,.79,-.15),(1,0,-.15),
               (.82,-.73,-.17),(.52,-.94,-.09),(.23,-.54,-.02))
    points = []
    indices = []
    for t, w, bend in (*outline,(.53,0,.42)):
        at = origin + axis*t + width*(side*w + front*bend)
        points.append(unity(at))
        index = len(tree.verts)
        indices.append(index)
        tree.verts.append(tuple(points[-1]))
        tree.branch_bend[index] = (phase+.07*t, root_bend + (1-root_bend)*.50*t)
        color = dark.lerp(lit, .14+.75*t)
        color *= .93 + .07*(1-abs(w))
        # Alpha carries tissue thickness. It does not control coverage.
        tree.leaf_colors[index] = (*color, .73-.25*t+.09*(1-abs(w)))
        envelope = at - crown
        envelope.y *= .72
        envelope.normalize()
        tilt = front if front.dot(envelope) >= 0 else -front
        direction = (envelope * .76 + tilt * .24).normalized()
        tree.leaf_normals[index] = unity(direction)

    pigment = "719c70" if willow else "91a963"
    inner = len(outline)
    outward = unity(front)
    for i in range(inner):
        j = (i+1) % inner
        a,b,c = points[i],points[j],points[inner]
        face = (indices[i], indices[j], indices[inner])
        if (b-a).cross(c-a).dot(outward) < 0:
            face = face[::-1]
        tree.face(face, pigment, True)


def build_crown(tree, species):
    willow = species == "willow"
    recipes = WILLOW if willow else ALDER
    dark, middle, light = map(rgb, WILLOW_COLORS if willow else ALDER_COLORS)
    rng = Random(6254 if willow else 7238)
    crown = Vector((.22,2.58,.03)) if willow else Vector((-.12,2.53,.08))
    for i, (root, arch, end) in enumerate(recipes):
        root, arch, end = map(Vector, (root, arch, end))

        def curve(t):
            return (1-t)**2 * root + 2*t*(1-t)*arch + t*t*end

        def tangent(t):
            return ((1-t)*(arch-root)+t*(end-arch)).normalized()

        # An arch shares one material with its leaves. The larger woody
        # branches keep their existing painted longitudinal grain.
        first_tint, first_point = len(tree.tints), len(tree.verts)
        rings = ((0,.025),(.40,.019),(.73,.012),(1,.004))
        sides = 5
        stations = [(t, curve(t), radius) for t, radius in rings]
        phase = (i*.618034) % 1
        section(tree, [(point, radius) for _, point, radius in stations], rng.random()*tau, sides=sides)
        tree.tints[first_tint:] = ["907b60" if willow else "967d53"] * (len(tree.tints)-first_tint)
        for row, (bend, _) in enumerate(rings):
            for column in range(sides):
                tree.branch_bend[first_point + row*sides + column] = (phase,bend)

        for k, station in enumerate((.24,.405,.58,.75,.90)):
            t = station + rng.uniform(-.03,.028)
            # Place leaves on the exported straight section between rings.
            # Their roots and the matching part of the twig share its bend value.
            for number, side in enumerate((-1,1,-1 if (i+k)%2 == 0 else 1)):
                inner = number == 2
                at = t + (.046 if inner else .019*side)
                a, b = next((a,b) for a,b in zip(stations,stations[1:]) if at <= b[0])
                along = (at-a[0])/(b[0]-a[0])
                path = a[1].lerp(b[1], along)
                growth = (b[1]-a[1]).normalized()
                lateral = growth.cross(UP).normalized()
                end_ratio = 1 - .27*t
                spread = rng.uniform(.69,.99)
                lift = rng.uniform(-.52,-.22) if willow else rng.uniform(-.24,.31)
                axis = (growth*.72 + lateral*(side*spread) + UP*lift).normalized()
                length = rng.uniform(.34,.55) if willow else rng.uniform(.28,.48)
                width = rng.uniform(.055,.086) if willow else rng.uniform(.093,.151)
                reach = end_ratio * rng.uniform(.84,1.13)
                if inner:
                    axis = (growth*.24 + lateral*(side*.58) + UP*(.72 if k%2 else -.42)).normalized()
                    reach *= .69 + .25*sin(i+k)
                # One family of tints across the branch, and subtle shifts
                # between older leaves in the hollow and newer exposed tips.
                sun = min(1, max(0, (path.y-1.81)/1.33))
                mix = .18 + .60*sun
                root_color = dark.lerp(middle, mix * (.80 if inner else 1.0))
                tip_color = middle.lerp(light, mix + rng.uniform(-.12,.16))
                roll = side * rng.uniform(.21,.64) + .16*sin(i+k)
                base = path
                leaf(tree, base, axis * length*reach, width*reach, roll,
                     root_color, tip_color, crown, willow, phase, at)

        direction = (tangent(1) + UP*(-.33 if willow else .17)).normalized()
        leaf(tree, end, direction * (.30 if willow else .26),
             .063 if willow else .097, .19, middle, light, crown, willow, phase, 1)
