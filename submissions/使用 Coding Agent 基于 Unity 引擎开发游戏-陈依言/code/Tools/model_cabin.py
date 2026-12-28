"""Model the cutaway cottage and two movable pieces in the harbor palette."""

from math import cos, pi, sin
from pathlib import Path
from random import Random
from runpy import run_path
import json

import bpy

ROOT = Path(__file__).resolve().parents[1]
workshop = run_path(str(ROOT / "Tools/model_cottage_detail.py"))
House, mirror_for_unity = workshop["House"], workshop["mirror_for_unity"]
unity = workshop["unity"]
WOOD, PLASTER = workshop["WOOD"], workshop["PLASTER"]
CLOTH = 4  # Linen in the shared cottage surface atlas.
HONEY, GOLD = "9f7052", "bd9565"
TEAL, BLUE, INK = "567a77", "50738a", "314752"
LINEN, CLAY, IVORY = "e7d1ac", "af6751", "f4e3bd"
FLOOR = ("c4a076", "caa67d", "bd966e", "d0aa7d", "b98f68", "c09b73")


def shell(layout):
    low, high = layout["min"], layout["max"]
    left, right, front, back = low["x"], high["x"], low["y"], high["y"]
    p = House("CabinShell")
    p.grain(WOOD, (1, 0, 0))
    p.box((0, -.145, (front + back) / 2), (5.95, .245, 4.85), "886957", .069)
    rng = Random(171)
    rows = 19
    for row in range(rows):
        z = front + (back-front) * (row+.5) / rows
        splits = [left, left + 1.1 + rng.random()*.94, -.12 + rng.uniform(-.31, .32),
                  1.28 + rng.uniform(-.40, .39), right]
        for a, b in zip(splits, splits[1:]):
            p.box(((a + b) / 2, -.020, z), (b-a-.010, .040, (back-front)/rows-.009),
                  rng.choice(FLOOR), .007)

    p.grain(PLASTER)
    p.box((left-.090, 1.12, .10), (.185, 2.24, 4.62), "d9be9a", .022)
    # The back wall has an open window framed by hand-painted timber.
    p.box((0, .465, back+.095), (5.88, .93, .19), "dac3a1", .022)
    p.box((0, 2.025, back+.095), (5.88, .43, .19), "d9be9a", .022)
    for a, b in ((left-.09, -.76), (1.03, right+.09)):
        p.box(((a+b)/2, 1.37, back+.095), (b-a, .88, .19), "ddc7a8", .018)

    for k in range(22):
        x = left + (right-left)*(k+.5)/22
        p.timber((x,.041,back-.027),(x,.73,back-.027),.237,.045,
                 ("72938a","78978a","819e8e","75968a")[k%4],face=(0,0,1))
    for k in range(18):
        z = front + (back-front)*(k+.5)/18
        p.timber((left+.034,.04,z),(left+.034,.72,z),.226,.049,
                 ("799789","78988b","819e8e")[k%3],face=(1,0,0))
    for y, band in ((.064,.105),(.78,.106),(2.235,.106)):
        p.timber((left,y,back-.08),(right,y,back-.08),band,.104,HONEY)
        p.timber((left+.091,y,front),(left+.091,y,back),band,.106,HONEY,face=(1,0,0))

    # Front and right rails are cut down to let the camera look into the room.
    p.timber((left,-.01,front-.045),(-.63,-.01,front-.045),.116,.142,HONEY)
    p.timber((.63,-.01,front-.045),(right,-.01,front-.045),.116,.142,HONEY)
    p.timber((right+.038,-.01,front),(right+.038,-.01,back),.116,.142,HONEY,face=(1,0,0))
    p.timber((-.59,.033,front-.10),(.59,.033,front-.10),.242,.094,GOLD,face=(0,1,0))
    return p


