"""Tailor the market's striped cloth and load its two display baskets."""
from math import cos, pi, sin
from pathlib import Path
from runpy import run_path

ROOT = Path(__file__).resolve().parents[1]
House = run_path(str(ROOT / "Tools/model_cottage_detail.py"))["House"]
LINEN = 4


def roof_height(x, z):
    # Slack hangs between the cross rails. Fabric sits above both rails and
    # their side ties, then curves down across the unsupported outer span.
    middle = max(0, 1-(z/.48)**2)**1.45
    span = max(0, 1-(x/1.14)**2)
    outer = max(0, (abs(x)-1.22)/.23)
    overhang = max(0, min(1, (abs(z)-.62)/(.255 if z<0 else .185)))
    pleat = sin(pi*(x+1.45)*9/2.9)**2
    return (2.515 + .012*z - middle*(.153*span + .052*outer**2)
            - overhang**1.2*(.043 if z<0 else .010)
            - pleat*(.014 + .021*middle))


def add_canvas(awning):
    depths = (-.875,-.820,-.782,-.625,-.54,-.465,-.24,0,.24,.465,.55,.625,.805)
    cuts = (0,.065,.19,.335,.5,.665,.81,.935,1)
    canvas = (("527d72","689786","719e89"), ("d5bb8e","edd8af","f1deb7"))
    lining = ("50786a","d0b98f")
    edge = ("bcaa78","ba985f")
    uppers, lowers, apron = {}, {}, {}
    awning.grain(LINEN,(1,0,0))

    def roof_point(raw_x,z):
        slack = max(0,1-(z/.50)**2) * max(0,1-(raw_x/1.45)**2)
        x = raw_x + .050*sin(2.8*raw_x + 1.1*z)*slack
        return (x,roof_height(raw_x,z),z)

    for panel in range(9):
        style = panel%2
        start = -1.45 + panel*2.9/9
        xs = [start+u*2.9/9 for u in cuts]
        # Seam allowances darken where a narrow, raised overlap meets the
        # next bolt. World-metre UVs follow the original linen weave.
        for column,(left,right) in enumerate(zip(xs,xs[1:])):
            shade = canvas[style][1]
            if column==0:
                shade = ("acc1a0","99a68b")[style]
            elif column==len(xs)-2:
                shade = canvas[style][0]
            for row,(z0,z1) in enumerate(zip(depths,depths[1:])):
                top = [roof_point(x,z) for x,z in ((left,z0),(right,z0),(right,z1),(left,z1))]
                tint = edge[style] if row==1 else shade
                awning.panel(top,tint,(0,1,0),uppers)
                awning.soft[-1]=True
            if panel in (0,8) and column==(0 if panel==0 else len(xs)-2):
                # A corded selvage carries the outside edge, including the sag.
                x = left if panel==0 else right
                for z0,z1 in zip(depths,depths[1:]):
                    awning.beam(roof_point(x,z0),roof_point(x,z1),.012,"d5b982",n=5)

        # The lining needs the folds, but not the fine topstitch divisions.
        under_x = xs[::2]
        under_z = (depths[0],*depths[3:])
        for a,b in zip(under_x,under_x[1:]):
            for z0,z1 in zip(under_z,under_z[1:]):
                underside = [roof_point(x,z) for x,z in ((a,z0),(b,z0),(b,z1),(a,z1))]
                awning.panel([(x,y-.014,z) for x,y,z in underside],lining[style],(0,-1,0),lowers)
                awning.soft[-1]=True

        # Turn the cloth over the front lip and sew a curved, double-folded
        # hem. The nine lowest drip points coincide with the planted scene's runoff emitters.
        profiles = []
        for u,x in zip(cuts,xs):
            wave = sin(pi*u)
            hem_y = 2.286 - .124*wave**.85
            hem_z = -.888 - .035*wave
            y = roof_height(x,depths[0])
            needle = max(hem_y+.070,2.297+.036*max(0,1-3.15*abs(u-.5)))
            profiles.append([(x,y,-.875), (x,y-.009,-.908),
                (x,y-.032,-.940), (x,y-.061,-.948),
                (x,needle+.015,hem_z-.021), (x,needle,hem_z-.020),
                (x,hem_y+.052,hem_z-.017), (x,hem_y+.036,hem_z-.013),
                (x,hem_y+.023,hem_z-.009), (x,hem_y+.009,hem_z-.012),
                (x,hem_y,hem_z), (x,hem_y+.010,hem_z+.012),
                (x,hem_y+.045,hem_z+.013), (x,y-.041,-.879)])
        for column,(left,right) in enumerate(zip(profiles,profiles[1:])):
            main = canvas[style][0 if column==0 else 1]
            # A short chevron sewn into each teal drop is legible below the rail.
            chevron = "d6c390" if style==0 and 2<=column<=5 else main
            for k,tint in enumerate((main,canvas[style][2],main,main,chevron,main,main,
                                     edge[style],main,"e2c691",lining[style],lining[style],lining[style])):
                a,b,c,d = left[k],right[k],right[k+1],left[k+1]
                outside = (0,1,-1) if k<2 else (0,0,-1) if k<10 else (0,-1,1)
                awning.panel((a,b,c,d),tint,outside,apron)
                awning.soft[-1]=k not in (7,9,10)

    awning.grain(0)
    for x in (-1.225,1.225):
        for y in (2.375,2.402):
            awning.disk((x,y,-.55),.080,.012,.079,"ddc696",sides=8)
        awning.beam((x+.02,2.39,-.625),(x+.058,2.245,-.66),.011,"d2b58a",n=5)
        awning.beam((x+.018,2.39,-.625),(x-.032,2.278,-.68),.009,"b49b75",n=5)


