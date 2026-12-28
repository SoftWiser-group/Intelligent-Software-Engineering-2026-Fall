"""Author the riverside stove and serving in an isolated Blender scene.

Run with Blender's Python. Coordinates in the recipe use Unity metres (Y up).
"""
from math import cos, pi, sin
from pathlib import Path
from random import Random
import runpy

import bpy
from mathutils import Matrix, Vector

PROJECT = Path(__file__).resolve().parents[1]
shared = runpy.run_path(str(PROJECT / "Tools/model_harbor.py"))
workshop = runpy.run_path(str(PROJECT / "Tools/model_cottage_detail.py"))
House = workshop["House"]
WOOD, CLAY, GLAZE, LINEN = 1, 2, 3, 4
unity = shared["unity"]
SLOT = (-0.34, 0.95, -0.29)
LADLE_REST = (0.51, 1.215, -0.64)
HEARTH_HEIGHT_SCALE = .812
POT_DROP = .185
LADLE_REACH = .835


def lathe(part, x, z, rings, colors, sides=28, brush=0, glazed_rows=()):
    """A continuous outer/inner wall. Rings run from the foot towards the lip."""
    part.grain(brush)
    start = len(part.verts)
    for height, radius in rings:
        for i in range(sides):
            angle = 2 * pi * i / sides
            part.verts.append(unity((x + radius * cos(angle), height, z + radius * sin(angle))))
    part.face(range(start, start + sides), colors[0])
    for row, color in enumerate(colors):
        first_face = len(part.faces)
        a = start + row * sides
        b = a + sides
        for i in range(sides):
            j = (i + 1) % sides
            u0, u1 = i/(sides*.84), (i+1)/(sides*.84)
            v0, v1 = 2*rings[row][0], 2*rings[row+1][0]
            part.face_uvs[len(part.faces)] = ((u0,v0),(u0,v1),(u1,v1),(u1,v0))
            part.face((a + i, b + i, b + j, a + j), color, True)
        if row in glazed_rows:
            part.glazed_faces.update(range(first_face, len(part.faces)))
    top = start + (len(rings) - 1) * sides
    part.face(reversed(range(top, top + sides)), colors[-1])
    part.grain(0)


def mason_block(part, outline, depth, point, color):
    """A fired piece with a proud face and a chamfer too wide to shimmer."""
    midpoint = sum((Vector(corner) for corner in outline),Vector((0,0))) / len(outline)
    front = [Vector(point(*(midpoint+(Vector(uv)-midpoint)*.89),0)) for uv in outline]
    shoulder = [Vector(point(*uv,.016)) for uv in outline]
    back = [Vector(point(*uv,depth)) for uv in outline]
    axis = back[0]-shoulder[0]
    side_center = Vector(point(*midpoint, depth*.5))
    island = {}
    part.grain(CLAY)
    part.panel(front,color,-axis,island)
    part.panel(back,color,axis,island)
    for low,high in ((front,shoulder),(shoulder,back)):
        for i in range(len(outline)):
            j = (i+1)%len(outline)
            face = (low[i],low[j],high[j],high[i])
            part.panel(face,color,sum(face,Vector((0,0,0)))*.25-side_center,island)


def towel(part):
    # The silhouette wraps the brass rail, then hangs in three creases.
    part.grain(0)
    for x in (-.817,-.521):
        part.beam((x,.688,-.372),(x,.688,-.438),.017,"bb985d",n=8)
    part.beam((-.831,.688,-.433),(-.507,.688,-.433),.014,"bb985d",n=10)
    part.grain(LINEN,(0,1,0))
    levels = ((.632,-.426,.08),(.684,-.417,.08),(.704,-.431,.08),
              (.688,-.451,.17),(.586,-.458,.64),(.439,-.470,.87),
              (.409,-.475,1),(.383,-.473,1),(.373,-.475,1))
    for side in (1,-1):
        island = {}
        for band, (low,high) in enumerate(zip(levels,levels[1:])):
            def point(column, level):
                y,z,fold = level
                r = column/12
                angle = 2*pi*r
                return (-.809+.27*r, y+.022*cos(2*angle+.4)*fold,
                        z+.016*cos(3*angle)*fold+.003*side)
            for column in range(12):
                if band==6:
                    color = "628d98"
                elif band==5:
                    color = "9eb4b4"
                else:
                    color = ("ebd7ab","e0c89a","ead7b2")[column%3]
                if side==1:
                    color = "c8b692"
                quad = (point(column,low),point(column+1,low),point(column+1,high),point(column,high))
                part.panel(quad,color,(0,0,side),island)
    part.grain(0)

