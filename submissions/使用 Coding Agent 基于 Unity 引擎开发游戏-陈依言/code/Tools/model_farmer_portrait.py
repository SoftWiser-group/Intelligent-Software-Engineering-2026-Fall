"""Build the game's farmer head and bake its lighting directions in face-local space."""
from math import cos, exp, isfinite, pi, radians, sin, sqrt, tau
import os
from pathlib import Path
from runpy import run_path

from mathutils import Vector

RX, RY, RZ = .314, .291, .258
RECIPE_DIR = Path(__file__).resolve().parent / "PortraitStudy"


def normal_recipe_name():
    name = os.environ.get("SPROUT_FARMER_NORMALS", "Spec").capitalize()
    if name not in ("Native", "Vibe", "Spec"):
        raise ValueError(f"Unknown farmer normal recipe: {name}")
    return name


def smoothstep(a, b, value):
    t = max(0, min(1, (value - a) / (b - a)))
    return t * t * (3 - 2 * t)


def mix(a, b, weight):
    return "".join(f"{round(int(a[i:i+2],16)*(1-weight) + int(b[i:i+2],16)*weight):02x}"
                   for i in (0, 2, 4))


def face_axes(y):
    """Widen the cheeks below the eye line, keeping the forehead under both hats."""
    fullness = exp(-((y + .112) / .136) ** 2)
    return RX * (1 + .075 * fullness), RZ * (1 + .035 * fullness)


def front_depth(x, y):
    rx, rz = face_axes(y)
    return rz * sqrt(max(0, 1 - (x / rx) ** 2 - (y / RY) ** 2))


def skin_color(x, y, z):
    forehead = smoothstep(-.20, .20, y) * .63
    skin = mix("efbd9e", "f8d1b0", forehead)
    cheeks = exp(-((abs(x) - .182) / .085) ** 2 - ((y + .065) / .056) ** 2)
    front = smoothstep(.06, .19, z)
    skin = mix(skin, "dc8c78", .77 * cheeks * front)
    jaw = (1 - smoothstep(-.256, -.16, y)) * .38
    return mix(skin, "e4aa8d", jaw)


def skin_shell(head, unity):
    head.portrait_role = 1
    first = len(head.faces)
    rings, sides = 24, 40
    coords, colors = [], []
    for row in range(1, rings):
        elevation = -pi / 2 + pi * row / rings
        width = cos(elevation)
        y = RY * sin(elevation)
        rx, rz = face_axes(y)
        for i in range(sides):
            angle = tau * (i + .5) / sides
            x, z = rx * width * cos(angle), rz * width * sin(angle)
            coords.append((x, y, z))
            colors.append(skin_color(x, y, z))
    coords.extend(((0, -RY, 0), (0, RY, 0)))
    colors.extend((skin_color(0, -RY, 0), skin_color(0, RY, 0)))
    offset = len(head.verts)
    head.verts.extend(unity(position) for position in coords)

    def surface(indices):
        indices = tuple(indices)
        head.face((offset + i for i in indices), tuple(colors[i] for i in indices), True)

    low_pole, high_pole = len(coords) - 2, len(coords) - 1
    final_row = (rings - 2) * sides
    for i in range(sides):
        j = (i + 1) % sides
        surface((low_pole, i, j))
        for row in range(rings - 2):
            low = row * sides
            next_row = low + sides
            surface((low + i, next_row + i, next_row + j, low + j))
        surface((final_row + i, high_pole, final_row + j))
    head.skin_faces = range(first, len(head.faces))


