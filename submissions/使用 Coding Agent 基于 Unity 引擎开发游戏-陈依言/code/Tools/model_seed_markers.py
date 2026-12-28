"""Make the three planted-crop markers with the orchard's single vertex-paint material."""
from math import cos, radians, sin, tau
from pathlib import Path
import runpy
import sys

import bpy
from mathutils import Matrix, Vector


ROOT = Path(__file__).resolve().parents[1]
NAMES = ("Radish", "Pumpkin", "Strawberry")
SIZES = {"Radish": (.118,.111), "Pumpkin": (.143,.101), "Strawberry": (.123,.109)}


def make_marker(crop, part_type, unity):
    part = part_type("PlantTag" + crop)
    # The pointed stake rises from the local origin. Its rectangular shoulders
    # sit behind the slanted sign, while its darker narrow edge stays visible.
    corners = [(-.003,0),(.003,0),(.018,.029),(.018,.161),(-.018,.161),(-.018,.029)]
    start = len(part.verts)
    for depth in (-.007,.011):
        part.verts.extend(unity((x,y,y*.12+depth)) for x,y in corners)
    n = len(corners)
    part.face(range(start+n-1,start-1,-1),"ba9467")
    part.face(range(start+n,start+2*n),"936f4e")
    for i in range(n):
        j = (i+1)%n
        part.face((start+i,start+j,start+n+j,start+n+i),"9e7853")

    width,height = SIZES[crop]
    tilt = radians(34)
    def surface(x,y,d):
        return unity((x*width, .165+y*height*cos(tilt)+d*sin(tilt),
                      .012+y*height*sin(tilt)-d*cos(tilt)))

    def ring(points, scale, d):
        start = len(part.verts)
        part.verts.extend(surface(x*scale,y*scale,d) for x,y in points)
        return list(range(start,len(part.verts)))

    def facing(points):
        signed_area=sum(p[0]*q[1]-p[1]*q[0] for p,q in zip(points,points[1:]+points[:1]))
        return points if signed_area>0 else list(reversed(points))

    def ink(points,d,color):
        part.face(reversed(ring(facing(points),1,d)),color)

    def oval(x,y,rx,ry,d,color,sides=12):
        ink([(x+rx*cos(tau*i/sides),y+ry*sin(tau*i/sides)) for i in range(sides)],d,color)

    # Faceted wood rim catches a little light against wet soil. Each cut
    # follows the crop graphic: tall root, wide squash or pointed berry.
    outlines = {
        "Radish":[(-.75,-.90),(-.98,-.62),(-.98,.66),(-.64,.97),(.64,.97),
                  (.98,.66),(.98,-.64),(.74,-.90)],
        "Pumpkin":[(-.77,-.85),(-1,-.53),(-1,.52),(-.75,.90),(.75,.90),
                   (1,.52),(1,-.53),(.77,-.85)],
        "Strawberry":[(0,-1),(-.78,-.69),(-.99,-.37),(-.99,.62),(-.72,.94),
                      (.72,.94),(.99,.62),(.99,-.37),(.78,-.69)]}
    outline = facing(outlines[crop])
    back = ring(outline,.95,-.009)
    edge = ring(outline,1,-.003)
    lip = ring(outline,1,.008)
    face = ring(outline,.92,.014)
    part.face(back,"8a6547")
    for low,high,tint in ((back,edge,"967252"),(edge,lip,"ae865a"),(lip,face,"d6b381")):
        for i in range(len(low)):
            j=(i+1)%len(low)
            part.face((low[i],high[i],high[j],low[j]),tint)
    part.face(reversed(face),"79573f")

    if crop=="Radish":
        # A long ivory taproot contrasts with the round pink shoulder and leaves.
        ink([(-.69,-.68),(-.56,-.46),(-.51,-.23),(-.53,-.03),(-.45,.18),
             (-.28,.28),(-.03,.29),(.18,.20),(.26,.02),(.21,-.16),
             (.02,-.30),(-.25,-.40),(-.46,-.52)],.016,"fff0cc")
        ink([(-.51,-.04),(-.44,.16),(-.28,.28),(-.03,.29),(.18,.20),
             (.26,.02),(.19,-.15),(.02,-.24),(-.24,-.14)],.0172,"e07272")
        ink([(-.42,.04),(-.31,.17),(-.17,.20),(-.23,.12)],.0184,"f9b395")
        ink([(-.05,.24),(-.27,.43),(-.30,.67),(-.12,.60),(.03,.37),
             (.09,.64),(.29,.80),(.31,.57),(.17,.33),(.44,.53),(.65,.55),
             (.55,.38),(.26,.23),(.08,.20)],.0186,"9dbb69")
    elif crop=="Pumpkin":
        ink([(-.12,.27),(-.09,.46),(.02,.65),(.24,.73),(.29,.59),
             (.12,.47),(.09,.26)],.016,"aec67b")
        oval(0,-.08,.79,.43,.017,"dd863d",18)
        oval(-.22,-.07,.30,.44,.0183,"f0a044")
        oval(.26,-.07,.32,.43,.0184,"f4a247")
        oval(.015,-.06,.27,.48,.020,"ffcb65",14)
    else:
        ink([(-.71,.29),(-.62,.44),(-.38,.50),(-.10,.43),(.02,.39),
             (.33,.49),(.59,.42),(.71,.22),(.67,-.01),(.43,-.32),
             (.07,-.70),(-.07,-.73),(-.44,-.38),(-.67,-.05)],.016,"e45c63")
        ink([(-.04,.38),(-.37,.47),(-.55,.62),(-.20,.60),(-.04,.72),
             (.06,.80),(.11,.63),(.39,.66),(.55,.55),(.29,.50),(.41,.38),
             (.13,.40),(.02,.26),(-.09,.35),(-.26,.29)],.018,"a5bd6a")
        for x,y in ((-.36,.18),(.01,.11),(.38,.15),(-.20,-.15),(.19,-.22)):
            ink([(x-.050,y+.054),(x+.042,y+.058),(x+.060,y+.011),(x-.006,y-.079)],
                .0192,"ffe39b")
    return part