def window():
    p = House("CabinWindow")
    z = 2.37
    p.grain(0)
    p.box((.135,1.38,z+.14),(1.75,.84,.061),"bad9d7",.025)
    # Distant hills through the translucent color of the window panes.
    for j, hill in enumerate((
        [(-.71,1.18),(1.0,1.20),(1.0,1.57),(.52,1.65),(-.04,1.67),(-.72,1.53)],
        [(-.71,1.00),(1.0,1.00),(1.0,1.44),(.54,1.38),(.18,1.50),(-.40,1.55),(-.71,1.39)]
    )):
        p.panel([(x,y,z+.095-j*.003) for x,y in hill],("a7c6bd","82aea7")[j],(0,0,-1))
    p.ell((.66,1.64,z+.082),(.098,.098,.013),"f5e9b7",16,9)
    for x in (-.80,.13,1.07):
        p.timber((x,.949,z-.043),(x,1.82,z-.043),.084,.105,GOLD)
    for y in (.94,1.38,1.823):
        p.timber((-.83,y,z-.05),(1.10,y,z-.05),.083,.109,GOLD)
    p.box((.135,.909,z-.071),(2.05,.083,.286),"cfa46f",.026)
    p.timber((-.89,1.884,z-.119),(1.14,1.884,z-.119),.045,.055,"966d55")
    for side in (-1,1):
        x = .13 + .883 * side
        for i in range(5):
            d = i*.065
            p.timber((x+side*d,1.85,z-.13+.014*(i%2)),(x+side*d*.52,1.205-d*.23,z-.20),
                     .081,.038,(LINEN,"dac49f","efdfbf")[i%3],material=CLOTH)
        p.ell((x+side*.09,1.29,z-.221),(.100,.027,.042),"9e7857",10,5)
    return p


def bed():
    p = House("CabinBed")
    for x in (-.397,.397):
        for z in (-.697,.697):
            p.timber((x,.025,z),(x,.74 if z>0 else .38,z),.097,.118,HONEY)
        p.timber((x,.26,-.77),(x,.26,.77),.116,.14,HONEY,face=(1,0,0))
    p.box((0,.52,.741),(.93,.327,.099),HONEY,.045)
    p.timber((-.453,.69,.749),(.453,.69,.749),.071,.137,GOLD)
    p.grain(CLOTH)
    p.box((0,.365,0),(.85,.195,1.49),LINEN,.091)
    p.box((0,.474,-.149),(.938,.134,1.188),BLUE,.054)
    p.box((0,.485,.409),(.699,.143,.372),IVORY,.066)
    for row in range(10):
        for column in range(7):
            x=(column-3)*.119
            z=-.705+row*.111
            color=("648698","6c90a0","547485","7799a4")[(column+3*row)%4]
            p.box((x,.539,z),(.112,.023,.104),color,.012)
            if (column+row)%3 == 0:
                p.panel([(x-.035,.554,z),(x,.554,z+.031),(x+.035,.554,z),(x,.554,z-.031)],
                        "b8bdab",(0,1,0))
    return p


def chest():
    p = House("CabinChest")
    p.box((0,.301,0),(.595,.523,.547),HONEY,.053)
    p.box((0,.565,0),(.625,.103,.591),GOLD,.034)
    for x in (-.238,.238):
        p.timber((x,.07,-.29),(x,.58,-.29),.050,.035,TEAL)
    p.grain(0)
    p.box((0,.433,-.282),(.103,.097,.033),"bf9761",.014)
    p.ell((0,.42,-.309),(.015,.028,.008),"62473c",8,4)
    return p


def dresser():
    p = House("CabinDresser")
    for x in (-.69,.69):
        p.box((x,.733,0),(.094,1.40,.600),HONEY,.030)
    p.box((0,.727,.245),(1.41,1.33,.073),"b38967",.027)
    for y in (.145,.645,1.09,1.425):
        p.box((0,y,0),(1.45,.082,.61),GOLD,.028)
    for x in (-.34,.34):
        p.box((x,.365,-.294),(.635,.372,.085),TEAL,.018)
        p.timber((x-.262,.198,-.345),(x-.262,.54,-.345),.039,.032,"9daf99")
        p.ell((x+.108,.38,-.365),(.04,.040,.029),"cda36a",9,4)
    for i, (width,height,tint) in enumerate((
        (.090,.31,"b17558"),(.118,.28,TEAL),(.091,.33,IVORY),(.084,.29,BLUE),(.077,.29,"a87459")
    )):
        x=-.55+i*.101
        p.grain(CLOTH)
        p.box((x,.692+height/2,-.126),(width,height,.26),tint,.008)
        for y in (.749,.699+height-.066):
            p.timber((x-width*.39,y,-.259),(x+width*.39,y,-.259),.012,.009,"d1ab79")
    p.grain(0)
    for x, y, tint in ((.19,.79,"c5a080"),(.45,.82,"7a9e98"),(-.46,1.24,"b1b6a0"),(-.15,1.24,"a8896e")):
        p.ell((x,y,-.13),(.109,.104,.098),tint,16,8)
        p.box((x,y+.097,-.13),(.144,.044,.128),GOLD,.015)
    p.grain(CLOTH)
    p.box((.11,1.154,-.126),(.324,.090,.276),BLUE,.024)
    p.box((.13,1.228,-.126),(.273,.055,.245),LINEN,.020)
    return p


