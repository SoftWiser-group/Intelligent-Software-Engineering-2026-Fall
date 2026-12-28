"""Build the resident Liqiao and the north-bank shelter in Unity metres."""
from math import cos, pi, sin
from pathlib import Path
from random import Random
from runpy import run_path

import bpy

ROOT = Path(__file__).resolve().parents[1]
shared = run_path(str(ROOT / "Tools/model_cottage_detail.py"))
Part, House, unity = shared["Part"], shared["House"], shared["unity"]
WOOD, CLAY = shared["WOOD"], shared["CLAY"]
mirror_mesh = shared["mirror_for_unity"]

BARK, WARM, LIGHT = "825c4c", "a4755a", "cca47e"
LINEN, CHEEK = "e6c89f", "dfb58c"
BLUE, LAPEL, CUFF = "5f7e91", "7596a4", "4d6678"
METAL, STRAP = "c99d5f", "815c47"
EYE, SHINE = "352d33", "fff1d2"


def ring(count=22):
    return [(cos(2*pi*i/count),sin(2*pi*i/count)) for i in range(count)]


def mesh_patch(part, outline, color, front=(0,0,-1)):
    part.panel(outline,color,front)


def body():
    p=House("LiqiaoBody")
    p.profile(ring(),[
        (0,-.265,.035,.152,.127),(0,-.216,.025,.227,.175),
        (0,-.096,.016,.244,.193),(0,.027,.012,.202,.168),
        (0,.170,.013,.205,.151),(0,.222,.012,.157,.118),
        (0,.254,.011,.100,.076)],BLUE,True)
    mesh_patch(p,[(-.110,.223,-.086),(-.121,.086,-.151),(-.024,-.135,-.184),
                  (.050,-.135,-.185),(.116,.085,-.150),(.105,.224,-.092)],LINEN)
    for s in (-1,1):
        mesh_patch(p,[(s*.095,.234,-.087),(s*.166,.153,-.118),
                      (s*.089,.088,-.153),(s*.037,.146,-.145)],LAPEL)
        mesh_patch(p,[(s*.166,-.033,-.143),(s*.067,-.046,-.181),
                      (s*.080,-.130,-.183),(s*.156,-.115,-.144)],LAPEL)
        p.beam((s*.081,-.048,-.181),(s*.160,-.032,-.151),.006,CUFF,n=6)
    for y in (-.125,-.048,.029):
        p.ell((.013,y,-.182),(.013,.013,.007),METAL,9,4)
    # The woven strap follows the chest to a small river chart pouch.
    belt = [(-.164,.204,-.113),(-.114,.139,-.151),(-.043,.058,-.169),
            (.048,-.045,-.193),(.133,-.149,-.175),(.188,-.215,-.107)]
    for a,b in zip(belt,belt[1:]):
        mesh_patch(p,[(a[0]-.013,a[1]+.012,a[2]),(a[0]+.014,a[1]-.012,a[2]),
                      (b[0]+.014,b[1]-.012,b[2]),(b[0]-.013,b[1]+.012,b[2])],STRAP)
    p.box((.176,-.168,-.128),(.135,.148,.079),"b38260",.025)
    p.box((.178,-.123,-.166),(.138,.073,.033),"cd9b70",.011)
    p.ell((.178,-.164,-.176),(.013,.012,.007),METAL,9,4)
    return p


