"""Author the original river insects and bamboo net in Blender."""
from math import cos, sin, tau
from pathlib import Path
from runpy import run_path

import bpy

ROOT = Path(__file__).resolve().parents[1]
base = run_path(str(ROOT / "Tools/model_harbor.py"))
mirror = run_path(str(ROOT / "Tools/model_cottage_detail.py"))["mirror_for_unity"]
Part, unity = base["Part"], base["unity"]

OUTLINE = [(0.025,.038),(.059,.159),(.126,.228),(.223,.229),(.304,.166),
           (.318,.083),(.287,.031),(.251,-.003),(.257,-.068),(.221,-.129),
           (.151,-.158),(.099,-.143),(.043,-.088),(.024,-.025)]


def butterfly(side, palette, tails):
    part = Part("WingLeft" if side < 0 else "WingRight")
    edge, base_color, warm, mark = palette
    border = list(OUTLINE)
    if tails:
        border[9:12] = [(.221,-.122),(.185,-.202),(.162,-.154),(.106,-.144)]
    inset = [(.143 + (x - .143)*.84, .043 + (z - .043)*.84) for x, z in border]
    layers = []
    for sign in (-1, 1):
        start = len(part.verts)
        layers.append(start)
        points = border + inset + [(.111,.054)]
        part.verts.extend(unity((side*x,sign*(.007+x*.047),z)) for x,z in points)
        count = len(border)
        reverse = sign != side
        for i in range(count):
            j = (i + 1) % count
            ids = (start+i,start+j,start+count+j,start+count+i)
            part.face(ids[::-1] if reverse else ids,edge)
            ids = (start+count+i,start+count+j,start+2*count)
            part.face(ids[::-1] if reverse else ids,warm if border[i][1] < .016 else base_color)
        for x,z,sx,sz in ((.233,.138,.022,.014),(.279,.101,.014,.010),
                          (.177,.177,.014,.007),(.175,-.082,.020,.014),(.130,-.101,.012,.007)):
            part.ell((side*x,sign*(.011+x*.047),z),(sx,.006,sz),mark,8,4)
    n = len(border)
    front, back = layers
    for i in range(n):
        j = (i+1)%n
        ids = (front+i,front+j,back+j,back+i)
        part.face(ids if side < 0 else ids[::-1], edge)
    return part


def insect_body(firefly):
    body = Part("Thorax")
    ink = "374348" if not firefly else "384d63"
    body.ell((0,0,.033),(.039,.039,.075),ink,12,5)
    body.ell((0,0,.106),(.032,.032,.041),"5a4f4c" if not firefly else "597269",12,5)
    body.ell((0,-.004,-.074),(.038,.031,.077),ink,12,5)
    for side in (-1,1):
        body.ell((side*.027,.007,.116),(.013,.016,.020),"282a32",9,4)
        body.beam((side*.015,.015,.132),(side*.048,.032,.178),.005,ink,.004,n=5)
        body.beam((side*.048,.032,.178),(side*.077,.028,.212),.004,ink,n=5)
        body.ell((side*.077,.028,.212),(.009,.006,.014),"d4a875",8,4)
        for z in (.024,-.012,-.050):
            body.beam((side*.020,-.014,z),(side*.052,-.034,z-.024),.005,ink,n=5)
    return body


def fire_wing(side):
    p = Part("WingLeft" if side < 0 else "WingRight")
    p.ell((side*.108,.016,-.055),(.114,.009,.058),"8f9e9c",13,4)
    p.ell((side*.056,.026,-.065),(.044,.013,.062),"5c756c",12,4)
    return p


def bug_net():
    p = Part("BambooNet")
    p.beam((0,-.040,-.13),(0,-.192,.77),.028,"c49d70",.018,n=11)
    for z in (-.114,-.079,-.039,.008,.045):
        p.beam((0,-.04-.152*(z+.13)/.9,z),(0,-.045-.152*(z+.13)/.9,z+.014),
               .031,"76685e",n=10)
    p.beam((-.10,-.205,.79),(.105,-.205,.79),.022,"aa865d",n=9)
    n = 16
    coords = [(cos(tau*i/n),sin(tau*i/n)) for i in range(n)]
    threads = []
    for level in (0,1,2,3):
        radius = (.224,.173,.109,.032)[level]
        z = (.78,.71,.609,.508)[level]
        ring = [(x*radius,y*radius - level*.027,z) for x,y in coords]
        threads.append(ring)
        for i,a in enumerate(ring):
            p.beam(a,ring[(i+1)%n],.013 if level==0 else .0036,
                   "ba926a" if level==0 else "e9d9b9",n=5)
        if level:
            for i,a in enumerate(ring):
                p.beam(a,threads[level-1][(i+level%2)%n],.0036,"f1e6c9",n=5)
    return p


def main():
    glow = Part("InsectGlow")
    glow.ell((0,-.012,-.146),(.041,.038,.070),"deed98",15,6)
    pairs = [
        ("InsectApricot", [insect_body(False)] +
         [butterfly(side,("64495d","dd8058","eda46d","fff0a9"),False) for side in (-1,1)]),
        ("InsectRiverBlue", [insect_body(False)] +
         [butterfly(side,("374362","70adc1","5573a1","d9eff0"),True) for side in (-1,1)]),
        ("InsectMossLantern", [insect_body(True),fire_wing(-1),fire_wing(1),glow]),
        ("InsectNet", [bug_net()]),
    ]
    scene = bpy.data.scenes.new("Sprout Harbor insect workbench")
    bpy.context.window.scene = scene
    paint = bpy.data.materials.new("Harbor insect pigments")
    paint.use_nodes = True
    colors = paint.node_tree.nodes.new("ShaderNodeVertexColor")
    colors.layer_name = "Pigment"
    main_node = next(node for node in paint.node_tree.nodes if node.type == "BSDF_PRINCIPLED")
    paint.node_tree.links.new(colors.outputs["Color"], main_node.inputs["Base Color"])
    groups = []
    for index,(name,parts) in enumerate(pairs):
        root = bpy.data.objects.new(name,None)
        scene.collection.objects.link(root)
        root.location.x = index * .91
        nodes = []
        for part in parts:
            node = part.mesh(scene,root,paint)
            node.name = f"{name}_{part.name}"
            nodes.append(node)
        groups.append((root,nodes))
    bpy.data.libraries.write(str(ROOT/"ArtSource/InsectWorkshop.blend"),{scene},compress=True)
    for root,nodes in groups:
        bpy.ops.object.select_all(action="DESELECT")
        root.location.x = 0
        root.select_set(True)
        for obj in nodes:
            mirror(obj.data)
            obj.location.x = -obj.location.x
            obj.select_set(True)
        bpy.context.view_layer.objects.active = root
        bpy.ops.export_scene.fbx(filepath=str(base["GAME_ART"]/(root.name+".fbx")),
            use_selection=True,object_types={"MESH","EMPTY"},axis_forward="-Z",axis_up="Y",
            apply_scale_options="FBX_SCALE_ALL",colors_type="SRGB",prioritize_active_color=True,bake_anim=False)
        print(f"SPROUT_INSECT_MODEL {root.name} parts={len(nodes)}")


if __name__ == "__main__":
    main()
