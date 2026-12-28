"""Weave an open, handheld bamboo basket in Unity metres."""
from math import cos, sin, tau
from pathlib import Path
from runpy import run_path

TOOLS = Path(__file__).resolve().parent
craft = run_path(str(TOOLS / "model_cottage_detail.py"))
SIDES = 28


def basket():
    part = craft["House"]("WovenHarvestBasket")

    def ring(rx, rz, height, over_under=0):
        points = []
        for i in range(SIDES):
            angle = i*tau/SIDES
            ripple = (1 if i % 2 else -1)*over_under
            points.append(((rx+ripple)*cos(angle), height, (rz+ripple)*sin(angle)))
        return points

    def strip(lower, upper, colors, inward=False):
        island = {}
        for i in range(SIDES):
            j = (i+1) % SIDES
            a = (i+.5)*tau/SIDES
            outward = (-cos(a), 0, -sin(a)) if inward else (cos(a), 0, sin(a))
            part.panel((lower[i], lower[j], upper[j], upper[i]),
                       colors[i % len(colors)], outward, island)

    # A bamboo floor and six over-under courses. Alternating the radial offset
    # gives the strips a shallow relief without modelling every fibre.
    bottom = ring(.233, .153, .030)
    part.grain(craft["WOOD"], (1, 0, 0))
    part.panel(bottom, "a4764f", (0, -1, 0))
    edge = bottom
    for course in range(6):
        t = (course+1)/6
        phase = .0055 if course % 2 else -.0055
        crest = ring(.233+.087*t, .153+.068*t, .030+.186*t-.007, phase)
        seam = ring(.231+.086*t, .151+.067*t, .030+.186*t, -phase*.42)
        shades = ("d0a16a", "be8e5e") if course % 2 else ("ba8b5b", "cea36d")
        part.grain(4, (1, 0, 0))
        strip(edge, crest, shades)
        strip(crest, seam, ("ae7c51", "b18458"))
        edge = seam

    # Rounded lip and wall return make this a container, even from overhead.
    outer = ring(.332, .232, .232)
    crest = ring(.326, .226, .249)
    inside = ring(.302, .202, .240)
    part.grain(craft["WOOD"], (1, 0, 0))
    strip(edge, outer, ("c99a65",))
    strip(outer, crest, ("e3ba83",))
    strip(crest, inside, ("d7ad76",), inward=True)
    recess = ring(.211, .133, .051)
    middle = ring(.266, .176, .155)
    strip(recess, middle, ("ac7d52", "b18356"), inward=True)
    strip(middle, inside, ("b6895a", "be9060"), inward=True)
    part.panel(recess, "a77c53", (0, 1, 0))

    for side in (-1, 1):
        # Grip, centred at (±.35, .225, -.052), mounts at two points on the rim.
        points = [(side*x,y,z-.052) for x,y,z in (
            (.303,.193,-.080),(.338,.202,-.056),(.350,.223,-.030),
            (.350,.225,.029),(.337,.207,.057),(.300,.191,.077))]
        for a,b in zip(points,points[1:]):
            part.grain(craft["WOOD"], tuple(v-u for u,v in zip(a,b)))
            part.beam(a,b,.017,"d8ac76",n=8)
    return part