def stove():
    p = House("CabinStove")
    p.grain(PLASTER)
    p.box((0,.08,0),(.652,.13,.730),"887b6c",.043)
    p.grain(0)
    for x in (-.224,.224):
        for z in (-.24,.24):
            p.beam((x,.123,z),(x*.88,.269,z*.88),.045,INK,.062,n=8)
    p.box((0,.484,0),(.555,.466,.567),"3e5359",.051)
    p.box((0,.728,0),(.619,.086,.641),"667676",.041)
    p.box((0,.463,-.291),(.403,.290,.050),"67665c",.033)
    p.box((0,.467,-.323),(.291,.202,.022),"a75f43",.023)
    for i in range(4):
        x=-.108+i*.071
        p.beam((x,.370,-.345),(x,.554,-.345),.011,"444746",n=7)
        p.ell((x,.458+.025*sin(i*4),-.346),(.029,.054,.014),"d18c5b",11,6)
    p.beam((0,.778,.205),(0,2.06,.205),.090,INK,n=16)
    p.beam((0,2.06,.205),(0,2.06,.355),.094,INK,n=16)
    p.beam((-.10,.765,.05),(-.12,.865,.05),.051,"aa8256",.042,n=12)
    p.ell((-.108,.869,.05),(.113,.077,.110),"b17558",15,7)
    return p


def add_lamp():
    p = House("CabinLamp")
    p.grain(0)
    p.ell((0,.023,0),(.115,.028,.100),"ae7755",17,7)
    p.beam((0,.030,0),(0,.217,0),.022,GOLD,n=11)
    p.profile([(cos(2*pi*i/20),sin(2*pi*i/20)) for i in range(20)],
              [(0,.141,0,.104,.104),(0,.151,0,.123,.123),
               (0,.302,0,.064,.064),(0,.321,0,.055,.055)],"f0cc86")
    return p


def rug():
    p=House("CabinRug")
    p.grain(CLOTH)
    p.box((.27,.013,-.38),(1.64,.018,1.29),"798f8c",.008)
    for j in range(5):
        z=-.96+j*.29
        p.panel([(-.497,.027,z),(1.027,.027,z),
                 (1.027,.027,z+.104),(-.497,.027,z+.104)],("d4bf9d","a4aba0","b0b8a7")[j%3],(0,1,0))
    for x in (-.487,1.018):
        for k in range(20):
            z=-1.001+k*.065
            p.timber((x,.037,z),(x+(.062 if x>0 else -.062),.036,z),
                     .010,.010,"ddccb1",face=(0,1,0),material=CLOTH)
    return p


def chair():
    p=House("CabinChair")
    for x in (-.251,.251):
        for z in (-.241,.241):
            tall = z > 0
            p.timber((x,.018,z*.97),(x,.867 if tall else .479,z),.082,.083,HONEY)
        p.timber((x,.423,-.273),(x,.444,.253),.083,.070,GOLD,face=(1,0,0))
        p.timber((x,.618,-.213),(x,.65,.259),.111,.056,GOLD)
        p.timber((x,.193,-.249),(x,.234,.242),.041,.049,HONEY)
    p.box((0,.451,0),(.605,.091,.571),GOLD,.028)
    p.grain(CLOTH)
    p.box((0,.533,-.013),(.518,.139,.523),TEAL,.071)
    p.box((0,.726,.252),(.479,.351,.103),"7d9c94",.050)
    p.panel([(-.109,.583,-.115),(0,.592,-.040),(.109,.583,-.115),(0,.583,-.213)],"bdc3a7",(0,1,0))
    return p


