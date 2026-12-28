"""Author the shared porch lantern in Unity metres using Blender."""
from math import cos, pi, sin
from pathlib import Path
from runpy import run_path

import bpy
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[1]
Part = run_path(str(ROOT / "Tools/model_harbor.py"))["Part"]
BRONZE = "624039"
SEAM = "b47c50"
AMBER = "e3a556"
GLASS = "edc481"
points = [(cos((k + .5) * pi / 4), sin((k + .5) * pi / 4)) for k in range(8)]


def housing():
    lamp = Part("Lantern")
    # Run a folded bracket into the post. The front of the lamp is -Z.
    lamp.box((0, .115, .295), (.115, .244, .045), BRONZE, .016)
    lamp.box((0, .137, .145), (.05, .05, .313), BRONZE, .012)
    lamp.beam((0, -.014, .274), (0, .121, .073), .014, SEAM)
    for y in (.026, .207):
        lamp.ell((0, y, .270), (.02, .02, .012), SEAM, 8, 4)

    def course(levels, paint):
        lamp.profile(points, [(0, y, 0, r, r) for y, r in levels], paint)

    course([(-.162, .066), (-.151, .104), (-.131, .116), (-.113, .108)], BRONZE)
    course([(-.125, .117), (-.113, .118), (-.108, .110)], SEAM)
    course([(-.112, .101), (-.070, .105), (.058, .105), (.083, .088)], GLASS)
    for px, pz in points:
        lamp.beam((px * .103, -.113, pz * .103), (px * .106, .079, pz * .106),
                  .010, BRONZE, .012, 6)
    course([(.077, .115), (.091, .123), (.105, .119)], SEAM)
    course([(.103, .119), (.123, .12), (.203, .052), (.213, .044)], BRONZE)
    course([(.210, .036), (.223, .036), (.237, .025), (.248, .017)], SEAM)
    lamp.ell((0, -.162, 0), (.029, .027, .029), AMBER, 8, 4)
    return lamp


scene = bpy.context.scene
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
root = bpy.data.objects.new("HarborLantern", None)
scene.collection.objects.link(root)
part = housing()
material = bpy.data.materials.new("Copper and frosted glass")
material.diffuse_color = (.45, .21, .086, 1)
mesh = part.mesh(scene, root, material)
# Preserve the same authored coordinate convention as the other harbor props.
mesh.data.transform(Matrix.Diagonal((-1.0, 1.0, 1.0, 1.0)))
mesh.data.flip_normals()
mesh.data.update()
root.select_set(True)
mesh.select_set(True)
bpy.context.view_layer.objects.active = root
bpy.ops.export_scene.fbx(
    filepath=str(ROOT / "Assets/_Game/Resources/HarborArt/HarborLantern.fbx"),
    use_selection=True, object_types={"EMPTY", "MESH"}, axis_forward="-Z", axis_up="Y",
    apply_scale_options="FBX_SCALE_ALL", colors_type="SRGB",
    prioritize_active_color=True, bake_anim=False,
)
bpy.data.libraries.write(str(ROOT / "ArtSource/HarborLantern.blend"), {scene}, compress=True)
print("SPROUT_LANTERN_TRIANGLES", sum(len(p.vertices) - 2 for p in mesh.data.polygons))
