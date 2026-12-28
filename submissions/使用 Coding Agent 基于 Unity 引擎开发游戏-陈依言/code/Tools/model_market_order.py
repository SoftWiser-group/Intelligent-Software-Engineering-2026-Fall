"""Build the market order sign with the Harbor vertex-paint model helpers."""
from math import cos, pi, sin
from pathlib import Path
import runpy

import bpy
from mathutils import Matrix


def make_sign(craft):
    p = craft["House"]("MarketOrderSign")
    unity = craft["unity"]
    wood, paper = craft["WOOD"], craft["PLASTER"]

    def relief(outline, front, back, tint):
        # XY outlines run counterclockwise, with the display surface facing -Z.
        area = sum(x*outline[(i+1) % len(outline)][1] - y*outline[(i+1) % len(outline)][0]
                   for i, (x, y) in enumerate(outline))
        outline = outline if area > 0 else list(reversed(outline))
        offset = len(p.verts)
        n = len(outline)
        for z in (front, back):
            p.verts.extend(unity((x, y, z)) for x, y in outline)
        p.face(reversed(range(offset, offset+n)), tint)
        p.face(range(offset+n, offset+2*n), tint)
        for i in range(n):
            j = (i+1) % n
            p.face((offset+i, offset+j, offset+n+j, offset+n+i), tint)

    def oval(x, y, rx, ry, surface, tint, n=16):
        points = [(x+rx*cos(2*pi*i/n), y+ry*sin(2*pi*i/n)) for i in range(n)]
        relief(points, surface, surface+.0025, tint)

    # The two feet spread fore and aft so the notice stands on sloping paths.
    for x in (-.285, .285):
        p.grain(wood,(0,0,1))
        p.box((x,.040,.015),(.125,.080,.405),"896247",.024)
        p.grain(wood,(0,1,0))
        p.box((x,.621,.004),(.084,1.218,.088),"a57850",.014)
        p.box((x,.170,-.048),(.090,.056,.028),"bd915d",.008)
        p.timber((x,.085,.176),(x,.556,.047),.044,.040,"9b7657",face=(1,0,0))
    p.timber((-.296,.326,.033),(.296,.326,.033),.068,.059,"986c48")
    p.grain(wood,(0,1,0))
    p.box((0,.937,0),(.760,.755,.118),"956a47",.030)
    for i, tint in enumerate(("ba895a","c19260","b88757")):
        p.box((-.238+i*.238,.935,-.069),(.229,.694,.045),tint,.016)
    p.grain(wood,(1,0,0))
    p.box((0,.584,-.052),(.791,.082,.131),"a4754c",.020)
    p.timber((-.305,.655,.067),(.305,1.191,.067),.067,.033,"a6815b")
    p.grain(wood,(1,0,0))
    relief([(-.410,1.275),(.410,1.275),(.403,1.337),(.251,1.355),
            (.060,1.427),(0,1.450),(-.059,1.434),(-.244,1.366),(-.400,1.348)],
           -.104,.086,"a77a51")
    relief([(-.392,1.308),(-.239,1.334),(-.050,1.401),(0,1.415),
            (.062,1.394),(.238,1.329),(.385,1.304),(.239,1.341),
            (.062,1.411),(0,1.434),(-.055,1.419),(-.248,1.351)],
           -.108,-.103,"d5ad75")
    # The lower-right corner lifts onto a second faceted piece of paper.
    p.grain(paper,(1,0,0))
    relief([(-.290,.645),(.231,.654),(.281,.706),(.286,1.241),
            (-.268,1.251),(-.289,1.222)],-.106,-.090,"dac193")
    relief([(-.273,.652),(.215,.664),(.269,.719),(.276,1.229),
            (-.255,1.240),(-.278,1.211)],-.117,-.106,"f6e5bb")
    relief([(.213,.663),(.271,.720),(.217,.716)],-.122,-.116,"dcb787")
    p.grain(0)
    p.box((0,1.221,-.119),(.158,.042,.026),"686553",.009)
    p.box((0,1.237,-.131),(.114,.018,.016),"ac9a68",.005)
    # A large block-printed radish reads even at gameplay camera distance.
    relief([(-.157,1.017),(-.119,1.040),(-.061,1.030),(-.035,1.001),
            (-.041,.957),(-.084,.919),(-.131,.891),(-.156,.863),
            (-.149,.911),(-.170,.950),(-.175,.990)],-.123,-.117,"bf6551")
    relief([(-.112,1.026),(-.151,1.053),(-.166,1.086),(-.156,1.094),
            (-.121,1.077),(-.110,1.094),(-.119,1.126),(-.106,1.141),
            (-.086,1.107),(-.084,1.073),(-.057,1.105),(-.016,1.112),
            (-.028,1.083),(-.065,1.056),(-.089,1.026)],-.125,-.117,"628571")
    relief([(-.157,.991),(-.149,1.002),(-.119,1.009),(-.132,.998)],
           -.126,-.123,"e3a682")
    for x,y,width in ((.032,1.064,.174),(.032,1.019,.118),(-.196,.828,.235)):
        relief([(x,y), (x+width,y+.004), (x+width-.008,y+.016),(x+.007,y+.014)],
               -.123,-.117,"b49a70")
    cx, cy = .133,.826
    seal = []
    for i in range(36):
        radius = (.075,.076,.070)[i % 3]
        angle = 2*pi*i/36
        seal.append((cx+radius*cos(angle),cy+radius*sin(angle)))
    relief(seal,-.128,-.117,"c75f43")
    oval(cx,cy,.051,.051,-.131,"e3895e")
    relief([(.103,.825),(.124,.801),(.168,.850),(.162,.859),(.123,.824),
            (.112,.835)],-.135,-.131,"fff0c6")
    for x in (-.352,.352):
        oval(x,1.299,.014,.014,-.112,"6c5849",10)
        oval(x,.580,.012,.012,-.121,"755a46",10)
    return p