def front_patch(head, unity, cx, cy, rx, ry, depth, color_at, sides=24, slant=0, almond=0):
    """An eye or a small pigment mark that follows the face surface."""
    centre = len(head.verts)
    head.verts.append(unity((cx, cy, front_depth(cx, cy) + depth)))
    middle = color_at(0, 0, 0)
    for i in range(sides):
        angle = tau * i / sides
        dx = cos(angle)
        dy = sin(angle) * (1 - almond * abs(dx)) + slant * dx
        x, y = cx + rx * dx, cy + ry * dy
        head.verts.append(unity((x, y, front_depth(x, y) + depth * .93)))
    for i in range(sides):
        a, b = tau * i / sides, tau * ((i + 1) % sides) / sides
        edge_a, edge_b = color_at(1, cos(a), sin(a)), color_at(1, cos(b), sin(b))
        head.face((centre, centre + i + 1, centre + (i + 1) % sides + 1), (middle, edge_a, edge_b), True)


def flat_color(tint):
    return lambda _radial, _dx, _dy: tint


def stroke(head, unity, points, width, depth, tint):
    """Lay a tapered line of pigment along the face instead of raising a round tube."""
    start = len(head.verts)
    count = len(points) - 1
    for i, (x, y) in enumerate(points):
        taper = (.27 + .73 * sin(pi * i / count) ** .68) * width
        for cross in (-taper, taper):
            head.verts.append(unity((x, y + cross, front_depth(x, y + cross) + depth)))
    for i in range(count):
        index = start + i * 2
        head.face((index, index + 2, index + 3, index + 1), tint, True)


def eye(head, unity, side):
    x, y = side * .120, .005
    rx, ry = .050, .052
    almond, tilt = .12, side * .062
    head.portrait_role = 0
    front_patch(head, unity, x, y, rx, ry, .006,
                lambda r, dx, dy: mix("fff0d8", "ead1bc", smoothstep(.0, 1., dy) * .30),
                slant=tilt, almond=almond)
    lid = []
    for i in range(17):
        t = -.96 + 1.92 * i / 16
        arch = sqrt(1 - t * t) * (1 - almond * abs(t))
        lid.append((x + rx * t, y + ry * (arch + tilt * t)))
    stroke(head, unity, lid, .0039, .0089, "63443c")

    # The vertical umber eye reads clearly at game distance; the cream edge is narrow.
    x -= side * .0025
    front_patch(head, unity, x, y + .0005, .036, .0465, .0098,
                lambda r, dx, dy: mix("a9714f", "563a34", .31 * r + .65 * smoothstep(-.52, .89, dy)))
    front_patch(head, unity, x, y + .002, .0239, .0338, .0129, flat_color("332b2c"))
    front_patch(head, unity, x - .0104, y + .0185, .0090, .0103, .0166, flat_color("fff4dc"), 12)
    front_patch(head, unity, x + .012, y - .014, .0037, .0041, .0163, flat_color("edcdb4"), 9)
    brow = [(side * .123 + .035 * t, .084 + .0088 * (1 - t * t) + .0035 * t * side)
            for t in (-1., -.75, -.5, -.25, 0., .25, .5, .75, 1.)]
    stroke(head, unity, brow, .0050, .0046, "82594b")