def produce_basket(awning,x):
    awning.grain(1,(1,0,0))
    awning.box((x,1.155,.15),(.82,.067,.55),"916a4d",.018)
    # Three shaved splints bend over and under the same hardwood uprights.
    # Their changing depth makes the weave visible when the wood is in shadow.
    for axis,half_length,half_depth,stations in ((0,.40,.25,7),(2,.25,.40,5)):
        for sign in (-1,1):
            def at(s,y,d):
                if axis==0: return (x+s,y,.15+sign*(half_depth+d))
                return (x+sign*(half_depth+d),y,.15+s)
            grain = (1,0,0) if axis==0 else (0,0,1)
            awning.grain(1,(0,1,0))
            for i in range(stations):
                along=half_length*(2*i/(stations-1)-1)
                awning.beam(at(along,1.173,0),at(along,1.321,0),.011,"805f46",n=5)
            for row,col in enumerate(("b7875a","d1a679","ba8e62")):
                awning.grain(1,grain)
                verts={}
                for i in range(stations-1):
                    a=half_length*(2*i/(stations-1)-1)
                    b=half_length*(2*(i+1)/(stations-1)-1)
                    y=1.180+.045*row
                    dz=.013 if (i+row)%2 else -.013
                    top=(at(a,y+.036,dz),at(b,y+.036,-dz))
                    outside=(0,0,sign) if axis==0 else (sign,0,0)
                    awning.panel((at(a,y,dz),at(b,y,-dz),top[1],top[0]),col,outside,verts)
                    awning.panel((top[0],top[1],at(b,y+.036,-.018),at(a,y+.036,-.018)),
                                 "caa272",(0,1,0),verts)
            awning.grain(1,grain)
            awning.beam(at(-half_length,1.318,0),at(half_length,1.318,0),.018,"c59a68",n=8)


def add_produce(awning):
    for x in (-.62, .54):
        produce_basket(awning,x)
        awning.grain(0)
        for i, (dx, z) in enumerate(((-.21, .06), (.07, .035), (.21, .245), (-.145, .274))):
            color = ("d78268", "c67057", "dc9070", "ce7b60")[i] if x < 0 else ("d7a154", "dfb164", "c38d49", "d4a95e")[i]
            y = 1.293 + .015 * (i % 3)
            awning.ell((x + dx, y, z), (.128, .12 + .015 * (i % 2), .123), color, 10, 6)
            awning.beam((x + dx, y + .106, z), (x + dx + .022, y + .156, z + .011), .013, "765833", n=5)
            awning.panel([(x + dx, y + .123, z), (x + dx + .086, y + .137, z + .034),
                          (x + dx + .109, y + .16, z + .004), (x + dx + .045, y + .151, z - .021)], "799252", (0, 1, 0))


def make_canopy():
    awning = House()
    awning.name = "MarketAwning"
    add_canvas(awning)
    add_produce(awning)
    return awning

def build(output=ROOT):
    """Export the two independently toggled fixtures and their editable scene."""
    import bpy
    from mathutils import Matrix, Vector

    output=Path(output)
    assets=output/"Assets/_Game/Resources/HarborArt"
    source=output/"ArtSource/MarketFurniture.blend"
    assets.mkdir(parents=True,exist_ok=True)
    source.parent.mkdir(parents=True,exist_ok=True)
    scene=bpy.context.scene
    scene.name="Sprout Harbor Market Furniture"
    material=bpy.data.materials.new("Harbor Pigments")
    material.use_nodes=True
    nodes=material.node_tree.nodes
    paint=nodes.new("ShaderNodeVertexColor");paint.layer_name="Pigment"
    shader=next(n for n in nodes if n.type=="BSDF_PRINCIPLED")
    material.node_tree.links.new(paint.outputs["Color"],shader.inputs["Base Color"])
    shader.inputs["Roughness"].default_value=.82
    stall=run_path(str(ROOT/"Tools/model_market_stall.py"))["make_stall"]()
    groups={}
    for key,part in (("Stall",stall),("Awning",make_canopy())):
        root=bpy.data.objects.new("SH_"+key,None)
        scene.collection.objects.link(root)
        body=part.mesh(scene,root,material)
        groups[key]=(root,body)
    for area in bpy.context.screen.areas:
        if area.type=="VIEW_3D":
            view=area.spaces.active
            view.shading.color_type="VERTEX"
            view.region_3d.view_location=(0,0,1.26)
            view.region_3d.view_rotation=Vector((-.45,-1,-.61)).to_track_quat('-Z','Y')
            view.region_3d.view_distance=5.125
            view.region_3d.view_perspective="ORTHO"
    bpy.ops.wm.save_as_mainfile(filepath=str(source),compress=True,copy=True)
    for key,(root,body) in groups.items():
        body.data.transform(Matrix.Diagonal((-1.,1.,1.,1.)))
        body.data.flip_normals()
        body.data.update()
        for obj in scene.objects:obj.select_set(obj in (root,body))
        bpy.context.view_layer.objects.active=root
        bpy.context.view_layer.update()
        bpy.ops.export_scene.fbx(filepath=str(assets/(key+".fbx")),use_selection=True,
            object_types={"MESH","EMPTY"},axis_forward="-Z",axis_up="Y",apply_scale_options="FBX_SCALE_ALL",
            colors_type="SRGB",prioritize_active_color=True,bake_anim=False,add_leaf_bones=False)
        body.data.calc_loop_triangles()
        print(key,len(body.data.loop_triangles),"triangles")


if __name__=="__main__":
    import argparse
    import sys
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=ROOT)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build(args.output)
