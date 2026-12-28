"""Author two pieces of courtyard furniture with the harbor's brush UVs and pigments."""
from math import cos, pi, sin
from pathlib import Path
from runpy import run_path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
workshop = run_path(str(ROOT / "Tools/model_cottage_detail.py"))
House, mirror_for_unity = workshop["House"], workshop["mirror_for_unity"]


def bench():
    piece = House("Joinery")
    oak = ("c99a68", "c28b5b", "d1a271", "b87f53")
    sage = ("617a6d", "738978")
    bronze = "bb9869"
    for side in (-1, 1):
        x = .478 * side
        # Back legs follow the rake of the backrest. The lower rail ends in shaped feet.
        piece.timber((x, .02, -.196), (x, .404, -.157), .108, .100, sage[0])
        piece.timber((x, .017, .247), (x, .839, .215), .105, .106, sage[0])
        piece.timber((x, .307, -.24), (x, .343, .267), .11, .094, sage[1], face=(0, 1, 0))
        piece.timber((x, .043, -.232), (x, .049, .275), .10, .074, sage[0], face=(0, 1, 0))
        piece.timber((x, .407, -.155), (x, .561, -.117), .07, .070, sage[1])
        piece.timber((x, .578, -.213), (x, .609, .225), .111, .070, oak[2], face=(0, 1, 0))
    piece.timber((-.498, .195, .187), (.498, .195, .187), .085, .084, sage[0])
    for i, z in enumerate((-.197, -.078, .042, .162)):
        piece.timber((-.609, .403, z), (.609, .403, z), .108, .060, oak[i], face=(0, 1, 0))
    for i, y in enumerate((.548, .659, .770)):
        piece.timber((-.597, y, .188+i*.012), (.597, y, .188+i*.012), .096, .056, oak[i])
        piece.grain(0)
        for x in (-.48, .48):
            piece.beam((x, y, .149+i*.012), (x, y, .160+i*.012), .016, bronze, n=8)

    # The center of the backrest has a small carved brass leaf. It catches the sun
    # when players rotate the bench and shares the painted hardware material.
    points = [(-.112, .771, .154), (0, .792, .154),
              (.115, .771, .154), (0, .750, .153)]
    piece.panel(points, bronze, (0, 0, -1))
    piece.ell((0, .771, .151), (.022, .021, .007), bronze, 8, 4)
    return piece


METAL, TRIM, GLASS = "526964", "bb9869", "edc481"
HEX = [(cos((i+.5)*pi/3), sin((i+.5)*pi/3)) for i in range(6)]


def course(part, profile, colors, glass=False):
    rings = [[Vector((x*r, y, z*r)) for x, z in HEX] for y, r in profile]
    island = {}
    part.panel(rings[0], colors[0], (0, -1, 0), island)
    for row, (a, b) in enumerate(zip(rings, rings[1:])):
        for i in range(len(a)):
            j = (i + 1) % len(a)
            tint = colors[(row + (i % 2)) % len(colors)]
            part.panel((a[i], a[j], b[j], b[i]), tint, (a[i].x+a[j].x, 0, a[i].z+a[j].z), island)
            if glass:
                part.glazed_faces.add(len(part.faces) - 1)
    part.panel(rings[-1], colors[-1], (0, 1, 0), island)


def lantern():
    piece = House("EnamelAndGlass")
    piece.grain(3)
    course(piece, [(0, .168), (.040, .181), (.097, .165), (.133, .127)],
           ("a19989", "b6ad9b", "bdb39f"))
    piece.grain(0)
    course(piece, [(.130, .102), (.165, .123), (.212, .091), (.410, .065),
                   (.530, .073), (.559, .113)], (METAL,))
    course(piece, [(.548, .114), (.560, .149), (.584, .153), (.597, .135)], (METAL, TRIM))
    course(piece, [(.591, .121), (.643, .133), (.758, .115), (.782, .100)], (GLASS,), glass=True)
    for x, z in HEX:
        piece.beam((x*.130, .580, z*.130), (x*.112, .785, z*.112), .012, METAL, n=7)
    course(piece, [(.777, .110), (.790, .151), (.812, .157), (.875, .077), (.883, .046)],
           (METAL, TRIM, METAL))
    handle = [(-.037, .879, 0), (-.041, .917, 0), (-.023, .943, 0),
              (0, .951, 0), (.023, .943, 0), (.041, .917, 0), (.037, .879, 0)]
    for a, b in zip(handle, handle[1:]):
        piece.beam(a, b, .009, TRIM, n=7)
    return piece


def build():
    scene = bpy.data.scenes.new("Courtyard Workshop")
    bpy.context.window.scene = scene
    material = bpy.data.materials.new("Harbor Furniture Pigment")
    material.use_nodes = True
    color = material.node_tree.nodes.new("ShaderNodeVertexColor")
    color.layer_name = "Pigment"
    surface = next(node for node in material.node_tree.nodes if node.type == "BSDF_PRINCIPLED")
    material.node_tree.links.new(color.outputs["Color"], surface.inputs["Base Color"])

    furniture = []
    for index, (key, piece) in enumerate((("GardenBench", bench()), ("GardenLantern", lantern()))):
        root = bpy.data.objects.new(key, None)
        scene.collection.objects.link(root)
        mesh = piece.mesh(scene, root, material)
        root.location.x = index * 1.55
        furniture.append((root, mesh))

    bpy.data.libraries.write(str(ROOT / "ArtSource/CourtyardFurniture.blend"), {scene}, compress=True)
    for root, mesh in furniture:
        root.location.x = 0
        mirror_for_unity(mesh.data)
        bpy.ops.object.select_all(action="DESELECT")
        for node in (root, mesh):
            node.select_set(True)
        bpy.context.view_layer.objects.active = root
        bpy.ops.export_scene.fbx(
            filepath=str(ROOT / "Assets/_Game/Resources/HarborArt" / (root.name + ".fbx")),
            use_selection=True, object_types={"EMPTY", "MESH"}, axis_forward="-Z", axis_up="Y",
            apply_scale_options="FBX_SCALE_ALL", colors_type="SRGB",
            prioritize_active_color=True, bake_anim=False,
        )
        mesh.data.calc_loop_triangles()
        print(f"SPROUT_GARDEN_MESH {root.name} triangles={len(mesh.data.loop_triangles)}")


if __name__ == "__main__":
    build()
