"""Fit a vertex-painted oilskin rain hat over Aru's original cap and export a Unity FBX."""
from math import cos, pi, sin
from pathlib import Path
import runpy

import bpy
from mathutils import Matrix


def make_hat(shared):
    part = shared["Part"]("AruRainHat")
    to_blender = shared["unity"]
    sections = 36
    angles = [2*pi*i/sections for i in range(sections)]
    cx, cz = -.025, -.032

    def ring(rx, rz, elevation, notch=0, lift=0):
        indices = []
        for a in angles:
            side = cos(a) ** 6
            # Pull the sides back and curl them upward at the ears.
            x = cx + rx*cos(a)*(1-notch*side)
            z = cz + rz*sin(a)
            y = elevation + lift*side
            indices.append(len(part.verts))
            part.verts.append(to_blender((x,y,z)))
        return indices

    def stitch(lower, upper, tint, smooth):
        for i in range(sections):
            j = (i+1) % sections
            part.face((lower[i],upper[i],upper[j],lower[j]),tint,smooth)

    brim = [
        (.231,.184,1.202,0,.014),          # inside facing
        (.325,.275,1.178,.15,.056),
        (.393,.329,1.160,.28,.093),       # underside near the rolled hem
        (.396,.332,1.166,.28,.093),
        (.391,.328,1.174,.28,.092),       # golden piping along the silhouette
        (.327,.276,1.192,.15,.053),
        (.243,.203,1.218,0,.008),
    ]
    rings = [ring(*level) for level in brim]
    for a,b,tint in zip(rings,rings[1:],("c48743","d29b52","ba8447","ffe1a0","f2bf64","f0ba58")):
        stitch(a,b,tint,True)
    previous = rings[-1]
    # A short ochre tape separates the flexible brim from the rainproof crown.
    for spec,tint in (
        ((.240,.200,1.228,0,.006),"c18a46"),
        ((.232,.193,1.246,0,.004),"d39849"),
        ((.215,.179,1.292,0,0),"f1be62"),
        ((.177,.149,1.329,0,0),"f3c46a"),
        ((.125,.106,1.352,0,0),"f4c76e"),
        ((.055,.051,1.363,0,0),"f4c76e"),
    ):
        current = ring(*spec)
        stitch(previous,current,tint,True)
        previous = current
    part.face(reversed(previous),"f4c76e")
    for side in (-1,1):
        part.ell((cx+side*.133,1.243,.123),(.010,.009,.007),"fce3a4",8,4)
    return part


def build(project=None, output=None):
    project = Path(project) if project else Path(__file__).resolve().parents[1]
    target = Path(output) if output else project/"Assets/_Game/Resources/HarborArt/AruRainHat.fbx"
    shared = runpy.run_path(str(project/"Tools/model_harbor.py"))
    scene = bpy.data.scenes.new("Aru Rain Hat Workshop")
    window = bpy.context.window
    original = window.scene
    material = bpy.data.materials.new("Apricot Oilskin")
    try:
        window.scene = scene
        material.use_nodes = True
        shader = next(n for n in material.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
        pigment = material.node_tree.nodes.new("ShaderNodeVertexColor")
        pigment.layer_name = "Pigment"
        material.node_tree.links.new(pigment.outputs["Color"],shader.inputs["Base Color"])
        shader.inputs["Roughness"].default_value = .73
        part = make_hat(shared)
        hat = part.mesh(scene,None,material)
        hat.data.transform(Matrix.Diagonal((-1.0,1.0,1.0,1.0)))
        hat.data.flip_normals()
        hat.data.update()
        hat.select_set(True)
        bpy.context.view_layer.objects.active = hat
        bpy.context.view_layer.update()
        bpy.ops.export_scene.fbx(filepath=str(target),use_selection=True,object_types={"MESH"},
            axis_forward="-Z",axis_up="Y",apply_scale_options="FBX_SCALE_ALL",colors_type="SRGB",
            prioritize_active_color=True,bake_anim=False,add_leaf_bones=False)
        print("Aru rain hat triangles",sum(len(p.vertices)-2 for p in hat.data.polygons),
              "material slots",len(hat.material_slots),"vertex pigments",len(set(part.tints)))
    finally:
        window.scene = original
        for obj in list(scene.objects):
            mesh=obj.data
            bpy.data.objects.remove(obj,do_unlink=True)
            bpy.data.meshes.remove(mesh)
        bpy.data.scenes.remove(scene)
        bpy.data.materials.remove(material)


if __name__=="__main__":
    build()
