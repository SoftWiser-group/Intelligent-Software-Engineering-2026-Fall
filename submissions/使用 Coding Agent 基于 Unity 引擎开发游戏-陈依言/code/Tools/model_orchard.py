"""Author the two unfruited crowns, three pickable mandarins and a jam jar in Unity metres."""
from math import cos, sin, pi
from pathlib import Path
import random
import runpy
import sys
import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
workshop = runpy.run_path(str(ROOT / "Tools/model_harbor.py"))
unity = workshop["unity"]
Part = workshop["Part"]
House = runpy.run_path(str(ROOT / "Tools/model_cottage_detail.py"))["House"]
add_trunk = runpy.run_path(str(ROOT / "Tools/model_tree_trunk.py"))["add_trunk"]

def folded_leaf(part, root, axis, width, tint):
    side = Vector((axis.z,0,-axis.x)).normalized()*width
    ridge = root + axis*.55 + Vector((0,width*.55,0))
    back = root + axis*.5 - Vector((0,width*.24,0))
    points = [root, root+axis*.38+side, root+axis*.74+side*.72, root+axis,
              root+axis*.64-side*.88, root+axis*.32-side, ridge, back]
    points = [Vector(unity(p)) for p in points]
    origin = len(part.verts)
    part.verts.extend(tuple(p) for p in points)
    center = sum(points,Vector((0,0,0)))/len(points)
    for i in range(6):
        for k in (6,7):
            ids = [i,(i+1)%6,k]
            a,b,c = (points[j] for j in ids)
            if (b-a).cross(c-a).dot((a+b+c)/3-center)<0:
                ids.reverse()
            if isinstance(tint, tuple):
                shade = tint[2] if k == 7 else tint[0 if i < 3 else 1]
            else:
                shade = tint
            part.face([origin+j for j in ids],shade)


def layer_boundary(angle, seed):
    return 1 + .105*sin(3*angle+seed) + .064*cos(5*angle-seed*1.3) + .038*sin(8*angle+seed*.73)


def leaf_layer(tree,level,center,radius,palette,rng):
    x,y,z=center
    profiles=[(.14,-.29),(.77,-.24),(1.,-.115),(.97,.075),(.86,.235),(.57,.46),(.19,.55),(.015,.57)]
    count=58
    begin=len(tree.verts)
    seed=level*2.11
    def point(angle,rad,height):
        scallop=.5+.5*cos((9+level)*angle + .45*sin(3*angle)+seed)
        droop=(.27*scallop**1.5 + .11*cos(3*angle+seed))*rad**3
        radiusAt=radius*rad*layer_boundary(angle,seed)*(1+.05*scallop*rad**2)
        return Vector((x+radiusAt*cos(angle), y+height-droop+.085*cos(angle+seed)*rad, z+radiusAt*.90*sin(angle)))
    for r,h in profiles:
        for k in range(count):
            tree.verts.append(unity(point(2*pi*k/count,r,h)))
    for band in range(len(profiles)-1):
        for k in range(count):
            a=begin+band*count+k
            b=begin+band*count+(k+1)%count
            tone=palette[0 if band<=1 else 1 if band<4 else 2]
            tree.face((a,a+count,b+count,b),tone,True)
    tree.face(range(begin,begin+count),palette[0])
    tree.face(reversed(range(begin+(len(profiles)-1)*count,begin+len(profiles)*count)),palette[2])
    # Leaves drape over the tier's lip. Adjacent leaves share their direction.
    for k in range(9+level):
        a=(2*pi*k-seed)/(9+level)+rng.uniform(-.095,.095)
        origin=point(a,.91,.10)
        for turn in (-.33,.08,.48):
            angle=a+turn
            axis=Vector((cos(angle),rng.uniform(-1.9,-1.15),.93*sin(angle))).normalized()
            length=rng.uniform(.25,.40)
            folded_leaf(tree,origin,axis*length,rng.uniform(.077,.105),palette[rng.choice((1,1,2))])


