"""Build the hen, timber pasture, nest egg and custard bowl in Unity metres."""
from math import cos, pi, sin, tau
from pathlib import Path
from runpy import run_path

import bpy
from mathutils import Matrix, Vector

PROJECT = Path(__file__).resolve().parents[1]
ART = PROJECT / "Assets/_Game/Resources/HarborArt"
workshop = run_path(str(PROJECT / "Tools/model_cottage_detail.py"))
House, Part, unity = (workshop[name] for name in ("House", "Part", "unity"))
WOOD, CLAY = (workshop[name] for name in ("WOOD", "CLAY"))


def pasture():
    coop = House("CoopWood")
    timber = ("aa7951", "b78557", "a47350", "b98d62")
    amber = ("bd795a", "c58464", "af6c52")
    # Slatted walls with a recessed door and a sheltered feed trough at the porch.
    for index, x in enumerate((-.72, -.44)):
        for z in (.24, 1.07):
            coop.timber((x, .03, z), (x, .46, z), .13, .13, timber[index])
    for x in (-1.33, -.12):
        for z in (.19, 1.04):
            coop.timber((x, .03, z), (x, 1.13, z), .11, .11, "896044")
    coop.grain(WOOD, (1, 0, 0))
    coop.box((-.73, .34, .63), (1.36, .11, 1.05), "9c7353", .023)
    for index in range(8):
        x = -1.32 + index * .17
        coop.timber((x, .39, 1.06), (x, 1.12, 1.06), .165, .053, timber[index % 4])
        if index < 2 or index > 5:
            coop.timber((x, .39, .14), (x, 1.12, .14), .165, .053, timber[(index + 1) % 4])
        else:
            coop.timber((x, 1.114, .14), (x, 1.29, .14), .165, .053, timber[index % 4])
    for side in (-1, 1):
        x = -.73 + side * .66
        for index in range(6):
            z = .24 + index * .145
            coop.timber((x, .39, z), (x, 1.12, z), .136, .048, timber[(index + 2) % 4], face=(1, 0, 0))
    coop.grain(0)
    coop.box((-.73, .744, 1.006), (.65, .72, .035), "493829", .006)
    for row in range(8):
        z0 = -.40 + row * .072
        y0 = .046 + row * .041
        coop.grain(WOOD, (1, 0, 0))
        coop.box((-.73, y0, z0), (.57, .077, .104), timber[row % 4], .013)
    for x in (-1.07, -.39):
        coop.timber((x, .39, .10), (x, 1.14, .10), .079, .053, "dfbf90")
    coop.timber((-1.06, 1.14, .10), (-.40, 1.14, .10), .097, .052, "dfbf90")

    for side in (-1, 1):
        ridge, slope, eave = 1.509, .48, .876
        deck = (-.73, ridge - .046, .564)
        verge = (-.73 + side * eave, ridge - slope * eave - .046, .564)
        coop.timber(deck, verge, 1.346, .042, "80604b", face=(0, 1, 0))
        for row in range(5):
            start = row * .168
            end = start + .204
            for tile in range(5):
                z = .02 + tile * .272
                # A lapped course rests on the next. Its leading edge lifts above the
                # following tile, so the two exposed faces never share a depth plane.
                a = (-.73 + side * start, ridge - slope * start + .001, z)
                b = (-.73 + side * end, ridge - slope * end + .017, z)
                coop.timber(a, b, .269, .070, amber[(row + tile) % 3], face=(0, 1, 0), material=CLAY)
        coop.timber((-.73, 1.48, .012), (-.73 + side * .90, 1.052, .012), .090, .071, "7e5042")
    coop.timber((-.73, 1.53, -.147), (-.73, 1.53, 1.26),
                .147, .092, "ae715a", face=(0, 1, 0), material=CLAY)
    # Small feed lean-to. The opening lets the rainy-day feeding pose read in silhouette.
    coop.timber((.56, .02, .56), (.56, .87, .56), .071, .078, "997454")
    coop.timber((.56, .02, .05), (.56, .87, .05), .072, .078, "997454")
    for z in (.02, .29, .56):
        coop.timber((-.10, 1.05, z), (.64, .82, z), .292, .060,
                    "a97056", face=(0, 1, 0), material=CLAY)
    coop.grain(WOOD, (0, 0, 1))
    coop.box((.37, .082, .28), (.23, .108, .41), "886b4e", .021)
    for x in (.25, .49):
        coop.box((x, .16, .28), (.048, .110, .43), "ae875c", .016)
    for z in (.067, .49):
        coop.box((.37, .16, z), (.24, .108, .048), "ba9368", .015)
    # Rounded posts and rails are aligned to the outdoor pen's collision footprint.
    corners = ((-1.57, -1.08), (1.57, -1.08), (1.57, 1.15), (-1.57, 1.15))
    for index, (x0, z0) in enumerate(corners):
        x1, z1 = corners[(index + 1) % len(corners)]
        for step in range(3):
            f = step / 3
            x, z = x0 + (x1 - x0) * f, z0 + (z1 - z0) * f
            coop.grain(WOOD, (0, 1, 0))
            coop.box((x, .26, z), (.121, .52, .121), timber[(index + step) % 4], .027)
        for y in (.208, .355):
            axis = (0, 0, 1) if x0 != x1 else (1, 0, 0)
            coop.timber((x0, y, z0), (x1, y+.006, z1), .087, .055, "bc936e", face=axis)
    # Shallow egg tray on the path-facing post. The rim is low enough for eggs to
    # read in the field camera. The mesh pivot is the datum for the three slots.
    nest = House("CoopNest")
    nest.pivot = (1.41, .60, -.65)
    nest.grain(WOOD, (0, 0, 1))
    nest.box((-.12, -.235, -.20), (.11, .37, .13), "927058", .026)
    nest.box((-.12, -.235, .20), (.11, .37, .13), "927058", .026)
    nest.box((0, -.063, 0), (.48, .097, .60), "bd936c", .024)
    for x in (-.216, .216):
        nest.box((x, -.003, 0), (.057, .084, .603), "d3a77d", .021)
    nest.grain(WOOD, (1, 0, 0))
    for z in (-.276, .276):
        nest.box((0, -.007, z), (.41, .076, .063), "c79b72", .020)
    nest.grain(0)
    nest.disk((0, -.001, 0), .195, .025, .244, "99714b", 24)
    for i in range(32):
        a = 2*pi*i/32
        p = (.134*cos(a), .015 + .009*sin(i*2), .175*sin(a))
        q = (.190*cos(a+.54), .023, .231*sin(a+.54))
        nest.beam(p, q, .014, ("c79858", "d7ad6a", "ead097")[i % 3], .007, n=5)
    # A painted egg emblem marks the collection side.
    nest.ell((.250, -.018, 0), (.008, .039, .029), "f0ddac", 14, 8)
    for index, (x, z, width, length) in enumerate(((.65, -.52, .36, .22), (1.02, -.18, .26, .28),
                                                   (.94, .22, .26, .23))):
        coop.disk((x, .004, z), width, .006, length, ("9eab6b", "9ca869", "a3ad71")[index], 18)
        for blade in range(6):
            a = blade * tau / 6 + index
            x0 = x + width * .7 * cos(a)
            z0 = z + length * .72 * sin(a)
            y0 = .006
            lean = Vector((cos(a), 0, sin(a)))
            tip = Vector((x0, y0 + .05 + (blade % 3) * .012, z0)) + lean * .039
            feather(coop, Vector((x0, y0, z0)), tip, Vector((0, 1, 0)), .017, .003,
                    ("909d60", "a1b36e", "b6c485")[blade % 3])
    grain = Part("CoopGrain")
    for i in range(12):
        grain.ell((.30+(i % 3)*.056, .152, .12+(i // 3)*.082),
                  (.036, .021, .043), ("d2a767", "b78750", "e4c78b")[i % 3], 8, 4)
    return (coop, grain, nest)


class Plumage(Part):
    """Tint the underside in the authored vertex colors, including the folds."""

    def mesh(self, scene, parent, material):
        obj = super().mesh(scene, parent, material)
        mesh = obj.data
        pigment = mesh.color_attributes["Pigment"]
        for corner in mesh.loops:
            y = mesh.vertices[corner.vertex_index].co.z + self.pivot[1]
            weight = min(1., max(0., (y - .14) / .43))
            r, g, b, alpha = pigment.data[corner.index].color_srgb
            shade = 1 - weight
            pigment.data[corner.index].color_srgb = (r * (1 - .086 * shade),
                g * (1 - .132 * shade), b * (1 - .136 * shade), alpha)
        return obj


def feather(part, root, tip, bend, width, thickness, color):
    """A rounded feather with a curved ridge, wide shoulder and tapered point."""
    root, tip, bend = Vector(root), Vector(tip), Vector(bend)
    direction = (tip - root).normalized()
    normal = (bend - direction * bend.dot(direction)).normalized()
    lateral = direction.cross(normal)
    shape = ((0., .45), (.23, .93), (.48, 1.), (.73, .78), (.91, .44), (1., .04))
    rings, sides = [], 8
    for u, breadth in shape:
        center = root.lerp(tip, u) + normal * (sin(pi * u) * thickness)
        ring = []
        for side in range(sides):
            angle = side * tau / sides
            point = center + lateral * (cos(angle) * width * breadth)
            point += normal * (sin(angle) * thickness * breadth)
            ring.append(len(part.verts))
            part.verts.append(unity(point))
        rings.append(ring)
    part.face(rings[0], color, True)
    for rear, front in zip(rings, rings[1:]):
        for i in range(sides):
            j = (i + 1) % sides
            part.face((rear[j], rear[i], front[i], front[j]), color, True)
    part.face(reversed(rings[-1]), color, True)


def hen():
    body = Plumage("HenBody")
    circle = [(cos(i * tau / 32), sin(i * tau / 32)) for i in range(32)]
    shape = ((0,.079,.05,.025,.045), (0,.095,.046,.117,.146), (0,.126,.040,.171,.222),
             (0,.174,.037,.211,.274), (0,.235,.027,.232,.307), (0,.304,.020,.239,.317),
             (0,.368,.007,.223,.297), (0,.433,-.028,.195,.253), (0,.479,-.072,.154,.202),
             (0,.521,-.113,.112,.151), (0,.550,-.155,.050,.084), (0,.554,-.166,.01,.02))
    body.profile(circle, shape, "faf0dc", True)

    wings = []
    for side, name in ((-1, "HenLeftWing"), (1, "HenRightWing")):
        wing = Plumage(name, (side * .160, .388, -.12))
        wing.ell((side *.043, -.048, .150), (.084,.115,.181), "f2e1c6", 22, 12)
        for i, color in enumerate(("e8d2af", "eddbc0", "f1e0c5", "f7e8cf")):
            feather(wing, (side * (.045 + .012 * i), -.084 + .035 * i, .068 + .019 * i),
                    (side * (.037 + .013 * i), -.138 + .037 * i, .290 + .016 * i),
                    (side, .33, 0), .042, .017, color)
        wings.append(wing)

    tail = Plumage("HenTail", (0, .335, .226))
    for i, x in enumerate((-.14,-.07,0,.075,.143)):
        feather(tail, (x*.36, -.006, -.015), (x, .171 + .07*(1-abs(x)*5), .23 + .024*(2-abs(i-2))),
                (0,.80,-.60), .053, .023, ("ecd9b9","f2e4cb","fbefda","f5e5c8","ebd9ba")[i])

    head = Part("HenHead", (0, .432, -.163))
    head.ell((0,.128,-.057), (.159,.168,.157), "fbf0d6", 24, 12)
    head.ell((0,.068,-.132), (.118,.080,.108), "f7e8c9", 18, 9)
    for i, (y, z) in enumerate(((.259,.015),(.293,-.049),(.268,-.101))):
        head.ell((0,y,z), (.058,.072,.046), ("b64840","c65749","bb493e")[i], 16, 8)
    head.beam((0,.108,-.184), (0,.084,-.268), .058, "e8ac60", .014, n=10)
    head.beam((0,.066,-.184), (0,.075,-.255), .041, "cc8944", .012, n=10)
    for side in (-1, 1):
        head.ell((side*.040,.044,-.177), (.048,.067,.040), "ba5146", 14, 8)
        head.ell((side*.132,.138,-.120), (.029,.047,.037), "463a38", 14, 10)
        head.ell((side*.153,.156,-.140), (.012,.014,.014), "fff5e5", 10, 6)
        head.ell((side*.137,.079,-.133), (.018,.031,.040), "e4ad95", 12, 6)
    feet = []
    for x, name in ((-.106, "HenLeftFoot"), (.106, "HenRightFoot")):
        foot = Part(name, (x,.138,.012))
        foot.beam((0,.034,0), (0,-.100,-.010), .035, "cc914d", .027, n=10)
        for toe in (-1, 0, 1):
            foot.beam((0,-.096,0), (.047*toe,-.110,-.100+.023*abs(toe)),
                      .021, "dfab61", .012, n=8)
        feet.append(foot)
    return (body, head, *feet, *wings, tail)


def egg():
    shell = Part("EggShell")
    circle = [(cos(i*2*pi/24), sin(i*2*pi/24)) for i in range(24)]
    levels = [(0,.009,0,.010,.009), (0,.023,0,.057,.055), (0,.068,0,.077,.074),
              (0,.109,0,.072,.069), (0,.144,0,.049,.047), (0,.157,0,.012,.011)]
    shell.profile(circle, levels, "f3dfbb", True)
    return (shell,)


def egg_bowl():
    bowl = Part("CustardDish")
    circle = [(cos(i*2*pi/24), sin(i*2*pi/24)) for i in range(24)]
    bowl.profile(circle, [(0,.018,0,.144,.144),(0,.039,0,.183,.183),
                          (0,.135,0,.229,.229),(0,.155,0,.218,.218)], "547e7c", True)
    bowl.disk((0,.145,0), .228,.021,.228, "f7e8d2", 30)
    bowl.disk((0,.158,0), .197,.016,.197, "ebbd68", 30)
    for x, z in ((-.067,-.012),(.028,.051),(.057,-.066)):
        bowl.box((x,.177,z), (.045,.023,.050), "fbecbd", .010)
        bowl.beam((x-.02,.185,z), (x+.025,.184,z+.010), .009, "608451", n=5)
    return (bowl,)


def build(only=None):
    scene = bpy.data.scenes.new("Sprout Harbor Chicken Yard")
    window = bpy.context.window
    previous = window.scene
    pigment = bpy.data.materials.new("Sprout Harbor pasture pigments")
    try:
        window.scene = scene
        pigment.use_nodes = True
        nodes = pigment.node_tree.nodes
        shader = next(node for node in nodes if node.type == "BSDF_PRINCIPLED")
        paint = nodes.new("ShaderNodeVertexColor")
        paint.layer_name = "Pigment"
        pigment.node_tree.links.new(paint.outputs["Color"], shader.inputs["Base Color"])
        shader.inputs["Roughness"].default_value = .72
        for label, pieces, preview in (("RanchCoop", pasture(), (0,0,0)), ("RanchHen", hen(), (3.5,0,0)),
                                        ("RanchEgg", egg(), (4.2,0,0)), ("SteamedEggBowl", egg_bowl(), (4.8,0,0))):
            parent = bpy.data.objects.new(label + "Root", None)
            scene.collection.objects.link(parent)
            reflection = Matrix.Diagonal((-1., 1., 1., 1.))
            for part in pieces:
                obj = part.mesh(scene, parent, pigment)
                obj.data.transform(reflection)
                obj.data.flip_normals()
                obj.data.update()
                obj.location.x *= -1
                if part.name == "HenHead":
                    beak = bpy.data.objects.new("HenBeakTip", None)
                    scene.collection.objects.link(beak)
                    beak.parent = obj
                    beak.location = reflection @ Vector(unity((0, .084, -.268)))
            bpy.ops.object.select_all(action="DESELECT")
            parent.select_set(True)
            for obj in parent.children_recursive:
                obj.select_set(True)
            if only is None or label in only:
                bpy.ops.export_scene.fbx(filepath=str(ART / (label + ".fbx")), use_selection=True,
                                         object_types={"MESH", "EMPTY"}, axis_forward="-Z", axis_up="Y",
                                         apply_scale_options="FBX_SCALE_ALL", colors_type="SRGB", bake_anim=False,
                                         prioritize_active_color=True, add_leaf_bones=False)
            parent.location = preview
            triangles = sum(len(face) - 2 for part in pieces for face in part.faces)
            print(f"{label} parts={len(pieces)} triangles={triangles}")
        bpy.data.libraries.write(str(PROJECT / "ArtSource/ChickenYard.blend"), {scene}, compress=True)
    finally:
        window.scene = previous
        for obj in list(scene.objects):
            mesh = obj.data
            bpy.data.objects.remove(obj, do_unlink=True)
            if isinstance(mesh, bpy.types.Mesh):
                bpy.data.meshes.remove(mesh)
        bpy.data.scenes.remove(scene)
        bpy.data.materials.remove(pigment)


if __name__ == "__main__":
    build()
