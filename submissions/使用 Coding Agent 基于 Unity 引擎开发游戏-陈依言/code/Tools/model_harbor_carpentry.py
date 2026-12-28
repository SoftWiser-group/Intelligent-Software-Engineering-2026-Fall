"""Build the riverside salvage, carpenter's table, and jointed wooden fish."""
from math import cos, pi, sin
from pathlib import Path
from runpy import run_path

import bpy

ROOT = Path(__file__).resolve().parents[1]
workshop = run_path(str(ROOT / "Tools/model_cottage_detail.py"))
House = workshop["House"]
WOOD, CLAY = workshop["WOOD"], workshop["CLAY"]
mirror_for_unity = workshop["mirror_for_unity"]
OAK = ("bd9069", "c89a72", "ad7e59")
IRON, BRASS, BLUE = "505a60", "ba9563", "577176"


def table():
    p = House("CarpenterJoinery")
    for x in (-.60, .60):
        for z in (-.237, .237):
            p.timber((x,.014,z),(x,.85,z),.11,.105,BLUE)
        p.timber((x,.227,-.286),(x,.227,.286),.066,.076,BLUE,face=(1,0,0))
    for z in (-.259,.259):
        p.timber((-.665,.729,z),(.665,.729,z),.115,.069,BLUE)
        p.timber((-.66,.245,z),(.66,.245,z),.14,.078,OAK[2])
    for i,z in enumerate((-.24,-.12,0,.12,.24)):
        p.timber((-.728,.841,z),(.728,.841,z),.115,.068,OAK[i%3],face=(0,1,0))
    for i,z in enumerate((-.17,0,.17)):
        p.timber((-.645,.32,z),(.645,.32,z),.157,.047,OAK[i],face=(0,1,0))

    # The open vise and its screw read from the approach to the worktop.
    p.grain(0)
    p.box((.516,.754,-.327),(.275,.123,.188),IRON,.016)
    for z in (-.373,-.277):
        p.timber((.365,.828,z),(.666,.828,z),.068,.090,OAK[2])
    p.beam((.513,.761,-.449),(.513,.761,-.529),.022,IRON,n=10)
    p.beam((.415,.761,-.527),(.612,.761,-.527),.014,BRASS,n=9)
    p.ell((.420,.761,-.527),(.024,.021,.022),IRON,8,4)
    p.ell((.608,.761,-.527),(.024,.021,.022),IRON,8,4)

    # A half-planed offcut, drawknife and mallet tell players what the table is for.
    p.timber((-.64,.910,.10),(.17,.910,.12),.177,.080,"d9b088",face=(0,1,0))
    p.timber((-.23,.888,-.118),(-.017,.888,-.213),.038,.032,"805f49",face=(0,1,0))
    p.grain(0)
    p.box((-.027,.898,-.214),(.101,.074,.089),"9d7151",.022)
    p.panel(((-.59,.880,-.18),(-.41,.881,-.143),(-.38,.895,-.188),(-.57,.895,-.223)),IRON,(0,1,0))
    for x in (-.60,-.374):
        p.beam((x,.894,-.204),(x,.901,-.273),.019,"b58763",n=10)
    for x,z,angle in ((-.35,.15,.30),(-.19,.19,1.5),(.04,.10,2.6)):
        arc = [(x+.034*cos(angle+i*.31), .929+.010*sin(i*.43), z+.032*sin(angle+i*.31))
               for i in range(9)]
        for a,b in zip(arc,arc[1:]):
            p.beam(a,b,.006,"e9c994",n=5)

    # Oilcloth apron hangs from the lower shelf alongside two rough boards.
    p.panel(((-.12,.356,-.241),(.18,.356,-.240),(.20,.13,-.293),(-.14,.16,-.310)),
            "bd896f",(0,0,-1))
    p.timber((-.56,.395,-.183),(.18,.395,-.176),.117,.049,OAK[1],face=(0,1,0))
    p.timber((-.50,.448,-.184),(.32,.448,-.177),.112,.049,OAK[2],face=(0,1,0))
    return p


def driftwood():
    p = House("DriftGrain")
    p.timber((-.235,.067,-.023),(.205,.096,.054),.101,.106,"a38165",face=(0,1,0))
    p.timber((-.005,.091,.024),(.104,.123,-.123),.060,.062,"b89472",face=(0,1,0))
    p.timber((-.145,.038,.094),(.122,.050,.134),.057,.066,"967358",face=(0,1,0))
    p.grain(WOOD)
    for x,z,d in ((.195,.054,-1),(-.231,-.023,1)):
        p.ell((x,.097 if d<0 else .067,z),(.010,.042,.045),"dec19b",10,5)
        p.ell((x-d*.010,.098 if d<0 else .066,z),(.004,.021,.024),"a48062",9,4)
    return p


def riverstone():
    p = House("RiverPebbleLayers")
    p.grain(CLAY)
    for x,z,s,opaque in ((-.10,.01,1.0,"8e9fa2"),(.129,-.035,.72,"ad9c87"),(.048,.104,.47,"a9adb2")):
        p.ell((x,.053*s,z),(.139*s,.078*s,.100*s),opaque,11,5)
        p.ell((x-.025*s,.109*s,z-.013*s),(.081*s,.009*s,.036*s),"c8c3b4",9,4)
    return p


