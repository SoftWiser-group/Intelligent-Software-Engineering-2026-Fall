"""Author the strawberry preserve for the riverside stove, in metres (Unity Y up)."""
from math import cos, sin, pi, sqrt
from pathlib import Path
import runpy

import bpy
from mathutils import Matrix, Vector

PROJECT = Path(__file__).resolve().parents[1]
shared = runpy.run_path(str(PROJECT / "Tools/model_harbor.py"))
Part, unity = shared["Part"], shared["unity"]
GLASS = "cbbbaf"     # registered as the glass pigment in the scene look palette
SIDES = 40
TAU = 2 * pi


def ring(part, function):
    start = len(part.verts)
    part.verts.extend(unity(function(i * TAU / SIDES)) for i in range(SIDES))
    return list(range(start, start + SIDES))


def join(part, low, high, color, smooth=True):
    for i in range(SIDES):
        j = (i + 1) % SIDES
        part.face((low[i], high[i], high[j], low[j]), color, smooth)


def shell(part):
    # The red contents and the clear molded ledges are a single opaque surface.
    profile = [
        (0, .120, GLASS), (.005, .134, GLASS), (.015, .144, GLASS),
        (.022, .147, "ac5959"), (.032, .149, "9b4249"), (.049, .153, "b64953"),
        (.121, .153, "bc4c54"), (.143, .152, "c25258"), (.156, .148, GLASS),
        (.164, .145, GLASS), (.169, .135, "bc5360"), (.179, .126, "af4757"),
        (.186, .120, "a5555a")]
    previous = None
    for height, radius, color in profile:
        current = ring(part, lambda a: (radius*cos(a), height, radius*sin(a)))
        if previous is None:
            part.face(current, GLASS)
        else:
            join(part, previous, current, color)
        previous = current
    part.face(reversed(previous), "af4757")


def cloth(part):
    previous = None
    for y, radius, pleat, fall, shade in [
            (.163, .149, .007, .008, "e4bbae"),
            (.167, .149, .007, .007, "b97170"),
            (.171, .1475, .006, .006, "f3d5b0"),
            (.191, .128, .003, .002, "f1d5b4"),
            (.203, .126, .002, .0005, "f4dcbb"),
            (.218, .119, .001, 0, "f5dfbd"),
            (.224, .105, 0, 0, "f5dfbd")]:
        def coordinates(a):
            wave = cos(8*a + .45) + .21*sin(5*a)
            r = radius + pleat * wave
            return (r*cos(a), y+fall*wave, r*sin(a))
        current = ring(part, coordinates)
        if previous is not None:
            join(part, previous, current, shade)
        previous = current
    part.face(reversed(previous), "f5dfbd")

    # A repeating windowpane weave distinguishes the lid even in the overhead camera.
    centers = (-.069, -.010, .049)
    half_width = .0060
    for along_z, y in ((True, .22455), (False, .22495)):
        for u in centers:
            strip = []
            for edge in (u-half_width, u+half_width):
                length = sqrt(.104**2-edge**2)
                for v in (-length, length):
                    x,z = (edge,v) if along_z else (v,edge)
                    strip.append((x,y,z))
            patch(part,[strip[i] for i in (0,1,3,2)],"dbab9a",(0,1,0))
    for x in centers:
        for z in centers:
            if (abs(x)+half_width)**2+(abs(z)+half_width)**2 < .104**2:
                patch(part,[(x+a*half_width,.2253,z+b*half_width)
                            for a,b in ((-1,-1),(1,-1),(1,1),(-1,1))],
                      "c8877e",(0,1,0))


def patch(part, points, color, outside):
    coords = [Vector(unity(p)) for p in points]
    start = len(part.verts)
    part.verts.extend(coords)
    indices = list(range(start, start+len(coords)))
    if (coords[1]-coords[0]).cross(coords[2]-coords[0]).dot(Vector(unity(outside))) < 0:
        indices.reverse()
    part.face(indices,color)


