"""Build the painted dairy yard, its cow and the milk vessels in Unity metres."""
from math import cos, pi, sin, sqrt
from pathlib import Path
from random import Random
from runpy import run_path

import bpy

ROOT = Path(__file__).resolve().parents[1]
shared = run_path(str(ROOT / "Tools/model_cottage_detail.py"))
House, unity = shared["House"], shared["unity"]
WOOD, CLAY = shared["WOOD"], shared["CLAY"]
mirror = shared["mirror_for_unity"]

CREAM, COCOA, PINK = "eed9bc", "695764", "e5a69a"
IVORY, INK, GOLD = "f7e8bb", "3d353b", "d4a362"
TEAL, BROWN, BOARD = "5e8489", "98745c", "b78d68"


def circle(n):
    return [(cos(i * 2 * pi / n), sin(i * 2 * pi / n)) for i in range(n)]


def color(code):
    return tuple(int(code[i:i+2], 16) / 255 for i in (0, 2, 4))


def mix(a, b, fraction):
    return [u + (v-u) * fraction for u, v in zip(a, b)]


def smooth(value):
    x = min(1, max(0, value))
    return x*x*(3-2*x)


class Coat(House):
    """Continuous painted spots on the coat's original surface."""
    def __init__(self, name, center, scale, marks, palette, n=28, rings=14):
        super().__init__(name)
        x,y,z = center
        sx,sy,sz = scale
        levels = []
        for i in range(rings+1):
            a = -pi/2 + i*pi/rings
            belt = max(.022, cos(a))
            levels.append((x, y+sy*sin(a), z+.036*sin(a), sx*belt*(1+.07*sin(a)), sz*belt))
        self.profile(circle(n), levels, palette[0], True)
        self.marked_vertices = len(self.verts)
        self.marks = marks
        self.palette = [color(c) for c in palette]
        self.low = y-sy
        self.height = 2*sy

    def mesh(self, scene, parent, material):
        obj = super().mesh(scene, parent, material)
        mesh = obj.data
        pigment = mesh.color_attributes["Pigment"].data
        for loop in mesh.loops:
            if loop.vertex_index >= self.marked_vertices:
                continue
            bx, bz, y = mesh.vertices[loop.vertex_index].co
            x,z = bx,-bz
            height = (y-self.low)/self.height
            mottled = .5 + .5*sin(x*31 + y*18 + cos(z*42)*.66)*cos(z*16+y*10)
            hide = mix(self.palette[1], self.palette[0], min(1, .61+height*.38+mottled*.08))
            spot = 0
            for cx, cy, cz, rx, ry, rz in self.marks:
                edge = sqrt(((x-cx)/rx)**2 + ((y-cy)/ry)**2 + ((z-cz)/rz)**2)
                edge += .105*sin(x*17+z*23)*cos(y*22-z*8)
                spot = max(spot, smooth((1.01 - edge) * 4.5))
            dark = mix(self.palette[2], self.palette[3], min(1, height*.79+mottled*.18))
            pigment[loop.index].color_srgb = (*mix(hide, dark, spot), 1)
        return obj


def body():
    p = Coat("CowBody",(0,.035,.02),(.351,.298,.573),
             [(-.307,.08,-.14,.195,.273,.26),(.280,.077,.229,.205,.292,.288),
              (.035,.280,.30,.229,.207,.230),(-.225,-.053,.41,.197,.188,.203)],
             (CREAM,"caa786","675462","9f7978"))
    p.pivot = (0,.650,0)
    p.ell((0,-.210,.237),(.146,.089,.138),"dea293",16,7)
    for x in (-.069,.069):
        for z in (.168,.285):
            p.beam((x,-.244,z),(x,-.312,z),.025,"d39387",.018,n=9)
    p.ell((0,.014,-.410),(.228,.135,.155),"bfa287",20,8)
    p.disk((0,-.091,-.517),.203,.043,.092,TEAL,23)
    p.ell((0,-.150,-.610),(.062,.049,.045),GOLD,14,7)
    p.beam((-.033,-.172,-.637),(.033,-.172,-.637),.008,"9b694b",n=7)
    return p