def leaf(part, x, y, z, length, width, angle):
    start = len(part.verts)
    mid = .45 * length
    for along, across, lift in ((0, 0, 0), (mid, -width, .004), (length, 0, .014),
                                (mid, width, .004), (mid, 0, .014)):
        part.verts.append(unity((x + along * cos(angle) - across * sin(angle),
                                 y + lift, z + along * sin(angle) + across * cos(angle))))
    for i, shade in enumerate(("69934c", "76a75c", "abc478", "8db462")):
        part.face((start + (i+1) % 4, start + i, start + 4), shade)


def sprouts(part, x, y, z, size):
    for i, angle in enumerate((.34, 2.35, 4.10)):
        leaf(part, x, y + .002 * i, z, size * (1 - .1*i), size*.27, angle)


def radish_coin(part, x, y, z, radius):
    part.disk((x, y, z), radius, .009, radius, "cb6f65", 14)
    part.disk((x, y+.009, z), radius*.91, .003, radius*.91, "f6d6b5", 14)
    for dx, dz in ((-.24, .22), (.36, -.12)):
        part.ell((x+dx*radius, y+.012, z+dz*radius), (.003,.0015,.002), "efd0a4", 6, 3)


def carrot(part, x, y, z, size):
    part.box((x, y+.33*size, z), (size, size*.66, size*.78), "eab057", size*.15)
    part.box((x, y+.24*size, z+.36*size), (size*.88, size*.39, size*.12), "cc844a", size*.06)


def counter():
    p = House()
    p.name = "KitchenCabinet"
    for x in (-.795,-.078):
        for z in (-.31,.298):
            p.timber((x-.009,0,z),(x,.813,z),.119,.128,"976747")
    for z in (-.333,.343):
        p.timber((-.855,.133,z),(-.035,.133,z),.108,.078,"966f52")
        p.timber((-.852,.79,z),(-.031,.79,z),.102,.078,"b4865b")
    for x in (-.846,-.044):
        p.timber((x,.138,-.325),(x,.138,.335),.095,.095,"836248",face=(1,0,0))
    p.grain(WOOD,(0,1,0))
    p.box((-.44,.455,.087),(.70,.622,.554),"897057",.018)
    p.box((-.44,.428,-.303),(.736,.493,.045),"466759",.012)
    # Stiles, rails and mismatched bevels surround two inset boards.
    for x,door in ((-.632,"749589"),(-.256,"7a9f8f")):
        for offset in (-.137,.137):
            p.timber((x+offset,.188,-.366),(x+offset,.667,-.366),.062,.074,"527e73")
        for y in (.229,.631):
            p.timber((x-.135,y,-.365),(x+.136,y,-.365),.081,.076,"5f8e7f")
        for offset in (-.072,.072):
            p.timber((x+offset,.262,-.348),(x+offset,.590,-.348),.141,.039,door)
        p.grain(0)
        handle = x + (.088 if x<-.44 else -.088)
        p.beam((handle,.510,-.373),(handle,.510,-.409),.018,"b58a57",n=10)
        p.ell((handle,.510,-.419),(.025,.025,.016),"ddae69",n=12,rings=5)
        for y in (.266,.590):
            pin = x + (-.143 if x<-.44 else .143)
            p.box((pin,y,-.405),(.054,.034,.011),"8c7058",.008)
    p.timber((-.843,.722,-.357),(-.036,.722,-.357),.090,.079,"a27551")
    p.timber((-.784,.723,-.401),(-.091,.723,-.401),.058,.017,"b3875c")
    p.grain(0)
    # A bent drawer pull sits between two inset brass feet.
    pull = ((-.499,.746,-.414),(-.485,.722,-.438),(-.443,.708,-.446),
            (-.398,.722,-.438),(-.385,.746,-.414))
    for a,b in zip(pull,pull[1:]):
        p.beam(a,b,.010,"b58a57",n=8)

    # The serving plane stays at 0.95 m. Join strips leave shadowed seams and
    # the end pieces turn the timber grain across the three long boards.
    p.grain(WOOD,(1,0,0))
    p.box((-.445,.846,0),(.902,.126,.824),"a77950",.026)
    for j,col in enumerate(("d0a374","e2bb86","d6af7c")):
        z = -.281+j*.281
        p.timber((-.852,.920,z),(-.041,.920,z),.274,.060,col,face=(0,1,0))
    for x in (-.864,-.026):
        p.timber((x,.920,-.419),(x,.920,.419),.074,.060,"bd9468",face=(0,1,0))
    towel(p)
    return p