def fish_stand():
    p = House("PegAndFoot")
    p.grain(CLAY)
    p.box((-.23,.069,0),(.374,.131,.374),"999e94",.046)
    p.box((-.23,.127,0),(.303,.053,.303),"bab6a0",.023)
    p.timber((-.248,.12,0),(-.247,1.172,0),.103,.102,"af8864")
    p.timber((-.301,1.116,0),(.226,1.120,0),.090,.085,OAK[1],face=(0,1,0))
    p.timber((-.243,.908,0),(-.038,1.102,0),.057,.058,OAK[2])
    p.grain(0)
    p.box((-.246,.171,0),(.117,.064,.118),IRON,.011)
    for x in (-.248,.089):
        p.beam((x,1.097,-.050),(x,1.097,-.043),.017,BRASS,n=8)
    p.beam((.061,1.076,0),(.061,1.044,0),.019,BRASS,n=9)
    return p


def carved(p, outline, depth, tones):
    p.grain(WOOD,(1,0,0))
    center = tuple(sum(v[i] for v in outline)/len(outline) for i in range(2))
    rings = [[(center[0]+(x-center[0])*scale,center[1]+(y-center[1])*scale,z)
              for x,y in outline] for scale,z in ((.84,-depth),(1,-depth*.61),(1,depth*.61),(.84,depth))]
    p.panel(rings[0],tones[0],(0,0,-1))
    p.panel(rings[-1],tones[1],(0,0,1))
    for index,(lo,hi) in enumerate(zip(rings,rings[1:])):
        for i in range(len(outline)):
            j = (i+1)%len(outline)
            nx = lo[i][0]+lo[j][0]-2*center[0]
            ny = lo[i][1]+lo[j][1]-2*center[1]
            p.panel((lo[i],lo[j],hi[j],hi[i]),tones[2+index%2],(nx,ny,0))


def fish_body():
    p = House("HandCarvedFish")
    carved(p,[(-.349,-.227),(-.281,-.160),(-.144,-.139),
              (-.080,-.084),(.018,-.132),(.172,-.181),(.238,-.205),(.238,-.256),
              (.111,-.280),(-.037,-.323),(-.217,-.314),(-.309,-.268)],
           .046,("df9a63","d48b59","b7744d","efae74"))
    p.grain(0)
    for x in (-.202,.112):
        p.beam((0,0,0),(x,-.169,0),.007,"a0886e",n=6)
    p.ell((0,.005,0),(.019,.017,.013),BRASS,9,4)
    for side in (-1,1):
        z = side*.045
        p.ell((-.240,-.213,z),(.027,.021,.008),"fff0c9",11,5)
        p.ell((-.246,-.212,z+side*.007),(.012,.013,.005),"373a40",10,5)
        p.beam((-.169,-.179,z),(-.144,-.242,z),.009,"b17151",n=6)
        for x,y in ((-.076,-.215),(-.004,-.193),(.071,-.209),(-.026,-.265),(.049,-.258)):
            p.beam((x-.024,y,z),(x,y-.011,z),.006,"f4c594",n=5)
            p.beam((x,y-.011,z),(x+.021,y,z),.006,"f4c594",n=5)
        p.beam((.231,-.23,z*.7),(.231,-.23,z*1.11),.015,BRASS,n=9)
    return p


def fish_tail():
    p = House("ForkedTail")
    carved(p,[(-.011,.025),(.084,.036),(.222,.104),(.252,.085),(.208,0),
              (.240,-.079),(.211,-.096),(.086,-.040),(-.010,-.026)],
           .032,("679092","72999b","557576","8db0a9"))
    p.grain(0)
    p.beam((0,0,-.032),(0,0,.032),.013,BRASS,n=10)
    return p


def build():
    scene = bpy.data.scenes.new("Harbor Carpentry")
    bpy.context.window.scene = scene
    material = bpy.data.materials.new("Painted Shore Materials")
    material.use_nodes = True
    pigment = material.node_tree.nodes.new("ShaderNodeVertexColor")
    pigment.layer_name = "Pigment"
    surface = next(node for node in material.node_tree.nodes if node.type == "BSDF_PRINCIPLED")
    material.node_tree.links.new(pigment.outputs["Color"],surface.inputs["Base Color"])
    objects = []
    for i,(name,part) in enumerate((("CarpenterBench",table()),("DriftBranch",driftwood()),
                                   ("RiverPebbles",riverstone()),("WindFishStand",fish_stand()),
                                   ("WindFishBody",fish_body()),("WindFishTail",fish_tail()))):
        root = bpy.data.objects.new(name,None)
        scene.collection.objects.link(root)
        mesh = part.mesh(scene,root,material)
        root.location.x = i*1.32
        if i in (4,5):
            root.location.z = 1.044 if i == 4 else .814
        objects.append((root,mesh))

    bpy.data.libraries.write(str(ROOT/"ArtSource/HarborCarpentry.blend"),{scene},compress=True)
    for root,mesh in objects:
        root.location = (0,0,0)
        mirror_for_unity(mesh.data)
        bpy.ops.object.select_all(action="DESELECT")
        for obj in (root,mesh):
            obj.select_set(True)
        bpy.context.view_layer.objects.active = root
        bpy.ops.export_scene.fbx(
            filepath=str(ROOT/"Assets/_Game/Resources/HarborArt"/(root.name+".fbx")),
            use_selection=True,object_types={"EMPTY","MESH"},axis_forward="-Z",axis_up="Y",
            apply_scale_options="FBX_SCALE_ALL",colors_type="SRGB",prioritize_active_color=True,bake_anim=False)
        mesh.data.calc_loop_triangles()
        print(f"SPROUT_CARPENTRY_MODEL asset={root.name} triangles={len(mesh.data.loop_triangles)}")


if __name__ == "__main__":
    build()
