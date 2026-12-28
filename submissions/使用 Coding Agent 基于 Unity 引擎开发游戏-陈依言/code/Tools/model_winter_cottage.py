"""Build the wind-packed winter cover on the cottage roof in Unity metres."""

from math import cos, pi, sin
from pathlib import Path
from runpy import run_path

import bpy


ROOT = Path(__file__).resolve().parents[1]
workshop = run_path(str(ROOT / "Tools/model_cottage_detail.py"))
House = workshop["House"]
mirror_for_unity = workshop["mirror_for_unity"]


def make_cap():
    cap = House("CottageSnowCap")
    slices, crossing = 34, 22
    tops, bottoms = {}, {}
    for z_index in range(slices + 1):
        t = z_index / slices
        z = -1.68 + 3.30 * t
        for x_index in range(crossing + 1):
            u = 2 * x_index / crossing - 1
            side = -1 if u < 0 else 1
            reach = 1.43 + .19 * sin(10.4 * t + side * .61) + .14 * cos(24 * t + side)
            reach += .22 * sin(pi * t) ** 2
            x = u * reach
            end_drift = .064 * cos(14 * u + 3 * t) + .032 * sin(33 * u)
            end_weight = (abs(2 * t - 1)) ** 5
            drift_z = z + end_drift * end_weight
            fullness = (1 - abs(u) ** 1.6) * min(1, (t + .018) * 14, (1.018 - t) * 14)
            ripple = .014 * sin(7 * x + 4.5 * drift_z) + .008 * cos(17.4 * drift_z - 4 * x)
            tile = 3.16 - .557 * abs(x)
            thickness = .106 + fullness * (.113 + ripple)
            thickness += max(0, 1 - abs(x) / .33) * .082
            tops[x_index, z_index] = (x, tile + thickness, drift_z)
            bottoms[x_index, z_index] = (x, tile + .047, drift_z)

    top_island = {}
    tones = ("c9d8e7", "d0dfeb", "d9e6ef", "e1ebf1", "e6edf2")
    for j in range(slices):
        for i in range(crossing):
            dx, dz = tops[i, j][0], tops[i, j][2]
            grain = sin(4.2 * dx + 2.0 * dz) + .69 * cos(7.8 * dz - 3 * dx)
            level = max(0, min(4, round(2.74 + .66 * grain - .63 * abs(dx))))
            cap.panel([tops[i, j], tops[i, j + 1], tops[i + 1, j + 1], tops[i + 1, j]],
                      tones[level], (0, 1, 0), top_island)
        for edge, normal in ((0, (-1, 0, 0)), (crossing, (1, 0, 0))):
            a, b = (edge, j), (edge, j + 1)
            cap.panel([tops[a], tops[b], bottoms[b], bottoms[a]], "c0d2e1", normal)
    for j, normal in ((0, (0, 0, -1)), (slices, (0, 0, 1))):
        for i in range(crossing):
            a, b = (i, j), (i + 1, j)
            cap.panel([tops[a], tops[b], bottoms[b], bottoms[a]], "c3d5e4", normal)
    return cap


def build():
    scene = bpy.data.scenes.new("Cottage winter roof")
    bpy.context.window.scene = scene
    pigment = bpy.data.materials.new("Harbor snow pigments")
    pigment.use_nodes = True
    color = pigment.node_tree.nodes.new("ShaderNodeVertexColor")
    color.layer_name = "Pigment"
    surface = next(node for node in pigment.node_tree.nodes if node.type == "BSDF_PRINCIPLED")
    pigment.node_tree.links.new(color.outputs["Color"], surface.inputs["Base Color"])
    root = bpy.data.objects.new("CottageSnow", None)
    scene.collection.objects.link(root)
    cap = make_cap().mesh(scene, root, pigment)
    bpy.data.libraries.write(str(ROOT / "ArtSource/WinterCottage.blend"), {scene}, compress=True)
    mirror_for_unity(cap.data)
    bpy.ops.object.select_all(action="DESELECT")
    root.select_set(True)
    cap.select_set(True)
    bpy.context.view_layer.objects.active = root
    bpy.ops.export_scene.fbx(filepath=str(ROOT / "Assets/_Game/Resources/HarborArt/CottageSnow.fbx"),
        use_selection=True, object_types={"EMPTY", "MESH"}, axis_forward="-Z", axis_up="Y",
        apply_scale_options="FBX_SCALE_ALL", colors_type="SRGB", prioritize_active_color=True, bake_anim=False)
    cap.data.calc_loop_triangles()
    print(f"SPROUT_WINTER_ROOF triangles={len(cap.data.loop_triangles)}")


if __name__ == "__main__":
    build()