def head():
    p = Coat("CowHead",(0,.125,-.028),(.318,.270,.277),
             [(-.226,.205,-.160,.168,.231,.214),(.267,.242,.079,.173,.169,.158)],
             (CREAM,"d5ae99","6d5866","ad7a7e"),30,15)
    p.pivot=(0,.800,-.454)
    p.ell((0,.015,-.243),(.238,.119,.153),PINK,24,11)
    p.ell((0,.077,-.330),(.140,.046,.060),"efb5a7",18,8)
    p.beam((-.054,-.056,-.367),(.058,-.059,-.368),.0055,"b67577",n=8)
    for side in (-1,1):
        x=side*.168
        p.ell((x,.158,-.218),(.069,.083,.046),"855c61",16,9)
        p.ell((x + .005,.157,-.250),(.045,.059,.028),INK,18,10)
        p.ell((x - .013,.181,-.272),(.017,.019,.008),IVORY,11,7)
        p.ell((x+.013,.135,-.271),(.009,.010,.005),"b08c89",9,5)
        p.beam((x-side*.046,.245,-.211),(x+side*.039,.232,-.206),.008,"725463",n=8)
        p.ell((side*.105,.041,-.374),(.039,.024,.015),"a9696e",13,7)
        p.ell((side*.114,.027,-.380),(.019,.008,.007),"bb7978",9,5)
        a,b,c=(side*.185,.320,0),(side*.259,.414,-.010),(side*.244,.476,-.066)
        p.beam(a,b,.046,"d3a479",.034,n=11)
        p.beam(b,c,.033,IVORY,.013,n=11)
        p.ell(c,(.014,.017,.014),IVORY,9,5)
    p.ell((-.038,.355,-.129),(.158,.057,.125),"987280",17,8)
    p.beam((-.082,.367,-.137),(-.116,.415,-.150),.044,"9e7988",.013,n=9)
    p.beam((.020,.366,-.161),(.073,.399,-.176),.039,"b0868c",.010,n=9)
    return p


def ear(side):
    p=House("CowEarL" if side<0 else "CowEarR")
    p.pivot=(side*.265,.185,.017)
    p.ell((side*.096,-.022,.014),(.152,.065,.075),COCOA,17,8)
    p.ell((side*.111,-.014,-.045),(.109,.044,.022),"d8968b",15,7)
    p.ell((side*.166,-.016,-.055),(.043,.022,.014),"eeb5a1",12,6)
    return p


def leg(front, side):
    p=House("Cow"+("Front" if front else "Back")+("L" if side<0 else "R"))
    p.pivot=(side*(.216 if front else .235),.355,-.319 if front else .312)
    p.profile(circle(16),[(0,-.300,.005,.066,.075),
        (side*.003,-.198,.019,.076,.086),(-side*.014,-.062,.023,.096,.112),
        (-side*.030,.032,.011,.110,.107),
        (-side*.048,.118,.002,.114,.116),
        (-side*.062,.193,-.003,.100,.104),
        (-side*.071,.241,-.006,.064,.073)],"ddbd9f" if front else "c5a297",True)
    p.profile(circle(16),[(.002,-.347,-.018,.071,.087),(0,-.332,-.022,.083,.104),
        (0,-.276,-.009,.083,.098),(0,-.254,.006,.068,.078)],"594953",True)
    p.beam((0,-.335,-.122),(0,-.293,-.113),.005,"887078",n=7)
    return p


def tail():
    p=House("CowTail")
    p.pivot=(0,.728,.544)
    points=[(0,.010,0),(.042,-.042,.089),(.078,-.130,.146),(.091,-.233,.161)]
    for a,b in zip(points,points[1:]):
        p.beam(a,b,.037,"b59283",.030,n=10)
    p.ell((.096,-.255,.166),(.059,.085,.056),COCOA,15,8)
    p.beam((.105,-.263,.164),(.125,-.349,.156),.030,COCOA,.006,n=8)
    return p


def rails(p):
    for z in (-1.22,1.22):
        for y in (.19,.39):
            p.timber((-1.74,y,z),(1.74,y,z),.074,.059,BOARD)
        for x in (-1.76,-.57,.63,1.76):
            p.timber((x,.015,z),(x,.53,z),.100,.095,BROWN)
    for x in (-1.78,1.78):
        for y in (.19,.39):
            p.timber((x,y,-1.18),(x,y,1.18),.070,.055,BOARD,face=(1,0,0))
        for z in (-.42,.39):
            p.timber((x,.015,z),(x,.51,z),.088,.088,BROWN)
    p.timber((1.79,.205,-.17),(1.79,.414,.31),.049,.061,BROWN,face=(1,0,0))
    p.timber((1.82,.058,.51),(1.82,.591,.51),.115,.112,BROWN)
    p.timber((1.80,.531,.48),(1.80,.531,.69),.149,.073,TEAL,face=(1,0,0))