def crown():
    tree = House()
    tree.name = "LayeredCrown"
    add_trunk(tree)
    rng=random.Random(714)
    for k,(center,r,colors) in enumerate([
        ((.03,2.00,.04),1.34,("5b866b","739763","86a76a")),
        ((-.14,2.49,-.04),1.17,("698e67","83a463","99b473")),
        ((.09,2.95,-.13),.85,("789c67","99b671","adbf79"))]):
        leaf_layer(tree,k,center,r,colors,rng)
    return tree


class Mandarin(Part):
    # The FBX and the game both use this single corner-color layer. Each fruit's
    # peel colors meet at shared vertices so warm patches cross latitude rings.
    def __init__(self, name):
        super().__init__(name)
        self.peel_colors = []

    def peel_vertex(self, point, color):
        self.verts.append(tuple(point))
        self.peel_colors.append(color)
        return len(self.verts) - 1

    def peel_face(self, indices):
        self.face(indices, "ee842a", True)

    def oil_gland(self, triangle, rng):
        # Inlay a pore inside an existing surface triangle. All new points are
        # coplanar and its boundary stays intact, including the fruit silhouette.
        corners = [Vector(self.verts[i]) for i in triangle]
        colors = [self.peel_colors[i] for i in triangle]
        a, b = rng.uniform(.22,.43), rng.uniform(.23,.4)
        weights = (a, b, 1-a-b)
        center = sum((p*w for p,w in zip(corners,weights)), Vector((0,0,0)))
        color = sum((c*w for c,w in zip(colors,weights)), Vector((0,0,0)))
        size = rng.uniform(.34,.51)
        rim = []
        for side, (p,c) in enumerate(zip(corners,colors)):
            honey = Vector((5,9,3)) if side == 0 else Vector((0,0,0))
            rim.append(self.peel_vertex(center.lerp(p,size), color.lerp(c,size) + honey))
        pit = self.peel_vertex(center, color - Vector((18,26,9))*rng.uniform(.78,1.08))
        for i in range(3):
            j = (i+1)%3
            self.peel_face((triangle[i], triangle[j], rim[j], rim[i]))
            self.peel_face((rim[i], rim[j], pit))

    def mesh(self, scene, parent, mat):
        obj = super().mesh(scene, parent, mat)
        pigment = obj.data.color_attributes["Pigment"].data
        for loop in obj.data.loops:
            if loop.vertex_index < len(self.peel_colors):
                r, g, b = self.peel_colors[loop.vertex_index]
                pigment[loop.index].color_srgb = (min(255,r)/255, min(g,r/1.56)/255, b/255, 1)
        return obj


def peel_color(angle, height, radius, turn):
    shoulder = .5 + .5*height
    blush = max(0., cos(angle-turn-.65)*radius)**2
    wash = .5 + .5*sin(3*angle + 1.3*height)*cos(2*angle-height)
    groove = cos(8*(angle-turn)) * radius
    return Vector((226 + 22*shoulder + 5*wash + 5*blush,
                   104 + 47*shoulder + 12*wash - 18*blush - 3*groove,
                   34 + 17*shoulder + 6*wash - 3*blush))


