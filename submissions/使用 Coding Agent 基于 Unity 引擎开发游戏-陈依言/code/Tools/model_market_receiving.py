"""A linen-lined receiving table and sale-ready crops for Sprout Harbor."""
from math import cos, pi, radians
from pathlib import Path
import sys
from runpy import run_path

import bpy
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "Tools"
shared = run_path(str(TOOLS / "model_harbor.py"))
Part, unity = shared["Part"], shared["unity"]
House = run_path(str(TOOLS / "model_cottage_detail.py"))["House"]


def receiving_table():
    table = House()
    table.name = "ReceivingTable"
    wood = ("967054", "bc9364", "daa975")
    for x in (-1,1):
        for z in (-1,1):
            table.timber((x*.475,0,z*.263),(x*.431,.85,z*.234),.091,.087,wood[1])
        for y in (.195,.757):
            table.timber((x*.45,y,-.261),(x*.45,y,.263),.078,.082,wood[0],face=(1,0,0))
    for z in (-.251,.251):
        table.timber((-.48,.765,z),(.48,.765,z),.117,.086,wood[1])
        table.timber((-.46,.215,z),(.46,.215,z),.065,.060,wood[0])
    for x in (-.404,-.253,.253,.404):
        y = .685 if abs(x) > .3 else .765
        table.grain(0)
        table.beam((x,y,-.290),(x,y,-.309),.016,"8c694c",.012,8)
    for x in (-1,1):
        table.timber((x*.44,.656,.003),(x*.24,.801,.003),.091,.076,wood[0])
    table.grain(1,(1,0,0))
    table.box((0,.836,0),(1.088,.089,.65),"ae835d",.024)
    for i,color in enumerate(("cda574","d2ab7b","c69d6a")):
        z=(i-1)*.206
        table.timber((-.518,.881,z),(.518,.881,z),.201,.034,color,face=(0,1,0))
    for x in (-.51,.51):
        table.timber((x,.910,-.299),(x,.910,.295),.057,.033,wood[2],face=(0,1,0))
    table.timber((-.51,.909,.313),(.51,.909,.313),.043,.036,wood[2],face=(0,1,0))

    # One continuous cloth curves over the front apron and retains the reserved .904 m plane.
    cotton = ("efdfb6","f3e5c7","eaddbc")
    denim = "64868c"
    table.grain(4,(0,0,1))
    bands = ((.245,.904),(.015,.904),(-.264,.904),(-.301,.904),(-.327,.899),
             (-.346,.880),(-.357,.851),(-.364,.741),(-.366,.720),
             (-.362,.703),(-.357,.688))
    widths = (-.435,-.395,-.379,-.354,-.304,-.223,-.137,-.046,.049,.138,.231,.313,.356,.381,.399,.433)
    cloth = {}

    def point(x, band, under=False):
        z,y = bands[band]
        fold = max(0,(band-4)/6)
        crease = cos(12*pi*x) + .38*cos(21*pi*x+.22)
        return (x*(1+.038*fold),y+.013*fold*crease-(.003 if under else 0),
                z+.017*fold*crease+(.003 if under else 0))

    for row in range(len(bands)-1):
        for col,(a,b) in enumerate(zip(widths,widths[1:])):
            stripe = col in (1,3,len(widths)-5,len(widths)-3) or row==len(bands)-3
            pigment = denim if stripe else cotton[col%len(cotton)]
            quads = ((point(a,row),point(b,row),point(b,row+1),point(a,row+1)),
                     (point(a,row,True),point(b,row,True),point(b,row+1,True),point(a,row+1,True)))
            table.panel(quads[0],pigment,(0,1,-(1 if row>=4 else 0)),cloth)
            table.panel(quads[1],"d6c7a7",(0,-1,(1 if row>=4 else 0)),cloth)
    for side in (0,-1):
        x = widths[side]
        for row in range(len(bands)-1):
            table.panel((point(x,row),point(x,row,True),point(x,row+1,True),point(x,row+1)),
                        "d4c5a7",(-1 if side==0 else 1,0,0),cloth)
    for a,b in zip(widths,widths[1:]):
        row=len(bands)-1
        table.panel((point(a,row),point(b,row),point(b,row,True),point(a,row,True)),
                    "c9ba97",(0,-1,0),cloth)
    return table


