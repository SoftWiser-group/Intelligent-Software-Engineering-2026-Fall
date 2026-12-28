"""Original Sprout Harbor assets. Run with Blender MCP inside Blender 5.1."""
from pathlib import Path
from runpy import run_path
from math import cos, sin, pi, sqrt
import bpy
import random
from mathutils import Vector, Matrix

ROOT = Path(__file__).resolve().parents[1]
GAME_ART = ROOT / "Assets/_Game/Resources/HarborArt"
SCENE = "Sprout Harbor Workshop"
def unity(p):
    x, y, z = p
    return (x, -z, y)

def srgb(hex_color):
    return tuple(int(hex_color[i:i+2],16)/255.0 for i in (0,2,4))+(1.0,)

class Part:
    def __init__(self, name, pivot=(0,0,0)):
        self.name, self.pivot = name, pivot
        self.verts, self.faces, self.tints, self.soft = [], [], [], []

    def face(self, ids, col, soft=False):
        self.faces.append(tuple(ids)); self.tints.append(col); self.soft.append(soft)

    def profile(self, points, levels, col, soft=False):
        start=len(self.verts); count=len(points)
        for cx,cy,cz,rx,rz in levels:
            self.verts.extend(unity((cx+x*rx, cy, cz+z*rz)) for x,z in points)
        self.face(range(start,start+count),col)
        for j in range(len(levels)-1):
            low=start+j*count; top=low+count
            for i in range(count):
                k=(i+1)%count
                self.face((low+i,top+i,top+k,low+k),col,soft)
        end=start+(len(levels)-1)*count
        self.face(reversed(range(end,end+count)),col)

    def disk(self, at, rx, ry, rz, col, sides=16, soft=True, top=.94):
        x,y,z=at; pts=[(cos(i*2*pi/sides),sin(i*2*pi/sides)) for i in range(sides)]
        self.profile(pts,[(x,y-ry,z,rx*.95,rz*.95),(x,y-ry*.78,z,rx,rz),(x,y+ry*.78,z,rx,rz),(x,y+ry,z,rx*top,rz*top)],col,soft)

    def ell(self, at, scale, col, n=14, rings=8, soft=True):
        x,y,z=at; rx,ry,rz=scale
        pts=[(cos(i*2*pi/n),sin(i*2*pi/n)) for i in range(n)]
        levels=[]
        for j in range(rings+1):
            angle=-pi/2+j*pi/rings; f=max(.012,cos(angle))
            levels.append((x,y+sin(angle)*ry,z,rx*f,rz*f))
        self.profile(pts,levels,col,soft)

    def box(self, at, dims, col, bevel=.04):
        x,y,z=at; a,b,c=[s*.5 for s in dims]; v=min(bevel,a*.45,b*.45,c*.45)
        pts=[(-a+v,-c),(a-v,-c),(a,-c+v),(a,c-v),(a-v,c),(-a+v,c),(-a,c-v),(-a,-c+v)]
        self.profile(pts,[(x,y-b,z,.97,.97),(x,y-b+v,z,1,1),(x,y+b-v,z,1,1),(x,y+b,z,.97,.97)],col)

    def beam(self, a, b, rad, col, rad2=None, n=8):
        start=Vector(unity(a)); end=Vector(unity(b)); direction=(end-start).normalized()
        ref=Vector((1,0,0)) if abs(direction.x)<.85 else Vector((0,1,0))
        u=direction.cross(ref).normalized(); v=direction.cross(u).normalized()
        begin=len(self.verts); rad2=rad if rad2 is None else rad2
        for origin,r in ((start,rad),(end,rad2)):
            for k in range(n):
                d=2*pi*k/n; self.verts.append(tuple(origin+r*(u*cos(d)+v*sin(d))))
        self.face(reversed(range(begin,begin+n)),col)
        self.face(range(begin+n,begin+2*n),col)
        for i in range(n):
            j=(i+1)%n;self.face((begin+i,begin+j,begin+n+j,begin+n+i),col,True)

    def mesh(self, scene, parent, mat):
        mesh=bpy.data.meshes.new(self.name);mesh.from_pydata(self.verts,[],self.faces);mesh.update()
        color=mesh.color_attributes.new(name="Pigment",type="BYTE_COLOR",domain="CORNER")
        for poly,tint,soft in zip(mesh.polygons,self.tints,self.soft):
            poly.use_smooth=soft
            for i in poly.loop_indices: color.data[i].color_srgb=srgb(tint)
        mesh.materials.append(mat); obj=bpy.data.objects.new(self.name,mesh)
        scene.collection.objects.link(obj);obj.parent=parent;obj.location=unity(self.pivot)
        return obj

