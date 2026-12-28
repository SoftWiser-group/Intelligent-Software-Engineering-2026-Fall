"""Build the harbor's four-nozzle sprinkler. Run from Blender with this file as __main__."""
from math import cos, sin, pi
from pathlib import Path
import runpy
import bpy
from mathutils import Matrix


def sprinkler(shared):
    part = shared["Part"]("FieldSprinkler")
    blue, light, shade = "77b9c1", "b3d6d7", "467980"
    brass, honey, gasket = "b58153", "e8b76c", "4c6367"

    # A flared enamel casting sits on four rounded rubber pads.
    for x in (-.115, .115):
        for z in (-.115, .115):
            part.disk((x,.019,z),.051,.019,.051,gasket,10)
    part.box((0,.065,0),(.326,.080,.326),shade,.025)
    part.box((0,.084,0),(.329,.051,.329),blue,.023)
    for x in (-.116, .116):
        for z in (-.116, .116):
            part.disk((x,.112,z),.025,.009,.025,honey,6,False)
    part.disk((0,.124,0),.118,.029,.118,light,14)
    part.disk((0,.160,0),.105,.027,.105,brass,14)
    part.beam((0,.166,0),(0,.322,0),.079,blue,.053,14)
    part.disk((0,.235,0),.077,.014,.077,light,14)
    part.disk((0,.325,0),.073,.024,.073,brass,14)
    part.disk((0,.380,0),.090,.042,.090,blue,16)
    part.disk((0,.418,0),.076,.020,.076,light,16)

    # The upward elbows have a brass ferrule and a dark inset on the mouth.
    for i in range(4):
        angle=pi*i/2
        dx,dz=cos(angle),sin(angle)
        def point(radius,height,twist=0):
            return (dx*radius-dz*twist,height,dz*radius+dx*twist)
        part.beam(point(.064,.37),point(.232,.37),.029,brass,.027,10)
        part.beam(point(.095,.37),point(.127,.37),.039,honey,n=10)
        part.beam(point(.203,.37),point(.237,.37),.037,light,n=10)
        part.beam(point(.230,.37),point(.281,.388,.009),.029,blue,n=10)
        part.beam(point(.275,.385,.008),point(.309,.422,.022),.032,blue,.038,10)
        part.beam(point(.297,.406,.017),point(.321,.434,.025),.043,honey,.044,10)
        part.beam(point(.311,.425,.022),point(.324,.438,.026),.033,brass,.031,10)
        part.beam(point(.322,.436,.026),point(.325,.440,.026),.022,gasket,n=10)
    # The clamped brass bonnet and small red spindle read on top in the farm camera.
    part.ell((0,.431,0),(.060,.043,.060),honey,12,5)
    part.disk((0,.467,0),.030,.009,.030,brass,8)
    part.disk((0,.481,0),.023,.009,.023,"bd7050",8)
    return part


def build(project=None, output=None):
    project = Path(project) if project else Path(__file__).resolve().parents[1]
    output = Path(output) if output else project/"Assets/_Game/Resources/HarborArt/FieldSprinkler.fbx"
    shared = runpy.run_path(str(project/"Tools/model_harbor.py"))
    scene = bpy.data.scenes.new("Sprinkler Workshop")
    old_scene = bpy.context.window.scene
    material = bpy.data.materials.new("Field Sprinkler Pigments")
    try:
        bpy.context.window.scene = scene
        material.use_nodes = True
        nodes = material.node_tree.nodes
        paint = nodes.new("ShaderNodeVertexColor")
        paint.layer_name = "Pigment"
        surface = next(n for n in nodes if n.type=="BSDF_PRINCIPLED")
        material.node_tree.links.new(paint.outputs["Color"],surface.inputs["Base Color"])
        mesh = sprinkler(shared).mesh(scene,None,material)
        mesh.data.transform(Matrix.Diagonal((-1.0,1.0,1.0,1.0)))
        mesh.data.flip_normals()
        mesh.data.update()
        mesh.select_set(True)
        bpy.context.view_layer.objects.active = mesh
        bpy.context.view_layer.update()
        bpy.ops.export_scene.fbx(filepath=str(output),use_selection=True,object_types={"MESH"},
            axis_forward="-Z",axis_up="Y",apply_scale_options="FBX_SCALE_ALL",
            colors_type="SRGB",prioritize_active_color=True,bake_anim=False,add_leaf_bones=False)
    finally:
        bpy.context.window.scene = old_scene
        for obj in list(scene.objects):
            data = obj.data
            bpy.data.objects.remove(obj,do_unlink=True)
            bpy.data.meshes.remove(data)
        bpy.data.scenes.remove(scene)
        bpy.data.materials.remove(material)


if __name__=="__main__":
    build()