def build(project=ROOT, output=None):
    project = Path(project)
    output = Path(output) if output else project
    models = output/"Assets/_Game/Resources/HarborArt"
    source = output/"ArtSource/SeedMarkers.blend"
    models.mkdir(parents=True,exist_ok=True)
    source.parent.mkdir(parents=True,exist_ok=True)
    shared = runpy.run_path(str(project/"Tools/model_harbor.py"))
    scene = bpy.data.scenes.new("Seed markers")
    bpy.context.window.scene = scene
    pigment = bpy.data.materials.new("Seed Marker Pigments")
    pigment.use_nodes = True
    nodes = pigment.node_tree.nodes
    paint = nodes.new("ShaderNodeVertexColor")
    paint.layer_name = "Pigment"
    diffuse = next(node for node in nodes if node.type=="BSDF_PRINCIPLED")
    pigment.node_tree.links.new(paint.outputs["Color"],diffuse.inputs["Base Color"])
    diffuse.inputs["Roughness"].default_value=.85
    tags = []
    for i,crop in enumerate(NAMES):
        tag = make_marker(crop,shared["Part"],shared["unity"]).mesh(scene,None,pigment)
        tag.location.x = (i-1)*.34
        tags.append(tag)
    for area in bpy.context.screen.areas:
        if area.type=="VIEW_3D":
            view = area.spaces.active
            view.shading.color_type = "VERTEX"
            view.region_3d.view_distance = 1.19
            view.region_3d.view_location = (0,0,.15)
            view.region_3d.view_rotation = Vector((-.14,-.81,-.60)).to_track_quat('-Z','Y')
            view.region_3d.view_perspective = 'ORTHO'
    bpy.ops.wm.save_as_mainfile(filepath=str(source),compress=True,copy=True)

    for tag in tags:
        tag.location = (0,0,0)
        tag.data.transform(Matrix.Diagonal((-1.,1.,1.,1.)))
        tag.data.flip_normals()
        tag.data.update()
        for other in tags: other.select_set(other==tag)
        bpy.context.view_layer.objects.active = tag
        bpy.context.view_layer.update()
        bpy.ops.export_scene.fbx(filepath=str(models/(tag.name+".fbx")),use_selection=True,
            object_types={"MESH"},axis_forward="-Z",axis_up="Y",apply_scale_options="FBX_SCALE_ALL",
            colors_type="SRGB",prioritize_active_color=True,bake_anim=False,add_leaf_bones=False)
        tag.data.calc_loop_triangles()
        print(tag.name,len(tag.data.loop_triangles),"triangles")


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build(output=args.output)