class PortraitHead(Part):
    def __init__(self, name, pivot):
        super().__init__(name, pivot)
        self.portrait_role = 0
        self.portrait_roles = []
        self.corner_tints = {}
        self.skin_faces = range(0)

    def face(self, ids, col, soft=False):
        if not isinstance(col, str):
            self.corner_tints[len(self.faces)] = col
            col = col[0]
        super().face(ids, col, soft)
        self.portrait_roles.append(self.portrait_role)

    def bake_lighting(self, mesh, mirrored):
        portrait = run_path(str(ROOT / "Tools/model_farmer_portrait.py"))
        portrait["bake_normals"](mesh, self.skin_faces, portrait["normal_recipe_name"](), mirrored)

    def write_roles(self, mesh):
        if [len(face.vertices) for face in mesh.polygons] != [len(face) for face in self.faces]:
            raise ValueError("The tagged portrait must match the source head topology")
        if not mesh.uv_layers:
            mesh.uv_layers.new(name="BaseUV")
        roles = mesh.uv_layers.get("PortraitRole")
        if roles is None:
            roles = mesh.uv_layers.new(name="PortraitRole", do_init=False)
        if len(mesh.uv_layers) != 2 or mesh.uv_layers[1].name != roles.name:
            raise ValueError("PortraitRole must be the second UV layer")
        mesh.uv_layers.active_index = 0
        for face, role in zip(mesh.polygons, self.portrait_roles):
            for corner in face.loop_indices:
                roles.data[corner].uv = (role, 0)

    def mesh(self, scene, parent, mat):
        obj = super().mesh(scene, parent, mat)
        pigment = obj.data.color_attributes["Pigment"]
        for index, tints in self.corner_tints.items():
            for corner, color in zip(obj.data.polygons[index].loop_indices, tints, strict=True):
                pigment.data[corner].color_srgb = srgb(color)
        self.write_roles(obj.data)
        return obj