def head():
    p=House("LiqiaoHead")
    p.profile(ring(26),[
        (0,.016,-.018,.126,.091),(0,.058,-.002,.219,.149),
        (0,.130,.005,.269,.204),(0,.246,.016,.273,.220),
        (0,.360,.027,.229,.186),(0,.429,.027,.143,.132),
        (-.014,.467,.024,.050,.057)],WARM,True)
    # Warm muzzle wraps around the lower cheeks and retains two large incisors.
    p.ell((0,.102,-.155),(.188,.109,.107),LINEN,18,7)
    p.ell((-.070,.137,-.218),(.095,.059,.074),CHEEK,14,6)
    p.ell((.070,.137,-.218),(.095,.059,.074),CHEEK,14,6)
    p.ell((0,.163,-.274),(.058,.042,.035),BARK,14,6)
    p.ell((0,.175,-.299),(.031,.012,.010),"aa7c62",11,5)
    for x in (-.024,.024):
        p.box((x,.085,-.271),(.041,.062,.028),"f4dab2",.006)
    for side in (-1,1):
        x=side*.129
        p.ell((side*.246,.373,.012),(.069,.078,.048),BARK,14,7)
        p.ell((side*.250,.373,-.023),(.043,.052,.023),"bf8b75",12,6)
        p.ell((x,.257,-.177),(.051,.073,.034),BARK,14,7)
        p.ell((x,.248,-.205),(.037,.054,.017),EYE,14,7)
        p.ell((x-.013,.270,-.221),(.014,.016,.007),SHINE,10,6)
        p.ell((x+.010,.228,-.220),(.008,.007,.004),"ba9d84",9,5)
        p.beam((x-side*.038,.328,-.166),(x+side*.031,.337,-.161),.010,BARK,n=8)
        for dx,y in ((.130,.125),(.161,.109),(.103,.108)):
            p.ell((side*dx,y,-.250+dx*.19),(.008,.009,.007),WARM,7,4)
    # A tilted forehead tuft and two cut fur tips break the round silhouette.
    p.ell((-.038,.432,-.056),(.139,.053,.137),"93664e",14,7)
    p.beam((-.076,.438,-.055),(-.102,.485,-.045),.044,"93664e",.008,n=8)
    p.beam((-.029,.447,-.069),(-.034,.485,-.064),.041,"a7795b",.009,n=8)
    return p


def arm(side):
    p=House("LiqiaoArmL" if side<0 else "LiqiaoArmR")
    p.profile(ring(14),[(side*.042,-.193,-.007,.053,.050),
              (side*.024,-.166,-.013,.068,.065),(side*.021,-.102,.002,.076,.078),
              (side*.002,-.021,.009,.084,.080),(-side*.008,.041,.006,.060,.053)],BLUE,True)
    p.ell((side*.036,-.173,-.008),(.061,.031,.057),CUFF,13,5)
    p.ell((side*.045,-.211,-.018),(.060,.054,.058),WARM,14,6)
    p.ell((side*.014,-.218,-.044),(.031,.037,.034),LIGHT,12,5)
    return p


def foot(side):
    p=House("LiqiaoFootL" if side<0 else "LiqiaoFootR")
    p.ell((0,.106,.001),(.087,.107,.084),CUFF,14,6)
    p.ell((0,.054,-.040),(.096,.067,.138),BARK,16,7)
    p.disk((0,.012,-.042),.094,.017,.128,"64473e",16,True)
    p.beam((-.072,.066,-.105),(.072,.066,-.105),.010,LIGHT,n=8)
    return p


def tail():
    p=House("LiqiaoTail")
    p.ell((0,-.069,.217),(.145,.049,.263),BARK,18,8)
    p.ell((0,-.060,.193),(.100,.044,.233),"98705b",16,8)
    for z in (.102,.164,.228,.290,.349):
        width=.088-abs(z-.220)*.27
        for sign in (-1,1):
            p.beam((-width,-.025,z+sign*.040),(width,-.025,z-sign*.040),.005,WARM,n=5)
    return p


