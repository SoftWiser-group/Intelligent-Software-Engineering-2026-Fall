"""The farmer's tailored work clothes and sculpted hair, in the original joint spaces."""
from math import cos, pi, sin
from pathlib import Path
import runpy

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
craft = runpy.run_path(str(ROOT / "Tools/model_cottage_detail.py"))
House, unity = craft["House"], craft["unity"]
CANVAS = 4


class Garment(House):
    def __init__(self, name, pivot=(0, 0, 0)):
        super().__init__()
        self.name, self.pivot = name, pivot
        self.grain(CANVAS, (1, 0, 0))


def thread(part, a, b, stitches, tint):
    a, b = Vector(a), Vector(b)
    for i in range(stitches):
        part.beam(a.lerp(b, (i + .10) / stitches), a.lerp(b, (i + .65) / stitches),
                  .0024, tint, n=4)


def cloth_panel(part, rows, colors, front=1):
    """Raise an actual piece of cloth, following the curved torso at its edges."""
    cross = [-1, -.54, 0, .54, 1]
    island = {}
    grid = [[(t * width, y + (1 - abs(t)) * dip, front * (depth - curve * t*t))
             for t in cross] for y, width, depth, curve, dip in rows]
    for lower, upper, color in zip(grid, grid[1:], colors):
        for i in range(len(cross) - 1):
            part.panel([lower[i], lower[i+1], upper[i+1], upper[i]], color, (0, 0, front), island)
            part.soft[-1] = True
    edge = grid[0] + [row[-1] for row in grid[1:]] + list(reversed(grid[-1][:-1])) + [row[0] for row in reversed(grid[1:-1])]
    for a, b in zip(edge, edge[1:] + edge[:1]):
        back_a = (a[0], a[1], a[2] - front * .008)
        back_b = (b[0], b[1], b[2] - front * .008)
        part.panel([a, b, back_b, back_a], "455f58", ((a[0]+b[0])*.5, (a[1]+b[1])*.5-grid[len(grid)//2][2][1], 0), island)
    return grid


def ribbon(part, centers, width, shade, front):
    rows = []
    island = {}
    for x, y, z in centers:
        rows.append([(x-width, y, z), (x-width+.007, y, z+.003*front),
                     (x+width-.007, y, z+.003*front), (x+width, y, z)])
    for a, b in zip(rows, rows[1:]):
        for i, tint in enumerate(("54746b", shade, "4e7068")):
            part.panel([a[i], a[i+1], b[i+1], b[i]], tint, (0, .12, front), island)
    return rows


def torso():
    body = Garment("FarmerBody")
    body.ell((0,.69,0),(.26,.29,.18),"edd7a2")
    body.ell((0,.54,.035),(.227,.19,.175),"527f78")
    cloth_panel(body,[(.491,.150,.216,.050,-.003),(.532,.197,.222,.075,-.006),
                      (.684,.171,.208,.050,0),(.784,.141,.179,.027,.006),
                      (.804,.14,.178,.025,.006)],
               ["53776e","61867a","678b7d","84a393"])
    pocket=cloth_panel(body,[(.559,.068,.231,.011,-.015),(.590,.106,.236,.024,-.005),
                             (.661,.112,.228,.021,.001),(.681,.113,.227,.021,.001)],
                       ["56796f","6d9082","94ac96"])
    for i in (0,-1):
        a=Vector(pocket[1][i]); b=Vector(pocket[-2][i])
        a.x*=.92; b.x*=.92; a.z+=.004; b.z+=.004
        thread(body,a,b,3,"c2be92")
    for side in (-1,1):
        centers=[(side*.109,.782,.171),(side*.122,.830,.153),(side*.137,.875,.115),
                 (side*.146,.899,.070),(side*.148,.912,.025),(side*.143,.907,-.022),
                 (side*.136,.885,-.083),(side*.105,.833,-.137),(side*.057,.777,-.163)]
        ribbon(body,centers[:6],.025,"7c9a87",1)
        ribbon(body,centers[5:],.025,"729180",-1)
        body.grain(0)
        body.ell((side*.109,.787,.170),(.018,.018,.009),"c69456",10,5)
        body.ell((side*.109,.792,.178),(.009,.007,.004),"f1cc87",9,4)
        body.grain(CANVAS,(1,0,0))
    cloth_panel(body,[(.523,.160,.149,.048,-.006),(.58,.168,.170,.044,0),
                      (.732,.130,.181,.025,0),(.782,.078,.174,.013,-.009)],
               ["517469","608276","799884"],-1)
    body.disk((0,.907,-.002),.140,.032,.124,"b46c52",16)
    body.ell((-.063,.885,-.113),(.037,.027,.025),"cf8667",10,6)
    body.panel([(-.071,.893,-.116),(-.036,.883,-.139),(-.008,.799,-.155),(-.050,.814,-.156)],
               "d58c68",(0,0,-1))
    body.panel([(-.067,.892,-.115),(-.103,.882,-.109),(-.126,.832,-.118),(-.083,.849,-.146)],
               "b8775c",(0,0,-1))
    return body


def sleeve(side, key):
    arm=Garment("FarmerArm"+key,(side*.235,.801,0))
    # The rolled sleeve tapers into the old forearm. Its raised turn-back and seam show
    # from behind during watering, and from the side while the farmer reaches forward.
    sections=[(-.159,.063,.065,"af956e"),(-.155,.080,.079,"d8be91"),
              (-.146,.088,.085,"efdbac"),(-.123,.091,.090,"e4c99a"),
              (-.115,.083,.080,"bea57c"),(-.106,.089,.088,"dbc299"),
              (-.04,.097,.099,"edd6a4"),(.015,.073,.078,"ead1a0"),
              (.042,.041,.049,"e7cb98"),(.048,.018,.02,"dfc494")]
    count=14
    grid=[]
    for row,(y,rx,rz,tint) in enumerate(sections):
        points=[]
        for k in range(count):
            angle=k*2*pi/count
            fold=1+.040*cos(3*angle+.4)+.017*cos(5*angle)
            points.append((side*.018+rx*cos(angle)*fold, y+.010*cos(angle)*side+.005*sin(2*angle),
                           rz*sin(angle)*fold))
        grid.append(points)
    island={}
    for i,(a,b) in enumerate(zip(grid,grid[1:])):
        for k in range(count):
            n=(k+1)%count
            arm.panel([a[k],a[n],b[n],b[k]], sections[i][3],
                      (a[k][0]-side*.018,0,a[k][2]),island)
            arm.soft[-1] = i not in (0,4)
    arm.panel(list(reversed(grid[0])),"a68e6e",(0,-1,0),island)
    arm.panel(grid[-1],"e8cc99",(0,1,0),island)
    arm.grain(0)
    arm.ell((side*.028,-.188,.012),(.061,.103,.068),"eeb794")
    arm.ell((side*.028,-.255,.015),(.067,.064,.062),"f2c29d")
    arm.ell((side*.005,-.247,.057),(.033,.035,.029),"edb998",10,6)
    return arm


def export_farmer():
    """Run in background Blender; rebuild only the editable farmer and shipping FBX."""
    if not bpy.app.background:
        raise RuntimeError("Use background Blender for this single-asset export.")
    shared=runpy.run_path(str(ROOT/"Tools/model_harbor.py"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.name="Farmer details"
    pigment=bpy.data.materials.new("Harbor Pigments")
    pigment.use_nodes=True
    shader=next(n for n in pigment.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
    colors=pigment.node_tree.nodes.new("ShaderNodeVertexColor");colors.layer_name="Pigment"
    pigment.node_tree.links.new(colors.outputs["Color"],shader.inputs["Base Color"])
    shader.inputs["Roughness"].default_value=.8
    group=bpy.data.objects.new("SH_Farmer",None);scene.collection.objects.link(group)
    reflection=Matrix.Diagonal((-1.0,1.0,1.0,1.0))
    for part in shared["farmer"]():
        ob=part.mesh(scene,group,pigment)
        ob.data.transform(reflection);ob.data.flip_normals();ob.data.update();ob.location.x*=-1
        if part.name == "FarmerHead": part.bake_lighting(ob.data, mirrored=True)
    bpy.context.view_layer.update()
    bpy.ops.export_scene.fbx(filepath=str(ROOT/"Assets/_Game/Resources/HarborArt/Farmer.fbx"),
                             object_types={"MESH","EMPTY"},axis_forward="-Z",axis_up="Y",
                             apply_scale_options="FBX_SCALE_ALL",colors_type="SRGB",
                             prioritize_active_color=True,bake_anim=False,add_leaf_bones=False)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/"ArtSource/FarmerDetails.blend"),compress=True)


if __name__=="__main__":
    export_farmer()