def oven():
    p = House()
    p.name = "BrickHearth"
    cx = .454
    p.grain(CLAY)
    p.box((cx,.072,0),(.852,.144,.795),"8e7768",.028)
    p.box((cx,.458,.198),(.830,.626,.406),"9b7462",.019)
    p.box((cx,.177,-.232),(.789,.071,.345),"93705b",.016)
    p.box((cx,.423,-.033),(.502,.431,.041),"473d38",.020)
    for side in (-1,1):
        p.box((cx+side*.255,.375,-.209),(.081,.377,.319),"664b3e",.011)

    rng = Random(214)
    palette = ("bb8166","c89174","c38a6c","d19a78","ac735c","c18d72")
    for i in range(9):
        a, b = i*pi/9+.012,(i+1)*pi/9-.012
        radius_x = .368 + rng.uniform(-.013,.013)
        radius_y = .321 + (.019 if i==4 else rng.uniform(-.013,.008))
        mid = (a+b)*.5
        def arc(theta, rx, ry):
            return (cx+rx*cos(theta), .449+ry*sin(theta))
        profile = [arc(a,.218,.219),arc(a,radius_x,radius_y),arc(mid,radius_x,radius_y),
                   arc(b,radius_x,radius_y),arc(b,.218,.219),arc(mid,.218,.219)]
        z = -.407 + rng.uniform(-.008,.008)
        mason_block(p,profile,.19,lambda x,y,d:(x,y,z+d),palette[(i+1)%len(palette)])

    for row in range(3):
        for side in (-1,1):
            x = cx + side*(.315+rng.uniform(-.008,.006))
            y = .218+row*.077
            # Rows rise to support the spring of the arch.
            profile = ((x-.091,y),(x+.091,y+.003),(x+.082,y+.069),(x-.081,y+.071))
            mason_block(p,profile,.176,lambda x,y,d:(x,y,-.409+d),palette[(row+side)%len(palette)])
    for row in range(5):
        y = .154+row*.120
        edges = (-.392,-.150,.114,.388) if row%2==0 else (-.392,-.273,-.016,.247,.388)
        for left,right in zip(edges,edges[1:]):
            left += .006
            right -= .006
            upper = y+.111
            profile = ((left,y),(right,y+.004),(right-.004,upper),(left+.008,upper+.003))
            x = cx + .422 + rng.uniform(-.007,.007)
            mason_block(p,profile,.052,lambda z,y,d:(x-d,y,z),rng.choice(palette))
    p.grain(CLAY)
    p.box((cx,.790,0),(.848,.106,.793),"a77961",.018)
    p.box((cx,.884,0),(.897,.132,.844),"c6a58a",.034)
    p.grain(0)
    p.disk((cx,.958,.032),.275,.017,.265,"6a6459",30)
    p.disk((cx,.978,.032),.245,.012,.242,"495651",30)

    # Refractory shelf, ash and two split sticks behind the front lip.
    p.box((cx,.205,-.263),(.432,.022,.241),"584944",.013)
    for x,z,length in ((-.069,-.277,.222),(.074,-.192,.185)):
        p.grain(WOOD,(1,0,0))
        p.beam((cx+x-length/2,.239,z),(cx+x+length/2,.244,z-.014),.032,"724633",.021,n=7)
        p.grain(0)
        p.beam((cx+x-length*.36,.250,z-.017),(cx+x+length*.30,.249,z-.022),.010,"e48d51",n=6)

    # A short metal flue offsets the round pot silhouette at the rear.
    lathe(p,.694,.284,((.93,.101),(.97,.101),(1.008,.071),(1.112,.063),(1.390,.063),
                      (1.396,.087),(1.429,.089),(1.443,.078),(1.439,.058),(1.410,.051)),
          ("5d655c","58635c","5e6861","53605b","789087","8c9688","899188","545d55","4c534c"),18)
    p.disk((.694,1.50,.284),.099,.024,.099,"67796d",20,top=.67)
    for x in (.643,.746):
        p.beam((x,1.433,.284),(x,1.484,.284),.009,"5a6259",n=7)
    p.verts=[(x,y,z*HEARTH_HEIGHT_SCALE) for x,y,z in p.verts]
    return p

