"""Build the shipping chest and the soil-filled terracotta window box."""
from pathlib import Path
from runpy import run_path

from mathutils import Vector

TOOLS = Path(__file__).resolve().parent
workshop = run_path(str(TOOLS / "model_cottage_detail.py"))
House = workshop["House"]
WOOD, CLAY, PLASTER = (workshop[key] for key in ("WOOD", "CLAY", "PLASTER"))


def shipping_chest():
    chest = House("ShippingCrate")
    oak = ("b58b62", "c2976c", "ae805b", "c89b70")
    frame = "936a4c"
    iron = "59696c"
    rivet = "bc9b67"

    # A raised floor, perimeter rails and vertical staves wrap all four sides.
    chest.grain(WOOD, (1, 0, 0))
    chest.box((0, .095, 0), (1.04, .071, .632), "795940", .018)
    for x in (-.478, .478):
        for z in (-.282, .282):
            chest.timber((x, .012, z), (x, .698, z), .141, .129, frame)
    for side in (-1, 1):
        z = side * .335
        for i, x in enumerate((-.377, -.226, -.075, .076, .227, .378)):
            chest.timber((x, .147, z), (x, .694, z), .145, .061, oak[i % len(oak)])
        x = side * .515
        for i, z in enumerate((-.246, -.083, .080, .243)):
            chest.timber((x, .148, z), (x, .700, z), .157, .062, oak[i], face=(1, 0, 0))
        for y, width in ((.152, .105), (.665, .077)):
            chest.timber((-.532, y, side*.351), (.532, y, side*.351), width, .077, frame)
            chest.timber((side*.522, y, -.344), (side*.522, y, .344), width, .073,
                         frame, face=(1, 0, 0))
    # Saw the slot across the middle boards. A bevel and an inward sloped throat
    # leave a visible recess from both the farm camera and the chest close-up.
    def lid_y(z):
        return .785 + .105*z

    edges = (-.588, -.405, -.244, -.081, .081, .244, .405, .588)
    opening_z = (-.137, .052)
    for i, (x0, x1) in enumerate(zip(edges, edges[1:])):
        x = (x0+x1)*.5
        spans = ((-.400, .404),) if i in (0, len(edges)-2) else (
            (-.400, opening_z[0]), (opening_z[1], .404))
        for z0, z1 in spans:
            chest.timber((x, lid_y(z0)-.024, z0), (x, lid_y(z1)-.024, z1),
                         x1-x0-.003, .048, oak[(i+1) % len(oak)], face=(0, 1, 0))

    top = [(-.405, lid_y(opening_z[0])-.009, opening_z[0]),
           (.405, lid_y(opening_z[0])-.009, opening_z[0]),
           (.405, lid_y(opening_z[1])-.009, opening_z[1]),
           (-.405, lid_y(opening_z[1])-.009, opening_z[1])]
    floor = [(-.351, .618, -.108), (.351, .618, -.108), (.351, .618, .019), (-.351, .618, .019)]
    chest.grain(WOOD, (1, 0, 0))
    for i, inward in enumerate(((0, .5, 1), (-1, .5, 0), (0, .5, -1), (1, .5, 0))):
        j = (i+1) % len(top)
        chest.panel((top[i], top[j], floor[j], floor[i]), "665045", inward)
    chest.panel(floor, "44382e", (0, 1, 0))

    # Straps follow the lid slope and turn down over the front edge.
    for x in (-.472, .472):
        chest.timber((x, lid_y(-.409)+.006, -.409), (x, lid_y(.406)+.006, .406),
                     .072, .021, iron, face=(0, 1, 0), material=0)
        chest.timber((x, .679, -.410), (x, .749, -.410), .072, .022, iron, material=0)
        for z in (-.323, .324):
            y = lid_y(z)+.016
            chest.beam((x, y, z), (x, y+.010, z), .015, rivet, .012, n=8)

    # A recessed bail handle on each side gives the chest something to lift by.
    for side in (-1, 1):
        x = side*.559
        for z in (-.149, .149):
            chest.box((x, .443, z), (.026, .095, .075), iron, .010)
            chest.beam((x, .457, z), (side*.581, .457, z), .013, rivet, n=8)
        points = [(x, .440, -.150), (side*.584, .430, -.137),
                  (side*.592, .366, -.101), (side*.594, .344, -.068),
                  (side*.594, .344, .068), (side*.592, .366, .101),
                  (side*.584, .430, .137), (x, .440, .150)]
        for a, b in zip(points, points[1:]):
            chest.beam(a, b, .011, iron, n=7)

    # A low cream nameplate with the farm's sprout mark sits clear of the moving flag.
    plate_x = .125
    chest.grain(WOOD, (1, 0, 0))
    chest.box((plate_x, .421, -.374), (.414, .244, .038), "8c694d", .023)
    chest.grain(PLASTER, (1, 0, 0))
    chest.box((plate_x, .422, -.397), (.378, .204, .019), "edd7a5", .022)
    chest.grain(0)
    mark = "5a7861"
    chest.beam((plate_x, .358, -.410), (plate_x, .437, -.410), .010, mark, n=6)
    for side in (-1, 1):
        chest.beam((plate_x, .414, -.409), (plate_x+side*.070, .459, -.409), .010, mark, .005, n=6)
        chest.ell((plate_x+side*.059, .453, -.410), (.030, .015, .008), mark, 9, 4)
        x = plate_x+side*.155
        chest.beam((x, .421, -.405), (x, .421, -.413), .012, rivet, n=8)

    return chest