def shed():
    p=House("PastureShelter")
    for x in (-1.64,-.27):
        for z in (-.80,.80):
            p.grain(3)
            p.box((x,.053,z),(.23,.104,.22),"a89a8d",.035)
            p.timber((x,.09,z),(x,1.58,z),.102,.128,BROWN)
    for z in (-.83,.83):
        p.timber((-1.78,1.54,z),(-.12,1.54,z),.119,.101,BOARD)
        for x,sign in ((-1.62,1),(-.28,-1)):
            p.timber((x,1.22,z),(x+sign*.27,1.50,z),.075,.068,BROWN)
    for x in (-1.68,-.21):
        for side in (-1,1):
            p.timber((x,2.01,0),(x,1.57,side*.93),.101,.108,BOARD,face=(1,0,0))

    p.grain(WOOD,(0,0,1))
    for i in range(7):
        x=-1.60+i*.198
        p.box((x,.035,0),(.188,.070,1.66),("b4916e","ab8868","bd9b78")[i%3],.010)
    for i in range(6):
        z=-.76+i*.294
        p.timber((-1.68,.160,z),(-1.68,1.52,z),.276,.059,("956e56","aa8266","b68e6b")[i%3],face=(1,0,0))

    # Staggered painted roof boards share a continuous backing and raised overlaps.
    def roof_pt(x,z,offset=0):
        return (x, 1.99-abs(z)*.465+offset, z)
    for side in (-1,1):
        p.grain(WOOD,(1,0,0))
        p.panel([roof_pt(-1.86,0),roof_pt(.09,0),roof_pt(.09,1.04*side),
                 roof_pt(-1.86,1.04*side)],"5e6d72",(0,1,side*.465))
        for i in range(5):
            lower=(i+1)*.208
            upper=max(0, i*.208-.034)
            for j in range(7):
                a=-1.86+j*.31-(i%2)*.149
                b=min(.09,a+.303)
                a=max(a,-1.86)
                if b-a<.047:
                    continue
                tint=("748a91","697d87","80959a","6e8490")[(i+2*j+side)%4]
                p.panel([roof_pt(a,upper*side,.021),roof_pt(b,upper*side,.021),
                         roof_pt(b,lower*side,.050),roof_pt(a,lower*side,.050)],tint,(0,1,side*.465))
                p.panel([roof_pt(a,lower*side,.050),roof_pt(b,lower*side,.050),
                         roof_pt(b,lower*side,.017),roof_pt(a,lower*side,.017)],"62727a",(0,0,side))
        p.timber(roof_pt(-1.85,side*1.04,.025),roof_pt(.11,side*1.04,.025),.091,.083,"a98568")
    p.timber((-1.89,2.040,0),(.13,2.040,0),.091,.095,"84969a",face=(0,1,0))
    return p


def barn_yard():
    p=House("PastureRailAndShelf")
    rails(p)
    for z in (.41,1.10):
        p.timber((1.54,.04,z),(1.54,.62,z),.088,.094,BROWN)
    p.timber((1.54,.615,.36),(1.54,.615,1.15),.31,.071,"ca9c74",face=(0,1,0))
    for z in (-.43,.05):
        p.timber((-.91,.043,z),(-.91,.289,z),.071,.066,BROWN)
        p.timber((-.41,.043,z),(-.41,.289,z),.071,.066,BROWN)
    p.grain(WOOD,(0,0,1))
    p.box((-.66,.214,-.19),(.61,.084,.61),"b68c62",.02)
    for x in (-.95,-.372):
        p.timber((x,.286,-.51),(x,.286,.13),.123,.055,BOARD,face=(1,0,0))
    for z in (-.495,.113):
        p.timber((-.96,.287,z),(-.365,.287,z),.123,.055,BOARD)
    rng=Random(408)
    for i in range(18):
        x,z=rng.uniform(-1.39,-.52),rng.uniform(.43,.69)
        p.grain(0)
        p.ell((x,.045,z),(.057,rng.uniform(.025,.058),.043),"b6a27e",8,4,False)
    return p


def hay():
    p=House("PastureHay")
    rng=Random(212)
    p.box((-.667,.29,-.193),(.48,.079,.50),"c1a674",.031)
    for i in range(25):
        x,z=rng.uniform(-.85,-.47),rng.uniform(-.405,.01)
        p.beam((x,.333,z),(x+rng.uniform(-.042,.057),rng.uniform(.35,.40),z+.045),
               .006,("dac38a","c3a764","b99c64")[i%3],.003,n=5)
    return p