def cauldron():
    p = House()
    p.name = "EnameledStockpot"
    x, z = .454,.032
    lathe(p,x,z,((.981,.136),(.992,.183),(1.026,.214),(1.143,.239),(1.194,.228),
                  (1.204,.243),(1.222,.244),(1.231,.228),(1.222,.212),(1.173,.205)),
          ("344c48","39635a","427d71","508c7d","37645b","e2c18b","f0d5a4","776f59","677767"),brush=GLAZE,
          glazed_rows=(1, 2, 3, 4, 8))
    p.disk((x,1.195,z),.210,.008,.210,"ce8946",28)
    p.disk((x,1.203,z),.204,.004,.204,"dfa457",28)
    for side in (-1,1):
        pts=[(x+side*.216,1.166,z-.062),(x+side*.263,1.18,z-.081),
             (x+side*.302,1.18,z-.055),(x+side*.309,1.18,z+.022),
             (x+side*.274,1.18,z+.065),(x+side*.219,1.17,z+.059)]
        for a,b in zip(pts,pts[1:]):
            p.beam(a,b,.017,"516353",n=8)
    for ox,oz,size in ((-.056,.095,.046),(-.110,-.047,.042),(.107,-.055,.054)):
        carrot(p,x+ox,1.205,z+oz,size)
    radish_coin(p,x+.034,1.210,z+.066,.037)
    sprouts(p,x-.026,1.212,z-.032,.071)
    p.verts=[(x,y,z-POT_DROP) for x,y,z in p.verts]
    return p


def ladle():
    p = House()
    p.name = "BeechLadle"
    # The origin sits at the grip. The scoop centre is LADLE_REACH along local +Z.
    p.grain(WOOD,(0,0,1))
    p.beam((0,0,-.056),(0,-.009,LADLE_REACH-.230),.020,"aa7447",.025,n=10)
    p.ell((0,.001,-.054),(.025,.022,.040),"c38a55",12,5)
    p.beam((0,-.009,LADLE_REACH-.235),(0,-.031,LADLE_REACH-.064),.017,"c48b58",.021,n=10)

    begin=len(p.verts)
    lathe(p,0,LADLE_REACH,((-.054,.010),(-.047,.036),(-.032,.057),(-.011,.068),
                   (0,.070),(.001,.064),(-.009,.053),(-.030,.033),(-.042,.010)),
          ("8c5332","9e6139","b37849","c88f59","dfa875","c4915b","b77a48","9a6036"),
          sides=20,brush=WOOD)
    # Keep the deeper, elongated scoop facing up in both its rest and hand poses.
    for index in range(begin,len(p.verts)):
        x,y,z=p.verts[index]
        p.verts[index]=(x,-LADLE_REACH+(y+LADLE_REACH)*1.32,z)
    return p


def chopping_board():
    p = House()
    p.name = "VegetablePrep"
    p.grain(WOOD,(1,0,0))
    p.box((-.464,.973,.225),(.568,.046,.241),"a97b55",.031)
    p.box((-.458,.996,.225),(.539,.009,.218),"d5a770",.022)
    p.grain(0)
    radish_coin(p,-.554,1.011,.198,.055)
    radish_coin(p,-.485,1.012,.220,.049)
    p.ell((-.624,1.050,.255),(.078,.057,.062),"ce796e",14,7)
    sprouts(p,-.641,1.088,.257,.097)
    for x,z,s in ((-.378,.268,.074),(-.293,.246,.071),(-.342,.170,.057)):
        carrot(p,x,1.001,z,s)
    # The beveled knife has its own spine and edge, with a pair of rivets.
    p.panel(((-.572,1.019,.356),(-.358,1.017,.345),(-.320,1.005,.393),(-.546,1.005,.406)),
            "a7b3ab",(0,1,0))
    p.panel(((-.572,1.019,.356),(-.546,1.005,.406),(-.551,1.005,.416)),
            "d0cfc2",(0,1,0))
    p.timber((-.366,1.021,.366),(-.202,1.021,.360),.027,.035,"845748",face=(0,1,0))
    p.grain(0)
    for x in (-.324,-.247):
        p.ell((x,1.035,.363),(.009,.002,.009),"cbab76",n=8,rings=3)
    return p


