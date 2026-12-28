"""Build the original bamboo rod, river floats and fish for the harbor."""
from math import cos, sin, tau
from pathlib import Path
from runpy import run_path

import bpy
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[1]
base = run_path(str(ROOT / "Tools/model_harbor.py"))
Part, unity = base["Part"], base["unity"]

FISH = (
    ("FishReedDace", "7b9264", "bbc77b", "d8d4aa", "b6985c", .94, 1.02),
    ("FishRainfin", "3d6b80", "76b9ad", "bacfd5", "5d78a3", 1.10, 1.16),
    ("FishLanternDace", "855a75", "df936a", "e6c49e", "b66a78", 1.00, 1.22),
)


def ring_beam(part, x, y, z, radius, wire, color, sides=12):
    points = [(x + radius * cos(tau * i / sides), y + radius * sin(tau * i / sides), z)
              for i in range(sides)]
    for a, b in zip(points, points[1:] + points[:1]):
        part.beam(a, b, wire, color, n=5)


def rod():
    part = Part("BambooRod")
    part.beam((0, 0, -.29), (0, .009, .20), .028, "bb9061", .027, 12)
    for z in (-.255, -.19, .153, .188):
        part.beam((0, .006, z), (0, .006, z + .023), .030, "7c654f", n=12)
    joints = ((0, .008, .18), (0, .052, .47), (0, .096, .79),
              (0, .143, 1.06), (0, .210, 1.32))
    radii = (.025, .018, .013, .009, .005)
    for i in range(len(joints) - 1):
        part.beam(joints[i], joints[i + 1], radii[i], ("bcb076", "cec180", "9da46e", "78926a")[i],
                  radii[i + 1], 9)
    # A small brass spool and a dark line frame beneath the handle.
    for x in (-.048, .042):
        part.beam((x, -.065, .056), (x + .013, -.065, .056), .052, "ab825a", n=16)
    part.beam((-.048, -.065, .056), (.052, -.065, .056), .038, "647c77", n=16)
    part.beam((.052, -.065, .056), (.076, -.087, .012), .009, "d3ae70", n=8)
    part.ell((.083, -.090, .011), (.018, .018, .023), "bd765c", 10, 5)
    for _, y, z in joints[1:]:
        ring_beam(part, 0, y - .021, z, .013, .004, "d6b479", 8)
    return part


def bobber():
    part = Part("PorcelainAndCorkFloat")
    part.ell((0, -.024, 0), (.075, .091, .075), "b88959", 16, 8)
    part.ell((0, .039, 0), (.081, .076, .081), "fae8c1", 18, 7)
    part.disk((0, .041, 0), .083, .012, .083, "c76b57", 18)
    part.beam((0, .087, 0), (0, .155, 0), .017, "985246", .013, 9)
    part.ell((0, .149, 0), (.026, .026, .026), "ec7859", 12, 6)
    part.ell((-.011, .161, -.015), (.006, .007, .005), "f8cb91", 8, 4)
    return part


def shore_rest():
    part = Part("WeatheredRodRest")
    for x, z, angle in ((-.11, -.10, -.045), (.11, .065, .055)):
        part.beam((x, -.045, z), (x + angle, .36, z + .015), .053, "9e805c", .043, 7)
        part.beam((x + angle, .337, z + .013), (x + angle, .369, z + .018), .045, "c5a070", .030, 7)
    part.beam((-.23, .12, -.14), (.24, .145, .11), .035, "bea078", n=6)
    # Loop of dyed cord and a pale shell cap catch the eye at the bank.
    for y in (.203, .223, .243):
        part.disk((.143, y, .076), .052, .012, .051, "578983", 13)
    part.ell((.142, .253, .128), (.029, .039, .014), "ddc98f", 10, 5)
    return part