def mandarin(slot, center, radius, turn, picked=False):
    fruit = Mandarin("Mandarin" + str(slot + 1))
    x, y, z = center
    # Slight grooves and depressions at both poles keep the squat citrus silhouette.
    profile = [(.055,-.78),(.27,-.84),(.54,-.77),(.79,-.61),(.95,-.36),
               (1.0,-.06),(.985,.25),(.86,.52),(.65,.71),(.38,.80),(.16,.76),(.045,.71)]
    count = 24
    for radial, height in profile:
        for j in range(count):
            angle = turn + 2*pi*j/count
            ribs = 1 - .025*(.35 + abs(height))*(1 + cos(8*(angle-turn)))
            point = unity((x + radius*radial*ribs*cos(angle),
                           y + radius*height, z + radius*radial*ribs*.98*sin(angle)))
            fruit.peel_vertex(point, peel_color(angle,height,radial,turn))
    rng = random.Random(16370 + slot)
    glands = set(rng.sample(range(2*count,9*count),54))
    fruit.peel_face(range(count))
    for band in range(len(profile)-1):
        for j in range(count):
            a, b = band*count+j, band*count+(j+1)%count
            if a in glands:
                corners = (a, a+count, b+count, b)
                if rng.randrange(2): corners = corners[1:] + corners[:1]
                fruit.oil_gland(corners[:3],rng)
                fruit.peel_face((corners[0],corners[2],corners[3]))
            else:
                fruit.peel_face((a, a+count, b+count, b))
    fruit.peel_face(reversed(range((len(profile)-1)*count,len(profile)*count)))
    calyx = Vector((x, y+radius*.78, z))
    fruit.ell(calyx, (radius*.20, radius*.07, radius*.19), "847a37", 12, 5)
    for j in range(5):
        angle = 2*pi*j/5+turn
        blade = Vector((cos(angle), -.045, sin(angle)))*radius*.39
        # The star-shaped sepals turn from olive at the fold to ochre on the underside.
        folded_leaf(fruit, calyx, blade, radius*.09, ("989540","797934","756334"))
    if picked:
        fruit.beam(calyx, calyx + Vector((.008,.031,.010)), .017, "92803e", .012, 7)
        return fruit

    stem = calyx + Vector((.014, .080, .018))
    # A woody pedicel connects the fruit to the crown. It leaves with the fruit.
    inward = Vector((-x,0,-z)).normalized()
    fruit.beam(calyx, stem, .020, "92803e", .016, 7)
    fruit.beam(stem, stem+inward*.27+Vector((0,.26,0)), .016, "867849", .024, 7)
    direction = Vector((cos(turn), .18, sin(turn)))
    folded_leaf(fruit, stem, direction*.15, .040, ("82974e","667d3f","53683c"))
    return fruit


def jam_jar():
    jar = Part("MandarinPreserve")
    sides = 32
    circle = [(cos(2*pi*j/sides), sin(2*pi*j/sides)) for j in range(sides)]
    def band(rings, shade):
        jar.profile(circle, [(0,h,0,r,r) for h,r in rings], shade, True)
    # Pale lip and foot frame the marmalade through the clear, thick-walled jar.
    band([(0,.088),(.006,.102),(.016,.112),(.027,.115)], "e3cf99")
    band([(.025,.113),(.036,.118),(.150,.120),(.182,.114),(.203,.102),(.214,.100)], "ed9338")
    band([(.029,.114),(.040,.119),(.047,.118)], "dc822f")
    for j in range(9):
        angle = .6 + j*2.4
        height = .068 + .015*(j%6)
        tx,tz = -sin(angle),cos(angle)
        x,z = .119*cos(angle), .119*sin(angle)
        jar.beam((x-tx*.012,height-.005,z-tz*.012), (x+tx*.012,height+.006,z+tz*.012),
                 .0038,"ffbb52",.003,6)
    band([(.207,.097),(.220,.102),(.229,.101)], "e9d7a6")
    # The cloth is a single draped disk with a pleated, scalloped hem.
    start=len(jar.verts)
    for ring, (r,h) in enumerate(((.127,.202),(.122,.224),(.105,.241),(.093,.261),(.001,.265))):
        for j in range(sides):
            a=2*pi*j/sides
            folds=cos(8*a+.4)
            radius=r+(.008 if ring < 2 else .001)*folds
            hem=.009*folds+.004*sin(3*a) if ring==0 else 0
            jar.verts.append(unity((radius*cos(a),h+hem,radius*sin(a))))
    for band_id, shade in enumerate(("ebcd91","f2dca4","f6e4b6","f8eac0")):
        for j in range(sides):
            a,b=start+band_id*sides+j,start+band_id*sides+(j+1)%sides
            jar.face((a,a+sides,b+sides,b),shade,True)
    band([(.222,.124),(.226,.126),(.230,.119)], "919454")
    jar.ell((.046,.226,-.115),(.014,.012,.014),"878c50",10,5)
    return jar