def build(project=None, output=None):
    project = Path(project) if project else Path(__file__).resolve().parents[1]
    output = Path(output) if output else project/"Assets/_Game/Resources/HarborArt/MarketOrderSign.fbx"
    craft = runpy.run_path(str(project/"Tools/model_cottage_detail.py"))
    scene = bpy.data.scenes.new("Market Order Sign Workshop")
    window = bpy.context.window
    previous = window.scene
    material = bpy.data.materials.new("Market Order Pigment")
    material.use_nodes = True
    nodes = material.node_tree.nodes
    shader = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
    paint = nodes.new("ShaderNodeVertexColor")
    paint.layer_name = "Pigment"
    material.node_tree.links.new(paint.outputs["Color"], shader.inputs["Base Color"])
    shader.inputs["Roughness"].default_value = .82
    try:
        window.scene = scene
        part = make_sign(craft)
        obj = part.mesh(scene, None, material)
        obj.data.transform(Matrix.Diagonal((-1.0,1.0,1.0,1.0)))
        obj.data.flip_normals()
        obj.data.update()
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.context.view_layer.update()
        bpy.ops.export_scene.fbx(filepath=str(output),use_selection=True,object_types={"MESH"},
            axis_forward="-Z",axis_up="Y",apply_scale_options="FBX_SCALE_ALL",
            colors_type="SRGB",prioritize_active_color=True,bake_anim=False,add_leaf_bones=False)
        print("Model dimensions XYZ in Blender",tuple(round(v,3) for v in obj.dimensions))
        print("Triangles",sum(len(f.vertices)-2 for f in obj.data.polygons),
              "vertex pigments",len(set(part.tints)),"material slots",len(obj.material_slots))
    finally:
        window.scene = previous
        for obj in list(scene.objects):
            mesh = obj.data
            bpy.data.objects.remove(obj,do_unlink=True)
            bpy.data.meshes.remove(mesh)
        bpy.data.scenes.remove(scene)
        bpy.data.materials.remove(material)


if __name__ == "__main__":
    build()