def fish_body(dark, mid, belly, fin, length, height):
    part = Part("PaintedFish")
    # Rounded side profile and a shallow ridge. Each row is crosswise to the fish's length.
    sections = ((-.282, .014, .018), (-.205, .037, .055), (-.103, .059, .089),
                (.002, .071, .106), (.130, .064, .087), (.223, .047, .059), (.277, .012, .022))
    sides = 16
    for z, width, depth in sections:
        for i in range(sides):
            a = tau * i / sides
            part.verts.append(unity((width * cos(a), depth * sin(a) * height, z * length)))
    part.face(reversed(range(sides)), dark)
    for row in range(len(sections) - 1):
        for i in range(sides):
            j = (i + 1) % sides
            y = sin(tau * (i + .5) / sides)
            tint = dark if y > .68 else belly if y < -.42 else mid
            if 1 <= row <= 3 and i in (0, 8):
                tint = belly
            part.face((row * sides + i, row * sides + j, (row + 1) * sides + j, (row + 1) * sides + i),
                      tint, True)
    part.face(range((len(sections) - 1) * sides, len(sections) * sides), mid)

    def leaf(points, color, tip):
        start = len(part.verts)
        part.verts.extend(unity((x, y * height, z * length)) for x, y, z in points)
        for i in range(1, len(points) - 1):
            face = (start, start + i, start + i + 1)
            part.face(face, tip if i == 1 else color, True)
            part.face(reversed(face), tip if i == 1 else color, True)

    leaf(((0, 0, -.245), (0, .079, -.433), (0, .016, -.405), (0, -.051, -.448),
          (0, -.036, -.309)), fin, mid)
    leaf(((0, .080, .086), (0, .153, -.019), (0, .134, -.129), (0, .058, -.151)), fin, mid)
    leaf(((0, -.058, -.033), (0, -.120, -.122), (0, -.057, -.180)), fin, belly)
    for side in (-1, 1):
        leaf(((side * .056, -.017, .131), (side * .108, -.028, .011),
              (side * .103, -.074, -.091), (side * .046, -.042, .022)), fin, mid)
        part.ell((side * .047, .022 * height, .198 * length), (.013, .023, .024), belly, 11, 5)
        part.ell((side * .055, .024 * height, .199 * length), (.009, .014, .014), "282c33", 10, 5)
        part.ell((side * .062, .031 * height, .205 * length), (.003, .005, .005), "faf1df", 7, 4)
    return part


def export():
    scene = bpy.data.scenes.new("Sprout Harbor Fishing Workshop")
    bpy.context.window.scene = scene
    pigment = bpy.data.materials.new("River gear pigment")
    pigment.use_nodes = True
    nodes = pigment.node_tree.nodes
    brush = nodes.new("ShaderNodeVertexColor")
    brush.layer_name = "Pigment"
    surface = next(node for node in nodes if node.type == "BSDF_PRINCIPLED")
    pigment.node_tree.links.new(brush.outputs["Color"], surface.inputs["Base Color"])
    kit = [("FishingRod", rod()), ("FishingFloat", bobber()), ("FishingRest", shore_rest())]
    kit.extend((key, fish_body(*recipe)) for key, *recipe in FISH)
    mirror = Matrix.Diagonal((-1., 1., 1., 1.))
    for i, (name, part) in enumerate(kit):
        root = bpy.data.objects.new("SH_" + name, None)
        scene.collection.objects.link(root)
        model = part.mesh(scene, root, pigment)
        model.data.transform(mirror)
        model.data.flip_normals()
        model.data.update()
        for node in scene.objects:
            node.select_set(node in (root, model))
        bpy.context.view_layer.objects.active = root
        bpy.ops.export_scene.fbx(filepath=str(base["GAME_ART"] / (name + ".fbx")),
                                 use_selection=True, object_types={"MESH", "EMPTY"},
                                 axis_forward="-Z", axis_up="Y", apply_scale_options="FBX_SCALE_ALL",
                                 colors_type="SRGB", prioritize_active_color=True, bake_anim=False)
        root.location.x = i * 1.45
        print(f"SPROUT_FISH_MODEL {name} triangles={sum(len(face) - 2 for face in part.faces)}")
    bpy.data.libraries.write(str(ROOT / "ArtSource/FishingWorkshop.blend"), {scene}, compress=True)


if __name__ == "__main__":
    export()