WOOD="966c47"; GOLD="d19b57"; CREAM="f6e7c1"; TEAL="39756b"; DARK="384a45"; LEAF="689148"
def straw_hat(head):
    head.portrait_role = 3
    # One continuous section from the inner brim up to the crown. Slightly
    # different angular offsets at adjacent rings lay the straw on a bias.
    def reed_stroke(corners, tint, strand, lean):
        # One tapered straw end inside the surface. The inlay and surrounding faces tile the
        # original quad, keeping the weave and its highlights on the same skin.
        if lean:
            corners = corners[1:] + corners[:1]
        a,b,c,d = corners
        va,vb,vc = (Vector(head.verts[k]) for k in (a,b,c))
        marks = []
        for along,across in ((.12,.13),(.46,.34),(.83,.12)):
            marks.append(len(head.verts))
            head.verts.append(tuple(va.lerp(vc,along).lerp(vb,across)))
        p,q,r = marks
        for ids in ((a,b,q,p),(b,c,r,q),(c,a,p,r),(a,c,d)):
            head.face(ids, tint, True)
        head.face((p,q,r), strand, True)

    wheat = ("deba7b", "ddba7a", "e2c184", "dbb777")
    reed = ("d8b174", "e1be80", "e5c68b", "dcb77a")
    plait = ("c29960", "e4bf80", "edcd92", "cda46b")
    checked = ("ad6e53", "b47759", "b87a5b", "ad7054")
    stitch = ("e7bf8a", "b57858", "ac6e54", "ae7154")
    # Horizontal radii and height are relative to the existing head pivot.
    # The side curl rises toward the ears while the brim still shades the eyes.
    rings = [
        (.221,.182,.202, .0, 0., ("af8958",)),
        (.359,.306,.185, .0, .55, ("c49c62", "c9a36b")),
        (.413,.350,.180, .0, 1., ("cda771", "c29c67")),
        (.424,.359,.184, .3, 1., ("b89261",)),
        (.427,.363,.192, .0, 1., plait),
        (.426,.362,.201,-.1, 1., plait),
        (.418,.356,.208, .3, 1., ("ecd09a","e3c18a")),
        (.408,.347,.207, .0, .9, ("c49d65",)),
        (.391,.335,.209, .5, .8, reed),
        (.374,.321,.213,-.1, .7, wheat),
        (.356,.306,.216, .5, .55, reed),
        (.337,.291,.221,-.1, .35, wheat),
        (.313,.273,.226, .5, .12, reed),
        (.300,.260,.230, .0, 0., ("c6a066",)),
        (.304,.265,.233, .0, 0., ("925c48",)),
        (.306,.267,.239, .0, 0., ("d39b70",)),
        (.304,.265,.245, .0, 0., stitch),
        (.301,.263,.267, .0, 0., checked),
        (.300,.261,.274, .0, 0., stitch),
        (.298,.259,.278, .0, 0., ("95624e",)),
        (.291,.254,.282, .0, 0., ("e7c98a",)),
        (.286,.249,.293, .5, 0., wheat),
        (.278,.242,.307,-.1, 0., reed),
        (.260,.229,.328, .5, 0., wheat),
        (.237,.210,.345,-.1, 0., reed),
        (.211,.186,.362, .5, 0., wheat),
        (.181,.156,.378,-.1, 0., reed),
        (.145,.124,.391, .5, 0., wheat),
        (.102,.088,.400,-.1, 0., reed),
        (.056,.048,.406, .5, 0., wheat),
        (.014,.012,.408, .0, 0., ("ead09a",)),
    ]
    count = 56
    previous = None
    for row,(rx,rz,y,bias,curl,palette) in enumerate(rings):
        current = []
        for i in range(count):
            angle = 2*pi*(i+bias)/count
            rise = curl*(.006 + .008*cos(2*angle + .12) - .005*sin(angle))
            # The oval crown sits slightly behind the centre of the brim.
            z = -.032 + .011*curl + rz*sin(angle)
            current.append(len(head.verts))
            head.verts.append(unity((rx*cos(angle), y+rise, z)))
        if previous is None:
            head.face(current, palette[0])
        else:
            for i in range(count):
                j = (i+1)%count
                tint = palette[(i+row//2)%len(palette)]
                # A single folded overlap interrupts the running stitches on the ribbon.
                if 15 <= row <= 18 and i in (7,8):
                    tint = "8c5946" if i == 7 else "c58b68"
                corners = (previous[i],current[i],current[j],previous[j])
                if row in (9,11,23,25,27) and (i+row)%4 == 1:
                    reed_stroke(corners,tint,"c29860" if i%3 else "efd59c",row%4 == 1)
                else:
                    head.face(corners,tint,True)
        previous = current
    head.face(reversed(previous), "e7c990")


def farmer_leg(side, label):
    hip = Part("FarmerLeg"+label, (side*.109,.445,0))
    shin = Part("FarmerShin"+label, (side*.109,.278,0))
    boot = Part("FarmerBoot"+label, (side*.109,.112,.018))
    hip.ell((0,-.10,0),(.088,.145,.098),"49736f")
    # The rounded canvas knee stays inside the trouser leg as the shin bends.
    shin.ell((0,-.014,.001),(.078,.081,.084),"49736f",14,8)

    def sections(part, rings):
        count = 14
        previous = None
        for y,z,rx,rz,tint in rings:
            current = []
            for i in range(count):
                angle = 2*pi*i/count
                current.append(len(part.verts))
                part.verts.append(unity((rx*cos(angle),y,z+rz*sin(angle))))
            if previous is None:
                part.face(current,tint)
            else:
                for i in range(count):
                    j = (i+1)%count
                    part.face((previous[i],current[i],current[j],previous[j]),tint,True)
            previous = current
        part.face(reversed(previous),rings[-1][-1])

    # A short shaft with a rolled leather binding. The taper continues past
    # the ankle pivot into the rounded shoe throat, even when the foot pitches.
    sections(shin, [
        (-.206,.018,.045,.050,"755941"),
        (-.191,.018,.067,.071,"805f45"),
        (-.164,.016,.077,.081,"896749"),
        (-.118,.011,.087,.094,"916d49"),
        (-.077,.008,.086,.091,"95724e"),
        (-.052,.005,.080,.084,"987550"),
        (-.044,.005,.084,.087,"785b43"),
        (-.036,.005,.085,.087,"ac8961"),
        (-.031,.005,.080,.083,"916e4d"),
    ])
    # The welt encircles the shoe at the original sole reference (y .072,
    # z .036). The leather vamp narrows into a joint centred on the ankle.
    sections(boot, [
        (-.082,.018,.041,.057,"655546"),
        (-.076,.018,.073,.111,"655546"),
        (-.061,.018,.097,.145,"685747"),
        (-.053,.014,.106,.157,"6a5848"),
        (-.037,.018,.106,.157,"695646"),
        (-.031,.018,.105,.156,"b08a5e"),
        (-.024,.017,.103,.153,"826147"),
        (-.013,.021,.102,.149,"936e4a"),
        ( .003,.024,.098,.141,"98744f"),
        ( .018,.019,.092,.124,"966f4b"),
        ( .035,.010,.082,.097,"906b48"),
        ( .049,.003,.072,.077,"876547"),
        ( .059,.000,.059,.060,"805f44"),
    ])
    return hip,shin,boot


def farmer_head():
    portrait = run_path(str(ROOT / "Tools/model_farmer_portrait.py"))
    head = PortraitHead("FarmerHead", (0, 1.14, 0))
    portrait["sculpt"](head, unity)
    return head


def farmer():
    tailoring = run_path(str(ROOT / "Tools/model_farmer_details.py"))
    head = farmer_head()
    straw_hat(head)
    parts=[tailoring["torso"](),head]
    for sg,key in ((-1,'L'),(1,'R')):
        parts.append(tailoring["sleeve"](sg,key))
        parts.extend(farmer_leg(sg,key))
    return parts

def otter():
    recipe = run_path(str(ROOT / "Tools/model_aru_detail.py"))
    return recipe["make_aru"]()


def pumpkin(stage):
    author = run_path(str(ROOT / 'Tools/model_pumpkin.py'))
    return [author['make_plant'](stage,Part,unity)]

def radish(ripe):
    author = run_path(str(ROOT / 'Tools/model_radish.py'))
    return [author['make_plant'](ripe,Part,unity)]


def tool(water):
    p=Part("WateringCan" if water else "GardenHoe")
    if water:
        p.disk((0,-.04,.09),.141,.127,.117,"72a99b",16);p.disk((0,.084,.09),.141,.014,.117,"528d81",16)
        p.beam((0,-.025,.183),(0,.105,.37),.045,"73a99a",.033)
        p.ell((0,.113,.379),(.063,.048,.053),"d9b97c")
        p.beam((0,.06,-.018),(0,.116,-.101),.018,TEAL);p.beam((0,.116,-.101),(0,-.025,-.126),.018,TEAL);p.beam((0,-.025,-.126),(0,-.072,-.013),.018,TEAL)
    else:
        p.beam((0,-.08,-.12),(0,-.25,.55),.027,"b68d59",.024,10)
        p.box((0,-.293,.54),(.24,.069,.155),"557374");p.box((0,-.319,.584),(.245,.03,.088),"a7b7a5")
    return [p]

def long_can():
    import runpy
    recipe = runpy.run_path(str(ROOT / "Tools/model_long_spout_can.py"))
    return recipe["make_can"](Part)


def house():
    import runpy
    recipe = runpy.run_path(str(ROOT / "Tools/model_cottage_detail.py"))
    return [recipe["make_house"]()]

def seed_packet_tray():
    author=run_path(str(ROOT/"Tools/model_seed_tray.py"))
    return author["make_tray"](Part,unity)


def stand():
    return [run_path(str(ROOT/"Tools/model_market_stall.py"))["make_stall"]()]


def awning():
    return [run_path(str(ROOT / "Tools/model_market_canopy.py"))["make_canopy"]()]


def tree(include_fruit=True):
    craft = run_path(str(ROOT / "Tools/model_cottage_detail.py"))
    p = craft["House"]()
    p.name = "OrchardTree"
    run_path(str(ROOT / "Tools/model_tree_trunk.py"))["add_trunk"](p)
    for x,y,z,sz,col in [(-.60,2.18,0,.86,'80a35e'),(.55,2.25,.18,.93,'8bab62'),(0,2.28,-.56,.85,'8aa967'),(-.12,2.95,.01,.91,'98b771'),(.44,2.72,-.26,.68,'a2ba6e')]:
        p.ell((x,y,z),(sz,sz*.86,sz*.91),col,14,8)
    if include_fruit:
        for j in range(5):
            a=j*2.15;p.ell((.94*cos(a),2.10+.18*(j%2),.81*sin(a)),(.103,.11,.105),"d99a65",12)
    return [p]
def bush(flowers=False):
    recipe = run_path(str(ROOT / "Tools/model_border_plants.py"))
    return [recipe["make_plant"](flowers)]

def fence():
    return [run_path(str(ROOT / "Tools/model_farm_fence.py"))["make_fence"]()]
def boxflowers():
    return [run_path(str(ROOT / "Tools/model_garden_props.py"))["planter"]()]


def shipping_signal():
    # One rigid paddle pivots around the brass pin on the front of the crate.
    flag = Part("PickupFlag", (-.46,.75,-.47))
    flag.beam((0,0,.048),(0,0,-.012),.078,"686858",n=16)
    flag.beam((0,0,-.011),(0,0,-.026),.064,"bc935c",n=16)
    flag.box((0,.255,-.028),(.046,.535,.037),"976746",.01)
    flag.box((0,.31,-.036),(.026,.40,.033),"c48e63",.008)
    outline = [(-.023,.415),(.023,.428),(.209,.422),(.252,.449),
               (.259,.589),(.235,.623),(.038,.634),(-.023,.614)]
    n = len(outline)
    first = len(flag.verts)
    for z in (-.028,-.070):
        flag.verts.extend(unity((x,y,z)) for x,y in outline)
    flag.face(range(first,first+n),"b94f46")
    flag.face(reversed(range(first+n,first+2*n)),"d96651")
    for i in range(n):
        j = (i+1)%n
        flag.face((first+i,first+n+i,first+n+j,first+j),"a94740")
    # The envelope is one cream panel and two short diagonal ink strokes.
    flag.box((.12,.527,-.073),(.16,.085,.010),"f4deaa",.012)
    for a,b in [((.052,.557,-.08),(.12,.511,-.08)),((.12,.511,-.08),(.188,.557,-.08))]:
        flag.beam(a,b,.005,"a8654a",n=5)
    flag.beam((0,0,-.047),(0,0,-.062),.040,"d4ac71",n=12)
    flag.beam((0,0,-.062),(0,0,-.069),.019,"f4cb84",n=6)
    return flag


def ensure_shipping_signal(scene):
    chest = scene.objects["SH_ShippingChest"]
    if not any(ob.name == "PickupFlag" for ob in chest.children):
        material = next(o.data.materials[0] for o in chest.children if o.type=="MESH")
        flag = shipping_signal().mesh(scene,chest,material)
        if scene.get("unity_handedness"):
            flag.data.transform(Matrix.Diagonal((-1.0,1.0,1.0,1.0)))
            flag.data.flip_normals()
            flag.data.update()
            flag.location.x *= -1


def shipping_crate_body():
    return run_path(str(ROOT / "Tools/model_garden_props.py"))["shipping_chest"]()


def shipping_chest():
    return [shipping_crate_body(),shipping_signal()]

class GroundPart(Part):
    def __init__(self, name="Meadow"):
        super().__init__(name)
        self.brush_faces = {}
        self.trail_faces = set()

    def mark(self, first_face, role):
        for face in range(first_face, len(self.faces)):
            self.brush_faces[face] = (role, None)

    def mesh(self, scene, parent, mat):
        obj = super().mesh(scene, parent, mat)
        mesh = obj.data
        uv = mesh.uv_layers.new(name="Ground metres")
        roles = mesh.uv_layers.new(name="Ground surface role")
        pigment = mesh.color_attributes["Pigment"]
        for poly in mesh.polygons:
            role, colors = self.brush_faces.get(poly.index, (0, None))
            for j, loop in enumerate(poly.loop_indices):
                v = mesh.vertices[mesh.loops[loop].vertex_index].co
                uv.data[loop].uv = (v.x*.81, -v.y*.81 - v.z*.90)
                roles.data[loop].uv = (role, float(poly.index in self.trail_faces))
                if colors:
                    pigment.data[loop].color_srgb = srgb(colors[j])
        return obj


def meadow_rim():
    lane = run_path(str(ROOT / "Tools/model_farm_lane.py"))
    bank = run_path(str(ROOT / "Tools/model_riverbank.py"))
    shore = [(-16,-10),(-14,-12),(6,-12),(8,-10),(8.4,-8),(7.9,-5.1),
             (8.8,-2.7),(8.25,-.4),(9.2,2.7),(8.9,5.4),(10,8.2),(8.4,11),
             (-13,11),(-16,8)]
    coast = bank["shape_coast"](shore[2:12], lane["rounded_spine"])
    return shore[:2] + coast + shore[12:], coast


def landscape():
    lane = run_path(str(ROOT / "Tools/model_farm_lane.py"))
    bank = run_path(str(ROOT / "Tools/model_riverbank.py"))
    rim, coast = meadow_rim()
    p = GroundPart()
    paint = run_path(str(ROOT / "Tools/paint_farm_ground.py"))
    pigment = paint["paint_meadow"](p, unity, [(.981*x, .981*z) for x,z in rim])

    legacy = GroundPart("Riverbank")
    legacy.profile(rim,[(0,-.78,0,1.033,1.033),(0,-.41,0,1.027,1.027),
                       (0,-.26,0,1.009,1.009),(0,-.12,0,1.000,1.000)],"ac9f83")
    legacy.mark(0,6)
    first = len(legacy.faces)
    legacy.profile(rim,[(0,-.14,0,1.001,1.001),(0,-.052,0,.991,.991),
                       (0,-.019,0,.985,.985)],"b8b48a")
    legacy.mark(first,5)
    legacy.profile(rim,[(0,-.022,0,.986,.986),(0,0,0,.981,.981)],paint["GRASS_EDGE"])
    # The common grass cap and its path details are shared by every bank.
    legacy.faces.pop()
    legacy.tints.pop()
    legacy.soft.pop()
    chain = [(-5.4,1.6),(-4.5,-1.5),(-3,-2.9),(2.3,-3.1),(4.2,-1.8),(5.1,1.3)]
    chain = lane["paint_lane"](p, unity, chain, pigment, paint["blend"])
    def quad(points,col):
        start=len(p.verts);p.verts.extend(unity(q) for q in points)
        p.face(range(start,start+len(points)),col)
    rng=random.Random(48)
    def to_path(x,z):
        q=Vector((x,z));dist=99
        for a,b in zip(chain,chain[1:]):
            a,b=Vector(a),Vector(b);leg=b-a;f=max(0,min(1,(q-a).dot(leg)/leg.length_squared))
            dist=min(dist,(q-(a+leg*f)).length)
        return dist
    for k in range(220):
        x=rng.uniform(-12,7.1);z=rng.uniform(-8.4,8.4)
        if abs(x)<2.4 and abs(z)<2.4 or to_path(x,z)<.87 or (-7.1<x<-3 and 1.38<z<4.7) or (3.7<x<6.7 and 2.0<z<4.2):continue
        col=rng.choice(['94aa66','a0b371','9db475','adbe7e'])
        for side in range(3):
            a=rng.uniform(0,2*pi);r=.074*side;cx=x+cos(a)*r;cz=z+sin(a)*r
            dx=.018*cos(a);dz=.018*sin(a);h=rng.uniform(.065,.14)
            pts=((cx-dx,.008,cz-dz),(cx+dx,.008,cz+dz),(cx+dx*1.3,h*.54,cz+dz*1.3),(cx+.04*sin(a),h,cz-.04*cos(a)),(cx-dx*.8,h*.48,cz-dz*.8))
            quad(pts,col);quad(tuple(reversed(pts)),col)
    bank["dress_bank"](legacy, unity, coast)
    return [p, legacy]

def ensure_pumpkin_stages(scene):
    if scene.get("pumpkin_stages") == 2: return
    mat=scene.objects["SH_Cottage"].children[0].data.materials[0]
    for i,stage in enumerate(("Sprout","Flower","Young","Ripe")):
        key="Pumpkin"+stage
        group=scene.objects.get("SH_"+key)
        if not group:
            group=bpy.data.objects.new("SH_"+key,None)
            scene.collection.objects.link(group)
            group.location=unity((i*1.3,0,19))
        previous=next((obj for obj in group.children if obj.type=="MESH"),None)
        replacement=pumpkin(stage)[0].mesh(scene,group,mat)
        if scene.get("unity_handedness"):
            replacement.data.transform(Matrix.Diagonal((-1.0,1.0,1.0,1.0)))
            replacement.data.flip_normals()
            replacement.data.update()
        if previous:
            before=previous.data
            previous.data=replacement.data
            bpy.data.objects.remove(replacement,do_unlink=True)
            if not before.users:bpy.data.meshes.remove(before)
    scene["pumpkin_stages"]=2


def build(only=None, scene=None):
    scene=scene if scene is not None else bpy.data.scenes.get(SCENE)
    kinds=[('Farmer',farmer),('Aru',otter),('Cottage',house),('Stall',stand),('Awning',awning),('Meadow',landscape),('Tree',tree),('Shrub',lambda:bush(False)),('Flowers',lambda:bush(True)),('Fence',fence),('FlowerBox',boxflowers),('Hoe',lambda:tool(False)),('Can',lambda:tool(True))]
    kinds.append(('ShippingChest',shipping_chest))
    kinds.append(('LongSpoutCan',long_can))
    for ripe in (False, True):
        kinds.append(("Radish"+("Ripe" if ripe else "Sprout"),lambda r=ripe:radish(r)))
    for stage in ("Sprout","Flower","Young","Ripe"):
        kinds.append(("Pumpkin"+stage,lambda st=stage:pumpkin(st)))
    kinds.append(("SeedPacketTray",seed_packet_tray))
    kinds.append(("GatherBasket",lambda:[run_path(str(ROOT / "Tools/model_gather_basket.py"))["basket"]()]))
    model_revisions=(
        ("Stall","stall_joinery",2,stand),
        ("Awning","awning_canvas",2,awning),
        ("Shrub","border_shrub",1,lambda:bush(False)),
        ("Flowers","border_flowers",1,lambda:bush(True)),
        ("Fence","pegged_fence",1,fence),
        ("FlowerBox","terracotta_planter",1,boxflowers),
        ("Tree","flared_trunk",2,tree),
    )
    if not scene:
        scene=bpy.data.scenes.new(SCENE);mat=bpy.data.materials.new("Harbor Pigments");mat.use_nodes=True
        bs=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        vc=mat.node_tree.nodes.new('ShaderNodeVertexColor');vc.layer_name='Pigment';mat.node_tree.links.new(vc.outputs['Color'],bs.inputs['Base Color']);bs.inputs['Roughness'].default_value=.8
        for number,(key,factory) in enumerate(kinds):
            root=bpy.data.objects.new('SH_'+key,None);scene.collection.objects.link(root)
            for piece in factory():piece.mesh(scene,root,mat)
            root.location=unity((number%5*5,0,number//5*5)) if key!='Meadow' else unity((34,0,0))
        scene["harbor_cottage_detail"] = 3
        scene["pumpkin_stages"] = 2
        scene["radish_taproot"] = 1
        for _,revision,version,_ in model_revisions:
            scene[revision]=version
        scene["aru_market_apron"] = 5
        scene["harbor_shore_detail"] = 5
        scene["farmer_straw_hat"] = 1
        scene["farmer_articulated_legs"] = 1
        scene["farmer_tailoring"] = 1
    if scene.get("farmer_articulated_legs") != 1:
        group = scene.objects["SH_Farmer"]
        pigment = scene.objects["FarmerLegL"].data.materials[0]
        for side,label in ((-1,"L"),(1,"R")):
            for part in farmer_leg(side,label):
                original = scene.objects.get(part.name)
                replacement = part.mesh(scene,group,pigment)
                if scene.get("unity_handedness"):
                    replacement.data.transform(Matrix.Diagonal((-1.0,1.0,1.0,1.0)))
                    replacement.data.flip_normals()
                    replacement.data.update()
                    replacement.location.x *= -1
                if original:
                    old_mesh = original.data
                    mesh_name = old_mesh.name
                    original.data = replacement.data
                    bpy.data.objects.remove(replacement,do_unlink=True)
                    if not old_mesh.users:
                        bpy.data.meshes.remove(old_mesh)
                        original.data.name = mesh_name
        scene["farmer_articulated_legs"] = 1
    if scene.get("farmer_tailoring") != 1 or scene.get("farmer_straw_hat") != 1:
        for part in farmer():
            if part.name not in {"FarmerBody","FarmerHead","FarmerArmL","FarmerArmR"}:continue
            joint=scene.objects[part.name]
            original=joint.data
            mesh_name=original.name
            replacement=part.mesh(scene,joint.parent,original.materials[0])
            if scene.get("unity_handedness"):
                replacement.data.transform(Matrix.Diagonal((-1.0,1.0,1.0,1.0)))
                replacement.data.flip_normals()
                replacement.data.update()
            joint.data=replacement.data
            bpy.data.objects.remove(replacement,do_unlink=True)
            if not original.users:
                bpy.data.meshes.remove(original)
                joint.data.name=mesh_name
        scene["farmer_straw_hat"] = 1
        scene["farmer_tailoring"] = 1
    portrait = run_path(str(ROOT / "Tools/model_farmer_portrait.py"))
    portrait_revision = "4:" + portrait["normal_recipe_name"]()
    portrait_update = None
    if scene.get("farmer_portrait_art") != portrait_revision:
        portrait_update = farmer_head()
        straw_hat(portrait_update)
        joint = scene.objects["FarmerHead"]
        previous = joint.data
        replacement = portrait_update.mesh(scene, joint.parent, previous.materials[0])
        if scene.get("unity_handedness"):
            replacement.data.transform(Matrix.Diagonal((-1., 1., 1., 1.)))
            replacement.data.flip_normals()
            replacement.data.update()
        joint.data = replacement.data
        bpy.data.objects.remove(replacement, do_unlink=True)
        if not previous.users:
            previous_name = previous.name
            bpy.data.meshes.remove(previous)
            joint.data.name = previous_name
        scene["farmer_portrait_art"] = portrait_revision
    if not scene.objects.get("SH_LongSpoutCan"):
        group=bpy.data.objects.new("SH_LongSpoutCan",None)
        scene.collection.objects.link(group)
        group.location=unity((23,0,15))
        paint=scene.objects["SH_Can"].children[0].data.materials[0]
        body=long_can()[0].mesh(scene,group,paint)
        if scene.get("unity_handedness"):
            body.data.transform(Matrix.Diagonal((-1.0,1.0,1.0,1.0)))
            body.data.flip_normals()
            body.data.update()
    if not scene.objects.get("SH_SeedPacketTray"):
        group=bpy.data.objects.new("SH_SeedPacketTray",None)
        scene.collection.objects.link(group)
        group.location=unity((26,0,15))
        paint=scene.objects["SH_Stall"].children[0].data.materials[0]
        body=seed_packet_tray()[0].mesh(scene,group,paint)
        if scene.get("unity_handedness"):
            body.data.transform(Matrix.Diagonal((-1.0,1.0,1.0,1.0)))
            body.data.flip_normals()
            body.data.update()
    if scene.get("radish_taproot") != 1:
        for ripe in (False,True):
            key="SH_Radish"+("Ripe" if ripe else "Sprout")
            group=scene.objects[key]
            body=next(ob for ob in group.children if ob.type=="MESH")
            old_mesh=body.data
            replacement=radish(ripe)[0].mesh(scene,group,old_mesh.materials[0])
            if scene.get("unity_handedness"):
                replacement.data.transform(Matrix.Diagonal((-1.0,1.0,1.0,1.0)))
                replacement.data.flip_normals()
                replacement.data.update()
            body.data=replacement.data
            bpy.data.objects.remove(replacement,do_unlink=True)
            if not old_mesh.users:bpy.data.meshes.remove(old_mesh)
        scene["radish_taproot"]=1
    for name, revision, version, factory in model_revisions:
        if scene.get(revision, 0) >= version:
            continue
        group = scene.objects["SH_" + name]
        body = next(obj for obj in group.children if obj.type == "MESH")
        old_mesh = body.data
        mesh_name = old_mesh.name
        replacement = factory()[0].mesh(scene, group, old_mesh.materials[0])
        if scene.get("unity_handedness"):
            replacement.data.transform(Matrix.Diagonal((-1.0, 1.0, 1.0, 1.0)))
            replacement.data.flip_normals()
            replacement.data.update()
        body.data = replacement.data
        bpy.data.objects.remove(replacement, do_unlink=True)
        if not old_mesh.users:
            bpy.data.meshes.remove(old_mesh)
            body.data.name = mesh_name
        scene[revision] = version
    aru_revision = scene.get("aru_market_apron", 0)
    if aru_revision < 5:
        group = scene.objects["SH_Aru"]
        paint = scene.objects["OtterHead"].data.materials[0]
        for part in otter():
            if aru_revision >= 4 and part.name == "OtterBody":
                continue
            node = scene.objects.get(part.name)
            replacement = part.mesh(scene, group, paint)
            if scene.get("unity_handedness"):
                replacement.data.transform(Matrix.Diagonal((-1.0,1.0,1.0,1.0)))
                replacement.data.flip_normals()
                replacement.data.update()
                replacement.location.x *= -1
            if node:
                old = node.data
                node.data = replacement.data
                bpy.data.objects.remove(replacement, do_unlink=True)
                if not old.users:
                    name = old.name
                    bpy.data.meshes.remove(old)
                    node.data.name = name
        scene["aru_market_apron"] = 5
    if scene.get("aru_surface_roles", 0) < 1:
        for part in otter():
            node = scene.objects[part.name]
            part.write_surface_roles(node.data)
        scene["aru_surface_roles"] = 1
    ensure_pumpkin_stages(scene)
    if scene.get("harbor_cottage_detail", 0) < 3:
        cottage = scene.objects["SH_Cottage"]
        body = next(item for item in cottage.children if item.type == "MESH")
        old_mesh = body.data
        old_name = old_mesh.name
        replacement = house()[0].mesh(scene, cottage, old_mesh.materials[0])
        if scene.get("unity_handedness"):
            replacement.data.transform(Matrix.Diagonal((-1.0, 1.0, 1.0, 1.0)))
            replacement.data.flip_normals()
            replacement.data.update()
        body.data = replacement.data
        bpy.data.objects.remove(replacement, do_unlink=True)
        if not old_mesh.users:
            bpy.data.meshes.remove(old_mesh)
            body.data.name = old_name
        scene["harbor_cottage_detail"] = 3
    if not scene.objects.get('SH_ShippingChest'):
        container=bpy.data.objects.new('SH_ShippingChest',None);scene.collection.objects.link(container)
        for piece in shipping_chest():piece.mesh(scene,container,scene.objects['SH_Cottage'].children[0].data.materials[0])
        container.location=unity((17,0,15))
    ensure_shipping_signal(scene)
    if scene.get("shipping_crate_straps", 0) < 2:
        chest = scene.objects["SH_ShippingChest"]
        body = next(ob for ob in chest.children if ob.name=="ShippingCrate")
        replacement = shipping_crate_body().mesh(scene,chest,body.data.materials[0])
        if scene.get("unity_handedness"):
            replacement.data.transform(Matrix.Diagonal((-1.0,1.0,1.0,1.0)))
            replacement.data.flip_normals()
            replacement.data.update()
        old_mesh = body.data
        body.data = replacement.data
        bpy.data.objects.remove(replacement,do_unlink=True)
        if not old_mesh.users: bpy.data.meshes.remove(old_mesh)
        scene["shipping_crate_straps"] = 2
    if scene.get("harbor_shore_detail", 0) < 9:
        ground = scene.objects["SH_Meadow"]
        material = next(ob.data.materials[0] for ob in ground.children if ob.type == "MESH")
        for part in landscape():
            previous = next((ob for ob in ground.children if ob.name == part.name), None)
            replacement = part.mesh(scene, ground, material)
            if scene.get("unity_handedness"):
                replacement.data.transform(Matrix.Diagonal((-1.0, 1.0, 1.0, 1.0)))
                replacement.data.flip_normals()
                replacement.data.update()
            if previous is not None:
                original = previous.data
                previous.data = replacement.data
                bpy.data.objects.remove(replacement, do_unlink=True)
                if not original.users:
                    bpy.data.meshes.remove(original)
        scene["harbor_shore_detail"] = 9
    if not scene.objects.get("SH_GatherBasket"):
        group=bpy.data.objects.new("SH_GatherBasket",None)
        scene.collection.objects.link(group)
        group.location=unity((26,0,15))
        paint=scene.objects["SH_Cottage"].children[0].data.materials[0]
        body=run_path(str(ROOT / "Tools/model_gather_basket.py"))["basket"]().mesh(scene,group,paint)
        if scene.get("unity_handedness"):
            body.data.transform(Matrix.Diagonal((-1.0,1.0,1.0,1.0)))
            body.data.flip_normals()
            body.data.update()
    if not scene.get('unity_handedness'):
        # Unity imports Blender's authoring X axis reflected. Reflect the authored
        # vertices and joint offsets once so map coordinates and tool hands agree.
        reflection=Matrix.Diagonal((-1.0,1.0,1.0,1.0))
        for ob in scene.objects:
            if ob.type!='MESH':continue
            ob.data.transform(reflection);ob.data.flip_normals();ob.data.update();ob.location.x*=-1
        scene['unity_handedness']=1
    if portrait_update is not None:
        portrait_update.bake_lighting(scene.objects["FarmerHead"].data, mirrored=True)
    bpy.context.window.scene=scene;GAME_ART.mkdir(parents=True,exist_ok=True)
    if not scene.objects.get("AruArmRig"):
        group=scene.objects["SH_Aru"]
        body=next(obj for obj in group.children if obj.name=="OtterBody")
        rig=run_path(str(ROOT / "Tools/model_aru_detail.py"))
        rig["add_receiving_arm"](scene,group,body.data.materials[0])
    tris=0
    keys = [key for key, _ in kinds if only is None or key in only]
    if only and set(only) != set(keys):
        raise ValueError(f"Unknown asset name: {set(only) - set(keys)}")
    for key in keys:
        root=scene.objects['SH_'+key];previous=root.location.copy();root.location=(0,0,0)
        try:
            selected=[root,*root.children_recursive]
            for ob in scene.objects:ob.select_set(ob in selected)
            bpy.context.view_layer.objects.active=root;bpy.context.view_layer.update()
            bpy.ops.export_scene.fbx(filepath=str(GAME_ART/(key+'.fbx')),use_selection=True,object_types={'MESH','EMPTY','ARMATURE'},axis_forward='-Z',axis_up='Y',apply_scale_options='FBX_SCALE_ALL',colors_type='SRGB',prioritize_active_color=True,bake_anim=False,add_leaf_bones=False)
            tris+=sum(len(poly.vertices)-2 for ob in selected if ob.type=='MESH' for poly in ob.data.polygons)
        finally:root.location=previous
    (ROOT/'ArtSource').mkdir(exist_ok=True);bpy.data.libraries.write(str(ROOT/'ArtSource/HarborWorkshop.blend'),{scene},compress=True)
    print("SPROUT_HARBOR_BLENDER",len(keys),"models",tris,"unique triangles")
if __name__ == "__main__":
    import argparse
    import sys
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", nargs="+", help="Export these FBX assets and update the workshop")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    build(args.only)