def build(source_only=False, crown_only=False):
    previous=bpy.context.window.scene
    scene=bpy.data.scenes.new("Sprout Harbor orchard")
    mat=bpy.data.materials.new("Orchard pigment")
    mat.use_nodes=True
    bsdf=next(node for node in mat.node_tree.nodes if node.type=="BSDF_PRINCIPLED")
    paint=mat.node_tree.nodes.new("ShaderNodeVertexColor");paint.layer_name="Pigment"
    mat.node_tree.links.new(paint.outputs["Color"],bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value=.85
    meshes=[]
    try:
        bpy.context.window.scene=scene
        root=bpy.data.objects.new("SH_OrchardCrown",None);scene.collection.objects.link(root)
        legacy = workshop["tree"](include_fruit=False)[0]
        legacy.name = "OriginalCrown"
        fruit_sites = [((-.64,1.54,-1.12),.205,-1.90),
                       ((1.32,1.79,-.43),.192,-.34),
                       ((.24,2.25,-1.36),.201,2.55)]
        tree_parts = [crown(), legacy] + [mandarin(i,*site) for i,site in enumerate(fruit_sites)]
        tree_models = [part.mesh(scene,root,mat) for part in tree_parts]
        # Keep the vertex layout compatible when Unity joins fruit and crown.
        for fruit, recipe in zip(tree_models[2:], tree_parts[2:]):
            fruit.data.uv_layers.new(name="BrushMetres")
            surface = fruit.data.uv_layers.new(name="SurfaceFamily")
            # The free fruit starts at the peel, below the pedicel's branch anchor.
            for loop in fruit.data.loops:
                surface.data[loop.index].uv = (0, float(loop.vertex_index < len(recipe.peel_colors)))
        jar_root=bpy.data.objects.new("SH_MandarinJamJar",None);scene.collection.objects.link(jar_root)
        jar=jam_jar().mesh(scene,jar_root,mat)
        meshes = [obj.data for obj in [*tree_models,jar]]
        # Show the fruiting layered crown, bare legacy crown and jar side by side in the source.
        tree_models[1].location.x = 3.9
        jar_root.location=unity((2.0,0,-1.1))
        source_path = str(ROOT/"ArtSource/OrchardCrown.blend")
        if bpy.app.background and not bpy.data.filepath:
            bpy.ops.wm.save_as_mainfile(filepath=source_path,compress=True,copy=True)
        else:
            bpy.data.libraries.write(source_path,{scene},compress=True)
        if source_only:return
        tree_models[1].location.x = 0
        jar_root.location=(0,0,0)
        for mesh in meshes:
            mesh.transform(Matrix.Diagonal((-1.,1.,1.,1.)));mesh.flip_normals();mesh.update()
        exports = [("OrchardCrown",root,tree_models)]
        if not crown_only:
            exports.append(("MandarinJamJar",jar_root,[jar]))
        for name, group, parts in exports:
            selection = {group,*parts}
            for obj in scene.objects: obj.select_set(obj in selection)
            bpy.context.view_layer.objects.active=group
            bpy.context.view_layer.update()
            bpy.ops.export_scene.fbx(filepath=str(ROOT/("Assets/_Game/Resources/HarborArt/"+name+".fbx")),
                use_selection=True,object_types={"MESH","EMPTY"},axis_forward="-Z",axis_up="Y",apply_scale_options="FBX_SCALE_ALL",
                colors_type="SRGB",prioritize_active_color=True,bake_anim=False,add_leaf_bones=False)
            print(name,[(obj.name,sum(len(f.vertices)-2 for f in obj.data.polygons)) for obj in parts])
    finally:
        bpy.context.window.scene=previous
        for item in list(scene.objects):bpy.data.objects.remove(item,do_unlink=True)
        bpy.data.scenes.remove(scene)
        for mesh in meshes:
            if not mesh.users:bpy.data.meshes.remove(mesh)
        if not mat.users:bpy.data.materials.remove(mat)

if __name__=="__main__":
    if bpy.app.background and not bpy.data.filepath:
        bpy.ops.wm.read_factory_settings(use_empty=True)
    build("--source-only" in sys.argv, "--crown-only" in sys.argv)