def table():
    p=House("CabinTeaTable")
    for x in (-.417,.417):
        for z in (-.265,.265):
            p.timber((x*1.05,.025,z*1.07),(x,.527,z),.092,.090,TEAL)
        p.timber((x,.179,-.279),(x,.179,.281),.073,.061,TEAL)
    p.timber((-.427,.221,.212),(.427,.221,.212),.091,.059,TEAL)
    for z,tint in zip((-.248,-.083,.083,.248),FLOOR):
        p.timber((-.585,.524,z),(.585,.524,z),.163,.092,tint,face=(0,1,0))
    p.grain(CLOTH)
    p.box((.143,.581,-.026),(.589,.018,.439),IVORY,.008)
    p.grain(0)
    p.ell((-.117,.633,-.116),(.137,.079,.098),"9e7358",18,8)
    p.ell((-.117,.71,-.116),(.105,.035,.078),"bc9672",15,7)
    p.ell((-.117,.746,-.116),(.031,.025,.025),GOLD,10,6)
    p.beam((-.232,.631,-.117),(-.302,.674,-.125),.033,"a57d62",.018,n=9)
    for x,z in ((.216,.108),(.316,-.147)):
        p.ell((x,.582,z),(.084,.018,.076),"91afa7",14,6)
        p.profile([(cos(2*pi*i/14),sin(2*pi*i/14)) for i in range(14)],
                  [(x,.598,z,.041,.042),(x,.655,z,.055,.050),(x,.665,z,.053,.049)],"b3c8b8")
        p.ell((x,.656,z),(.039,.006,.040),"8d6b58",12,6)
    return p


def main():
    layout=json.loads((ROOT/"Assets/_Game/Resources/CottageLayout.json").read_text(encoding="utf-8"))
    scene=bpy.data.scenes.new("Cutaway cottage")
    bpy.context.window.scene=scene
    pigment=bpy.data.materials.new("Painted cabin pigment")
    pigment.use_nodes=True
    node=pigment.node_tree.nodes.new("ShaderNodeVertexColor")
    node.layer_name="Pigment"
    surface=next(n for n in pigment.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
    pigment.node_tree.links.new(node.outputs["Color"],surface.inputs["Base Color"])

    parts=[(shell(layout),(0,0,0)),(window(),(0,0,0)),(rug(),(0,0,0))]
    fixtures={p["id"]:p for p in layout["fixtures"]}
    for name, factory in (("Bed",bed),("Chest",chest),("Dresser",dresser),("Stove",stove)):
        at=fixtures[name]["center"]
        parts.append((factory(),(at["x"],0,at["y"])))
    lp=layout["lamp"]["position"]
    parts.append((add_lamp(),(lp["x"],lp["y"],lp["z"])))
    groups=(("CabinInterior",parts),("CabinChair",[(chair(),(0,0,0))]),("CabinTeaTable",[(table(),(0,0,0))]))
    roots=[]
    for number,(name,group) in enumerate(groups):
        root=bpy.data.objects.new(name,None)
        scene.collection.objects.link(root)
        nodes=[]
        for part,where in group:
            node=part.mesh(scene,root,pigment)
            node.location=unity(where)
            nodes.append(node)
        root.location.x=number*6.3
        roots.append((root,nodes))

    bpy.data.libraries.write(str(ROOT/"ArtSource/CabinInterior.blend"),{scene},compress=True)
    for root,nodes in roots:
        root.location.x=0
        bpy.ops.object.select_all(action="DESELECT")
        root.select_set(True)
        count=0
        for obj in nodes:
            mirror_for_unity(obj.data)
            obj.location.x=-obj.location.x
            obj.select_set(True)
            obj.data.calc_loop_triangles()
            count+=len(obj.data.loop_triangles)
        bpy.context.view_layer.objects.active=root
        bpy.ops.export_scene.fbx(filepath=str(ROOT/"Assets/_Game/Resources/HarborArt"/(root.name+".fbx")),
            use_selection=True,object_types={"EMPTY","MESH"},axis_forward="-Z",axis_up="Y",
            apply_scale_options="FBX_SCALE_ALL",colors_type="SRGB",prioritize_active_color=True,bake_anim=False)
        print(f"SPROUT_CABIN_MESH {root.name} triangles={count}")


if __name__=="__main__":
    main()