def serving():
    p = House()
    p.name = "CeladonSoupBowl"
    lathe(p,0,0,((.001,.066),(.006,.085),(.020,.087),(.026,.075),(.042,.113),(.082,.150),
                 (.106,.158),(.116,.167),(.126,.167),(.133,.160),(.133,.153),(.121,.145),(.074,.112)),
          ("78948c","4c796e","d1b687","72a394","78ab9c","66998d",
           "42786e","eac78b","f6dfa8","668f84","ebd9ad","e8cba0"),32,brush=GLAZE,
          glazed_rows=range(3, 12))
    p.disk((0,.110,0),.146,.005,.146,"cc8342",32)
    p.disk((0,.116,0),.143,.004,.143,"e1a450",32)
    for x,z,size in ((.060,.019,.056),(-.059,-.053,.050),(.023,-.083,.035)):
        carrot(p,x,.118,z,size)
    radish_coin(p,-.052,.123,.053,.039)
    radish_coin(p,.040,.124,.076,.024)
    sprouts(p,-.025,.128,-.010,.073)
    # Hand-painted petal spots repeat around the shoulder of the serving bowl.
    for j in range(12):
        a=2*pi*j/12
        p.ell((.146*cos(a),.083,.146*sin(a)),(.007,.007,.007),"e2c690",8,4)
    return p


def build(output_root=None, only=None):
    output=Path(output_root) if output_root else PROJECT
    art=output/"Assets/_Game/Resources/HarborArt"
    source=output/"ArtSource"
    art.mkdir(parents=True,exist_ok=True)
    source.mkdir(parents=True,exist_ok=True)
    window=bpy.context.window
    previous=window.scene
    scene=bpy.data.scenes.new("Sprout Harbor Kitchen Workshop")
    material=bpy.data.materials.new("Kitchen Pigments")
    material.use_nodes=True
    shader=next(n for n in material.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
    color=material.node_tree.nodes.new("ShaderNodeVertexColor")
    color.layer_name="Pigment"
    material.node_tree.links.new(color.outputs["Color"],shader.inputs["Base Color"])
    shader.inputs["Roughness"].default_value=.82
    reflection=Matrix.Diagonal((-1.0,1.0,1.0,1.0))
    try:
        window.scene=scene
        exports=(("OutdoorKitchen",(counter(),oven(),cauldron(),chopping_board())),
                 ("SoupBowl",(serving(),)), ("KitchenLadle",(ladle(),)))
        for label,parts in exports:
            root=bpy.data.objects.new("SH_"+label,None)
            scene.collection.objects.link(root)
            for part in parts:
                obj=part.mesh(scene,root,material)
                obj.data.transform(reflection)
                obj.data.flip_normals()
                obj.data.update()
            if only is not None and label not in only:
                continue
            for obj in scene.objects:
                obj.select_set(obj==root or obj.parent==root)
            bpy.context.view_layer.objects.active=root
            bpy.context.view_layer.update()
            bpy.ops.export_scene.fbx(filepath=str(art/(label+".fbx")),use_selection=True,
                object_types={"MESH","EMPTY"},axis_forward="-Z",axis_up="Y",
                apply_scale_options="FBX_SCALE_ALL",colors_type="SRGB",
                prioritize_active_color=True,bake_anim=False,add_leaf_bones=False)
        # Display the bowl and ladle at their authored stations in the source scene.
        scene.objects["SH_SoupBowl"].location=unity((-SLOT[0],SLOT[1],SLOT[2]))
        root.location=unity((-LADLE_REST[0],LADLE_REST[1],LADLE_REST[2]))
        root.rotation_euler=Vector(unity((.055,-.143,.820))).to_track_quat('-Y','Z').to_euler()
        bpy.context.view_layer.update()
        bpy.data.libraries.write(str(source/"KitchenWorkshop.blend"),{scene},compress=True)
        print("Kitchen source:",scene.name,"| serving plane:",SLOT)
    finally:
        window.scene=previous
        # Drop only temporary datablocks created by this build, including on export failure.
        meshes=[obj.data for obj in scene.objects if obj.type=="MESH"]
        for obj in list(scene.objects):
            bpy.data.objects.remove(obj,do_unlink=True)
        bpy.data.scenes.remove(scene)
        for mesh in meshes:
            if not mesh.users:
                bpy.data.meshes.remove(mesh)
        if not material.users:
            bpy.data.materials.remove(material)


if __name__ == "__main__":
    build()
