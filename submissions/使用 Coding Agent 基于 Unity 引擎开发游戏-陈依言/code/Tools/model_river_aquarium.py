"""Build a small timber and brass aquarium module in Unity metres."""
from math import cos, pi, sin
from pathlib import Path
from runpy import run_path

import bpy
from mathutils import Matrix, Vector

PROJECT = Path(__file__).resolve().parents[1]
shared = run_path(str(PROJECT / "Tools/model_cottage_detail.py"))
House, Part, unity = (shared[key] for key in ("House", "Part", "unity"))
WOOD = shared["WOOD"]


def cabinet():
    case = House("AquariumCabinet")
    case.grain(WOOD, (1, 0, 0))
    case.box((0, .061, 0), (1.026, .108, .786), "c29b72", .028)
    case.box((0, .227, .021), (.981, .245, .685), "a47a57", .036)
    case.box((0, .379, -.008), (1.037, .077, .790), "ccaa7d", .023)
    case.box((0, .442, 0), (1.005, .062, .744), "8d7258", .018)
    for side in (-1, 1):
        case.timber((side*.402, .025, -.333), (side*.402, .342, -.333), .084, .079, "835c43", material=WOOD)
    case.grain(WOOD, (1, 0, 0))
    case.box((0, .226, -.345), (.744, .143, .054), "bb8f65", .027)
    case.grain(0)
    case.box((0, .222, -.379), (.446, .106, .019), "dac9a5", .013)
    case.box((0, .220, -.392), (.378, .067, .010), "436976", .010)
    # A fish-shaped brass inlay, legible on the cabinet front at play distance.
    for x in (-.144, .144):
        case.ell((x, .220, -.400), (.011, .011, .010), "d4bc83", 8, 4)
    case.ell((.015, .220, -.401), (.065, .023, .009), "d6bf89", 16, 6)
    case.beam((-.031, .219, -.404), (-.080, .240, -.404), .008, "d6bf89", .004, n=5)
    case.beam((-.031, .219, -.404), (-.080, .199, -.404), .008, "d6bf89", .004, n=5)
    case.ell((.054, .224, -.412), (.008, .008, .003), "435456", 8, 4)

    for x in (-.479, .479):
        for z in (-.352, .343):
            case.timber((x, .453, z), (x, 1.204, z), .037, .039, "bd995f", material=0)
            case.grain(0)
            for y in (.483, 1.178):
                case.box((x,y,z), (.069,.046,.064), "dfbd79", .009)
    for y in (.473, 1.203):
        for z in (-.357, .349):
            case.timber((-.50,y,z), (.50,y,z), .037, .044, "bb955b", face=(0,1,0), material=0)
        for x in (-.486, .486):
            case.timber((x,y,-.334), (x,y,.338), .037, .044, "ccb17a", face=(0,1,0), material=0)
    for x in (-.361, .361):
        case.grain(0)
        case.box((x, .104, -.387), (.070,.076,.031), "78817a", .013)
    return case


def riverbed():
    bed = Part("AquariumHabitat")
    bed.box((0, .482, .008), (.953, .050, .674), "cead76", .019)
    # Opaque backing painted upward from shaded riverbed to sunlit water.
    bands = ((.498, "305668"), (.662, "416b79"), (.846, "578491"),
             (1.012, "7e9d9d"), (1.178, "a5b3a3"))
    for (y0, c0), (y1, c1) in zip(bands, bands[1:]):
        index = len(bed.verts)
        bed.verts.extend(unity(p) for p in ((-.475,y0,.337), (-.475,y1,.337),
                                           (.475,y1,.337), (.475,y0,.337)))
        # The glass looks into the painted side of this panel.
        bed.face((index,index+1,index+2,index+3), c0)
        bed.face((index+3,index+2,index+1,index), c0)
    swatches = ("808889", "a69883", "cec0a3", "9b8f7a", "b9aa93")
    for i, (x, z) in enumerate(((-.36, -.02), (-.30, .08), (-.35, .20), (.29,-.17),
                                (.36,-.10), (.33,.171), (-.14,.20), (.24,.10), (.05,-.18))):
        height = .025 + .008*(i % 3)
        bed.ell((x,.502+height*.58,z), (.050+.012*(i % 4),height,.042+.007*(i % 2)),
                swatches[i % len(swatches)], 10, 5)
    for group, (x, z, height) in enumerate(((-.379,.240,.286),(.334,.246,.222),(.394,.186,.178))):
        for leaf in range(4):
            phase = group*.93 + leaf*1.63
            root = Vector((x + .014*cos(phase), .506, z + .017*sin(phase)))
            tip = root + Vector((.05*cos(phase), height*(.64+.13*leaf), .052*sin(phase)))
            center = root.lerp(tip,.58) + Vector((.028*cos(phase), .009, .026*sin(phase)))
            side = (tip-root).cross(Vector((.3,.4,1))).normalized() * .015
            i = len(bed.verts)
            bed.verts.extend(unity(p) for p in (root,center-side,center,center+side,tip))
            palette = ("6d886c","809979","95a883")
            bed.face((i,i+1,i+2),palette[group],True)
            bed.face((i,i+2,i+3),palette[(group+1)%3],True)
            bed.face((i+1,i+4,i+2),palette[(group+1)%3],True)
            bed.face((i+2,i+4,i+3),palette[(group+2)%3],True)
            bed.face((i+2,i+1,i),palette[group],True)
            bed.face((i+3,i+2,i),palette[(group+1)%3],True)
            bed.face((i+2,i+4,i+1),palette[(group+1)%3],True)
            bed.face((i+3,i+4,i+2),palette[(group+2)%3],True)
    return bed


def build():
    scene = bpy.data.scenes.new("Sprout Harbor River Aquarium")
    bpy.context.window.scene = scene
    pigment = bpy.data.materials.new("Aquarium pigments")
    pigment.use_nodes = True
    nodes = pigment.node_tree.nodes
    brush = nodes.new("ShaderNodeVertexColor")
    brush.layer_name = "Pigment"
    surface = next(node for node in nodes if node.type == "BSDF_PRINCIPLED")
    pigment.node_tree.links.new(brush.outputs["Color"], surface.inputs["Base Color"])
    root = bpy.data.objects.new("SH_RiverAquarium", None)
    scene.collection.objects.link(root)
    reflection = Matrix.Diagonal((-1., 1., 1., 1.))
    pieces = (cabinet(), riverbed())
    for part in pieces:
        obj = part.mesh(scene, root, pigment)
        obj.data.transform(reflection)
        obj.data.flip_normals()
        obj.data.update()
        obj.location.x *= -1
    for node in scene.objects:
        node.select_set(True)
    bpy.context.view_layer.objects.active = root
    bpy.ops.export_scene.fbx(
        filepath=str(PROJECT / "Assets/_Game/Resources/HarborArt/RiverAquarium.fbx"),
        use_selection=True, object_types={"MESH", "EMPTY"}, axis_forward="-Z", axis_up="Y",
        apply_scale_options="FBX_SCALE_ALL", colors_type="SRGB", bake_anim=False,
        prioritize_active_color=True)
    bpy.data.libraries.write(str(PROJECT / "ArtSource/RiverAquarium.blend"), {scene}, compress=True)
    print("SPROUT_AQUARIUM_MODEL triangles=" + str(sum(len(face)-2 for part in pieces for face in part.faces)))


if __name__ == "__main__":
    build()