def print_label(part):
    # A curved paper stock hugs the glass. The emblem sits on the same cylinder as the paper.
    facing = .40
    outward = (sin(facing),0,-cos(facing))
    def cylinder(u,h,r):
        a = facing + u/.153
        return (r*sin(a), h, -r*cos(a))
    def graphic(outline, color, r):
        cx = sum(u for u,_ in outline)/len(outline)
        cy = sum(y for _,y in outline)/len(outline)
        # Fan strips follow the cylinder, unlike a single tangent rectangle.
        # Subdivide inwards so a convex label never cuts through the label below it.
        bands = []
        for t in (0, .33, .66, 1):
            bands.append([cylinder(cx+(u-cx)*t,cy+(y-cy)*t,r) for u,y in outline])
        for i in range(len(outline)):
            j = (i+1)%len(outline)
            patch(part,(bands[0][i],bands[1][i],bands[1][j]),color,outward)
            for a,b in zip(bands[1:3],bands[2:]):
                patch(part,(a[i],b[i],b[j],a[j]),color,outward)
    def oval(width,height):
        return [(width*cos(i*TAU/32),.093+height*sin(i*TAU/32)) for i in range(32)]
    graphic(oval(.079,.041),"b99674",.1548)
    graphic(oval(.075,.0375),"ffe7be",.1562)
    berry = [(0,.070),(-.011,.075),(-.022,.090),(-.020,.102),(-.012,.108),
             (0,.106),(.012,.108),(.020,.102),(.022,.092),(.014,.079)]
    graphic(berry,"b94858",.1573)
    # Small leaves are separate silhouettes to retain their pointed tips.
    for coords in [[(-.017,.107),(-.004,.103),(.003,.101),(-.002,.110)],
                   [(-.004,.105),(.005,.115),(.010,.114),(.005,.103)],
                   [(.002,.106),(.012,.109),(.017,.105),(.009,.102)]]:
        patch(part,[cylinder(u,h,.158) for u,h in coords],"69865f",outward)
    for u,h in ((-.011,.098),(.010,.097),(-.001,.088)):
        shape=[(u-.002,h),(u,h+.0028),(u+.0014,h),(u,h-.0022)]
        patch(part,[cylinder(x,y,.1585) for x,y in shape],"f3c099",outward)


def cord(part):
    loops = []
    for j in range(7):
        a = j*TAU/6
        r = .1307 + .0028*cos(a)
        h = .1925 + .0028*sin(a)
        loops.append(ring(part,lambda t:(r*cos(t),h+.0016*cos(t-.1),r*sin(t))))
    for i in range(6):
        # The profile is drawn counterclockwise in (radius,height).
        join(part,loops[i],loops[i+1],"b98964" if i<3 else "a57055")
    # Knotted waxed cotton follows the scallop, with two short ends at different lengths.
    knot=(.090,.194,-.097)
    part.ell(knot,(.009,.007,.008),"ae7656",10,4)
    for points in ([knot,(.102,.182,-.104),(.106,.165,-.114),(.112,.160,-.116)],
                   [knot,(.089,.185,-.113),(.089,.171,-.125)]):
        for start,end in zip(points,points[1:]):
            part.beam(start,end,.0029,"b68662",.0025,6)


def build():
    scene = bpy.data.scenes.new("Strawberry jam workshop")
    prior = bpy.context.window.scene
    mat = bpy.data.materials.new("Strawberry preserve pigments")
    try:
        bpy.context.window.scene=scene
        mat.use_nodes=True
        pigment=mat.node_tree.nodes.new("ShaderNodeVertexColor")
        pigment.layer_name="Pigment"
        surface=next(n for n in mat.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
        mat.node_tree.links.new(pigment.outputs["Color"],surface.inputs["Base Color"])
        root=bpy.data.objects.new("SH_StrawberryJamJar",None)
        scene.collection.objects.link(root)
        part=Part("StrawberryPreserve")
        shell(part)
        cloth(part)
        cord(part)
        print_label(part)
        obj=part.mesh(scene,root,mat)
        # Source stays editable, in author coordinates, before the Unity handedness conversion.
        bpy.data.libraries.write(str(PROJECT/"ArtSource/StrawberryJamJar.blend"),{scene},compress=True)
        obj.data.transform(Matrix.Diagonal((-1.,1.,1.,1.)))
        obj.data.flip_normals()
        obj.data.update()
        obj.select_set(True)
        root.select_set(True)
        bpy.context.view_layer.objects.active=root
        bpy.context.view_layer.update()
        output=PROJECT/"Assets/_Game/Resources/HarborArt/StrawberryJamJar.fbx"
        bpy.ops.export_scene.fbx(filepath=str(output),use_selection=True,object_types={"MESH","EMPTY"},
            axis_forward="-Z",axis_up="Y",apply_scale_options="FBX_SCALE_ALL",colors_type="SRGB",
            prioritize_active_color=True,bake_anim=False,add_leaf_bones=False)
        obj.data.calc_loop_triangles()
        print("STRAWBERRY_PRESERVE",len(obj.data.loop_triangles),tuple(round(n,4) for n in obj.dimensions))
    finally:
        bpy.context.window.scene=prior
        for obj in list(scene.objects):
            mesh=obj.data
            bpy.data.objects.remove(obj,do_unlink=True)
            if isinstance(mesh,bpy.types.Mesh): bpy.data.meshes.remove(mesh)
        bpy.data.scenes.remove(scene)
        bpy.data.materials.remove(mat)


if __name__=="__main__":
    build()