def shelter():
    p=House("NorthBankTimberShelter")
    for x in (-.82,.82):
        for z in (-.48,.48):
            p.grain(CLAY)
            p.box((x,.051,z),(.237,.100,.232),"9e9b8e",.035)
            p.timber((x,.087,z),(x,1.78,z),.113,.108,"a8825f")
            p.timber((x,1.35,z),(x*.67,1.73,z),.073,.074,"947451")
    for z in (-.472,.472):
        p.timber((-.965,1.741,z),(.965,1.741,z),.109,.106,"b58c66")
    for x in (-.815,.815):
        p.timber((x,1.741,-.586),(x,1.741,.586),.102,.090,"b58e67",face=(1,0,0))
    for index,x in enumerate((-.690,-.46,-.23,0,.23,.46,.690)):
        p.timber((x,.038,-.568),(x,.038,.564),.214,.055,
                 ("aa9b83","b9a48a","ac977c")[index%3],face=(0,1,0))
    # Gabled tiles use the same brush families as the cottage with warmer ochre trim.
    tiles=("a27061","b67f68","be8a70","ad7a68","c38c71")
    rng=Random(221)
    for side in (-1,1):
        for row in range(4):
            z0=side*(.185*row+.002)
            z1=side*(.185*(row+1)+.035)
            y0=2.071-abs(z0)*.343+(.008 if row%2 else 0)
            y1=2.071-abs(z1)*.343-.006
            for col in range(10):
                x0=-1.074+col*.215+rng.uniform(-.007,.007)
                x1=x0+.21
                p.grain(CLAY)
                p.panel([(x0,y0,z0),(x1,y0,z0),(x1,y1,z1),(x0,y1,z1)],tiles[rng.randrange(len(tiles))],(0,1,0))
                p.panel([(x0,y1-.031,z1),(x1,y1-.031,z1),(x1,y1,z1),(x0,y1,z1)],"8d6155",(0,0,side))
        p.timber((-1.088,1.798,side*.756),(1.088,1.798,side*.756),.058,.079,"a97a59")
    p.beam((-1.095,2.073,0),(1.095,2.073,0),.052,"986857",n=12)
    for x in (-.586,.586):
        p.timber((x,.070,.36),(x,.475,.36),.092,.090,CUFF)
    for z in (.261,.405):
        p.timber((-.711,.461,z),(.711,.461,z),.136,.064,"c6976c",face=(0,1,0))
    # A diagonal wooden emblem suggests the current direction of the river.
    p.timber((-.210,1.582,-.540),(.214,1.582,-.540),.165,.036,BLUE)
    p.grain(0)
    for y in (1.562,1.591,1.620):
        p.beam((-.120,y,-.561),(-.032,y+.013,-.561),.007,LINEN,n=6)
        p.beam((-.032,y+.013,-.561),(.100,y-.001,-.561),.007,LINEN,n=6)
    return p


def build():
    scene=bpy.data.scenes.new("Liqiao and the north bank")
    bpy.context.window.scene=scene
    pigment=bpy.data.materials.new("Harbor pigment")
    pigment.use_nodes=True
    color=pigment.node_tree.nodes.new("ShaderNodeVertexColor")
    color.layer_name="Pigment"
    surface=next(n for n in pigment.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
    pigment.node_tree.links.new(color.outputs["Color"],surface.inputs["Base Color"])

    actor=bpy.data.objects.new("Liqiao",None)
    scene.collection.objects.link(actor)
    nodes=[]
    for part,pivot in ((body(),(0,.51,0)),(head(),(0,.753,0)),
                        (arm(-1),(-.195,.654,.010)),(arm(1),(.195,.654,.010)),
                        (foot(-1),(-.110,.013,.034)),(foot(1),(.110,.013,.034)),
                        (tail(),(0,.424,.126))):
        part.pivot=pivot
        nodes.append(part.mesh(scene,actor,pigment))

    roof=bpy.data.objects.new("ResidentShelter",None)
    scene.collection.objects.link(roof)
    cabin=shelter().mesh(scene,roof,pigment)
    roof.location.x=2.9
    bpy.data.libraries.write(str(ROOT/"ArtSource/NorthBankResident.blend"),{scene},compress=True)
    roof.location.x=0

    for root,parts in ((actor,nodes),(roof,[cabin])):
        bpy.ops.object.select_all(action="DESELECT")
        root.select_set(True)
        bpy.context.view_layer.objects.active=root
        total=0
        for obj in parts:
            mirror_mesh(obj.data)
            obj.location.x = -obj.location.x
            obj.select_set(True)
            obj.data.calc_loop_triangles()
            total += len(obj.data.loop_triangles)
        bpy.ops.export_scene.fbx(filepath=str(ROOT/"Assets/_Game/Resources/HarborArt"/(root.name+".fbx")),
            use_selection=True,object_types={"EMPTY","MESH"},axis_forward="-Z",axis_up="Y",
            apply_scale_options="FBX_SCALE_ALL",colors_type="SRGB",prioritize_active_color=True,bake_anim=False)
        print(f"SPROUT_RESIDENT_MODEL asset={root.name} triangles={total}")


if __name__=="__main__":
    build()