def laid_crop_assets():
    radish = run_path(str(TOOLS / "model_radish.py"))["make_plant"](True,Part,unity,trimmed=True)
    radish.name = "TrimmedRadish"
    squash = run_path(str(TOOLS / "model_pumpkin.py"))["make_plant"]("Ripe",Part,unity,picked=True)
    squash.name = "PickedPumpkin"
    orange = run_path(str(TOOLS / "model_orchard.py"))["mandarin"](0,(0,.15,0),.148,.32,picked=True)
    orange.name = "PickedMandarin"
    strawberry = Part("PickedStrawberry")
    run_path(str(TOOLS / "model_strawberry.py"))["berry"](strawberry,unity,(0,.102,0),.102)
    return (
        ("MarketReceivingTable",receiving_table(),Matrix.Identity(4),(0,0,0)),
        ("MarketProduceRadish",radish,Matrix.Scale(.63,4) @ Matrix.Rotation(radians(76),4,"Y"),(-.32,.914,-.12)),
        ("MarketProducePumpkin",squash,Matrix.Scale(.85,4),(-.16,.899,.023)),
        ("MarketProduceMandarin",orange,Matrix.Identity(4),(.28,.889,.055)),
        ("MarketProduceStrawberry",strawberry,Matrix.Identity(4),(.31,.905,-.181)),
    )


def build(source_only=False):
    original = bpy.context.window.scene
    scene = bpy.data.scenes.new("Sprout Harbor Receiving Table")
    pigment = bpy.data.materials.new("Receiving pigments")
    pigment.use_nodes = True
    bsdf = next(node for node in pigment.node_tree.nodes if node.type=="BSDF_PRINCIPLED")
    colors = pigment.node_tree.nodes.new("ShaderNodeVertexColor")
    colors.layer_name = "Pigment"
    pigment.node_tree.links.new(colors.outputs["Color"],bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = .84
    meshes = []
    try:
        bpy.context.window.scene = scene
        for name,part,shape,at in laid_crop_assets():
            root = bpy.data.objects.new("SH_"+name,None)
            scene.collection.objects.link(root)
            mesh = part.mesh(scene,root,pigment)
            meshes.append(mesh.data)
            mirror = Matrix.Diagonal((-1.0,1.0,1.0,1.0))
            mesh.data.transform(mirror @ shape)
            if at[1]>0:
                points = [v.co.copy() for v in mesh.data.vertices]
                centers = [(min(p[i] for p in points) + max(p[i] for p in points))*.5 for i in (0,1)]
                mesh.data.transform(Matrix.Translation((-centers[0],-centers[1],-min(p.z for p in points))))
            mesh.data.flip_normals()
            mesh.data.update()
            if not source_only:
                for obj in scene.objects:
                    obj.select_set(obj==root or obj==mesh)
                bpy.context.view_layer.objects.active = root
                bpy.context.view_layer.update()
                bpy.ops.export_scene.fbx(filepath=str(ROOT/"Assets/_Game/Resources/HarborArt"/(name+".fbx")),
                    use_selection=True,object_types={"MESH","EMPTY"},axis_forward="-Z",axis_up="Y",
                    apply_scale_options="FBX_SCALE_ALL",colors_type="SRGB",prioritize_active_color=True,
                    bake_anim=False,add_leaf_bones=False)
            root.location = unity((-at[0],at[1],at[2]))
        bpy.context.view_layer.update()
        path=str(ROOT/"ArtSource/MarketReceiving.blend")
        if bpy.app.background and not bpy.data.filepath:
            bpy.context.preferences.filepaths.save_version = 0
            bpy.ops.wm.save_as_mainfile(filepath=path,compress=True,copy=True)
        else:
            bpy.data.libraries.write(path,{scene},compress=True)
    finally:
        bpy.context.window.scene = original
        for obj in list(scene.objects):
            bpy.data.objects.remove(obj,do_unlink=True)
        bpy.data.scenes.remove(scene)
        for mesh in meshes:
            if not mesh.users: bpy.data.meshes.remove(mesh)
        if not pigment.users: bpy.data.materials.remove(pigment)


if __name__ == "__main__":
    build("--source-only" in sys.argv)