def plot():
    p=House("PasturePlanBoard")
    for z in (.17,.86):
        p.timber((1.74,.02,z),(1.74,.94,z),.124,.118,BROWN)
    for i,z in enumerate((.23,.43,.63,.83)):
        p.timber((1.77,.81,z),(1.77,1.02,z),.187,.074,("a98c70","bd9d7a")[i%2],face=(1,0,0))
    p.grain(0)
    p.ell((1.814,.918,.520),(.036,.079,.140),IVORY,17,8)
    p.ell((1.843,.869,.517),(.020,.038,.092),PINK,14,7)
    for side in (-1,1):
        p.ell((1.844,.931,.520+side*.055),(.009,.012,.012),INK,9,5)
        p.beam((1.815,.963,.520+side*.08),(1.815,1.005,.520+side*.108),.012,GOLD,n=7)
    for i in range(4):
        p.timber((.61,.04+i*.053,.61),(.98,.041+i*.053,.69),.047,.421,BOARD,face=(0,1,0))
    return p


def bottle():
    p=House("MilkBottle")
    p.profile(circle(21),[(0,.014,0,.064,.049),(0,.021,0,.074,.060),(0,.146,0,.071,.057),
                          (0,.176,0,.046,.042),(0,.212,0,.036,.034)],"eadaa9",True)
    p.disk((0,.217,0),.042,.011,.040,TEAL,21)
    p.panel([(-.048,.058,-.056),(.048,.058,-.056),(.043,.133,-.057),
             (-.043,.133,-.057)],"f6e8ce",(0,0,-1))
    p.ell((0,.099,-.060),(.015,.020,.004),TEAL,12,7)
    return p


def berry_cup():
    p=House("BerryCup")
    p.grain(CLAY)
    p.profile(circle(24),[(0,.007,0,.070,.070),(0,.018,0,.080,.080),
         (0,.054,0,.087,.087),(0,.193,0,.092,.092),(0,.204,0,.088,.088)],"e9cab0",True)
    p.disk((0,.202,0),.082,.014,.082,"deadbe",22)
    p.disk((0,.213,0),.064,.010,.063,"e8b8c0",22)
    p.beam((.042,.245,.001),(.080,.348,.013),.007,TEAL,n=8)
    p.ell((-.047,.230,-.064),(.033,.045,.027),"b96872",14,7)
    for i in range(4):
        a=2*pi*i/4
        p.beam((-.047,.268,-.064),(-.047+.026*cos(a),.277,-.064+.026*sin(a)),.007,"75856e",.003,n=6)
    return p


def export(scene, material):
    roots=[]
    for i,(name,parts) in enumerate((
        ("PastureCow", [body(), head(), tail(), leg(True,-1), leg(True,1), leg(False,-1), leg(False,1), ear(-1), ear(1)]),
        ("PastureBarn", [barn_yard(),shed(),hay()]),
        ("PasturePlan", [plot()]), ("FarmMilkBottle", [bottle()]), ("StrawberryMilkCup", [berry_cup()]),
    )):
        root=bpy.data.objects.new(name,None)
        scene.collection.objects.link(root)
        nodes=[]
        for part in parts:
            parent = next(node for node in nodes if node.name == "CowHead") if part.name.startswith("CowEar") else root
            nodes.append(part.mesh(scene,parent,material))
        root.location.x=i*4.2
        roots.append((root,nodes))

    bpy.data.libraries.write(str(ROOT/"ArtSource/DairyYard.blend"),{scene},compress=True)
    for root,nodes in roots:
        root.location=(0,0,0)
        bpy.ops.object.select_all(action="DESELECT")
        for obj in [root,*nodes]:
            obj.select_set(True)
        bpy.context.view_layer.objects.active=root
        triangles=0
        for mesh in nodes:
            mirror(mesh.data)
            mesh.location.x=-mesh.location.x
            mesh.data.calc_loop_triangles()
            triangles += len(mesh.data.loop_triangles)
        bpy.ops.export_scene.fbx(filepath=str(ROOT/"Assets/_Game/Resources/HarborArt"/(root.name+".fbx")),
            use_selection=True,object_types={"EMPTY","MESH"},axis_forward="-Z",axis_up="Y",
            apply_scale_options="FBX_SCALE_ALL",colors_type="SRGB",prioritize_active_color=True,bake_anim=False)
        print(f"SPROUT_DAIRY_MODEL asset={root.name} triangles={triangles}")


def build():
    scene=bpy.data.scenes.new("Dairy yard")
    bpy.context.window.scene=scene
    pigment=bpy.data.materials.new("Harbor pigment")
    pigment.use_nodes=True
    color_node=pigment.node_tree.nodes.new("ShaderNodeVertexColor")
    color_node.layer_name="Pigment"
    surface=next(node for node in pigment.node_tree.nodes if node.type == "BSDF_PRINCIPLED")
    pigment.node_tree.links.new(color_node.outputs["Color"],surface.inputs["Base Color"])
    export(scene,pigment)


if __name__=="__main__":
    build()