def planter():
    box = House("FlowerPlanter")

    def ring(x, z, y):
        cut = .045
        return [Vector((u, y, v)) for u, v in
                ((-x+cut, -z), (x-cut, -z), (x, -z+cut), (x, z-cut),
                 (x-cut, z), (-x+cut, z), (-x, z-cut), (-x, -z+cut))]

    # The clay insert tapers toward its base. The rolled top returns along an
    # inner wall above the soil instead of capping the opening at rim height.
    rings = [ring(x, z, y) for x, z, y in (
        (.376, .211, .073), (.420, .243, .284), (.452, .266, .330),
        (.456, .272, .366), (.440, .255, .383), (.418, .234, .379),
        (.408, .225, .349), (.398, .214, .310))]
    box.grain(CLAY)
    clay = ("af7457", "c68567", "cc8c70", "dfa481", "db9777", "b87b61", "9d694f")
    for step, (low, high) in enumerate(zip(rings, rings[1:])):
        for i in range(len(low)):
            j = (i+1) % len(low)
            outward = Vector((low[i].x+low[j].x, 0, low[i].z+low[j].z))
            if step in (3, 4):
                outward.y = 1
            elif step >= 5:
                outward = -outward
            box.panel((low[i], low[j], high[j], high[i]), clay[step], outward)
    box.panel(rings[0], clay[0], (0, -1, 0))
    soil = ring(.407, .224, .325)
    for i, point in enumerate(soil):
        center = Vector((-.030, .340, .017))
        box.panel((point, soil[(i+1) % len(soil)], center),
                  ("75533c", "795740", "79543d", "815d42")[i % 4], (0, 1, 0))

    # The wooden sled has actual feet, low rails, and wider slats around the insert.
    for x in (-.414, .414):
        for z in (-.227, .227):
            box.timber((x, .013, z), (x, .342, z), .118, .109, "8d6848")
    for side in (-1, 1):
        for y, width, tint in ((.118, .093, "9f7855"), (.234, .103, "b18a62")):
            box.timber((-.464, y, side*.263), (.464, y, side*.263), width, .069, tint)
            box.timber((side*.438, y, -.253), (side*.438, y, .253),
                       width, .073, tint, face=(1, 0, 0))
        box.grain(0)
        for x in (-.387, .387):
            box.beam((x, .236, side*.293), (x, .236, side*.304),
                     .015, "87664c", .013, n=8)

    return box