def hair_locks(head, unity):
    head.portrait_role = 2
    # Larger overlapping sweeps produce one side part with room above the eyes.
    locks = (
        (-60, -.061, .093, -.009), (-36, .060, .139, .048), (-11, .087, .143, .049),
        (16, .104, .139, .035), (42, .061, .113, .016),
        (62, -.077, .091, .006), (84, -.118, .092, -.013), (-82, -.124, .086, .019),
        (107, -.110, .103, -.020), (131, -.117, .105, -.022), (157, -.109, .105, .025),
        (-173, -.133, .102, -.016), (-145, -.112, .108, .026), (-113, -.116, .106, -.019),
    )
    profile = ((0., .87, .008), (.21, 1., .016), (.39, 1., .019),
               (.59, .96, .019), (.76, .81, .014), (.91, .56, .008), (1., .20, .004))
    sides = 8
    for lock, (degrees, tip, width, sweep) in enumerate(locks):
        angle = radians(degrees)
        outward = Vector((sin(angle), 0, cos(angle)))
        across = Vector((cos(angle), 0, -sin(angle)))
        start = len(head.verts)
        color = []
        for along, breadth, rise in profile:
            y = .197 + (tip - .197) * along + .005 * cos(lock * 1.3) * (1 - along)
            contour = sqrt(max(.25, 1 - (y / .31) ** 2))
            rx, rz = face_axes(y)
            spine = Vector(((rx + .004) * outward.x * contour, y, (rz + .003) * outward.z * contour))
            spine += outward * (rise + .008) + across * (sweep * along ** 1.68)
            for k in range(sides):
                t = tau * k / sides
                cross = .55 * width * breadth * cos(t)
                rounded_ridge = .011 * breadth * sin(t)
                head.verts.append(unity(spine + across * cross + outward * rounded_ridge))
                crest = max(0., sin(t))
                strand = exp(-((cos(t) - .27 * sin(along * 3.1 + .3 * lock)) / .53) ** 2)
                gain = crest * (.57 + .13 * sin(pi * along) + .12 * strand * breadth)
                color.append(mix("543b35", "92705a", gain))
        for row in range(len(profile) - 1):
            for k in range(sides):
                j = (k + 1) % sides
                a, b = row * sides, (row + 1) * sides
                face = (a + k, a + j, b + j, b + k)
                # The outline is closed on both sides of each sculpted lock.
                head.face((start + i for i in face), tuple(color[i] for i in face), True)
        last = (len(profile) - 1) * sides
        head.face(reversed(range(start, start + sides)), "634639", True)
        head.face(range(start + last, start + last + sides), "634639", True)


def sculpt(head, unity):
    skin_shell(head, unity)
    head.portrait_role = 2
    head.ell((0, .115, -.036), (.322, .202, .259), "694d42", 28, 12)
    for side in (-1, 1):
        head.portrait_role = 1
        head.ell((side * .319, -.017, -.005), (.049, .064, .041), "eab397", 16, 9)
        head.ell((side * .338, -.020, .024), (.024, .037, .012), "df9a84", 14, 7)
        eye(head, unity, side)
        for x, y, rx in ((.161, -.061, .0049), (.179, -.068, .0040), (.198, -.057, .0037)):
            front_patch(head, unity, side * x, y, rx, rx * .76, .0032, flat_color("c58771"), 9)
    head.portrait_role = 1
    nose_y = -.043
    head.ell((0, nose_y, front_depth(0, nose_y) - .0075), (.031, .022, .026), "e5a386", 16, 9)
    head.portrait_role = 0
    smile = [(t * .052, -.101 - .016 * (1 - t * t))
             for t in ((i - 6) / 6 for i in range(13))]
    stroke(head, unity, smile, .0062, .0054, "80504a")
    hair_locks(head, unity)


def bake_normals(mesh, skin_faces, name, mirrored):
    if name == "Native":
        return
    mesh.update()
    recipe = run_path(str(RECIPE_DIR / (name + ".py")))["shape_normal"]
    sign = -1 if mirrored else 1
    custom = [(0., 0., 0.)] * len(mesh.loops)
    minimum = 1.
    for index in skin_faces:
        for corner in mesh.polygons[index].loop_indices:
            vertex = mesh.vertices[mesh.loops[corner].vertex_index].co
            original = mesh.corner_normals[corner].vector
            local = (sign * vertex.x, vertex.z, -vertex.y)
            native = (sign * original.x, original.z, -original.y)
            x, y, z = recipe(local, native)
            result = Vector((sign * x, -z, y))
            if not all(isfinite(c) for c in result) or result.length_squared < .00000001:
                raise ValueError(f"{name} produced an invalid normal at {local}")
            result.normalize()
            alignment = original.dot(result)
            if alignment < 0:
                raise ValueError(f"{name} reversed a surface normal at {local}")
            minimum = min(minimum, alignment)
            custom[corner] = result
    mesh.normals_split_custom_set(custom)
    mesh.update()
    print(f"SPROUT_FACE_NORMALS method={name} min_alignment={minimum:.6f} faces={len(skin_faces)}")
