"""Model the cottage in Unity metres. Run with Blender's background Python."""
import math
from pathlib import Path
import random
import runpy

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
shared = runpy.run_path(str(ROOT / "Tools/model_harbor.py"))
Part = shared["Part"]
unity = shared["unity"]
WOOD, CLAY, PLASTER = 1, 2, 3


class House(Part):
    def __init__(self, name="CottageBody"):
        super().__init__(name)
        self.surfaces = []
        self.surface = (0, None)
        self.face_uvs = {}
        self.glazed_faces = set()

    def grain(self, material, along=None):
        self.surface = (material, Vector(unity(along)) if along is not None else None)

    def face(self, ids, col, soft=False):
        super().face(ids, col, soft)
        self.surfaces.append(self.surface)

    def panel(self, points, color, outside, island=None):
        corners = [Vector(unity(p)) for p in points]
        # Share positions inside a single physical piece. The pigment, UVs and flat
        # normals are face-corner data and stay independent on either side of a bevel.
        island = {} if island is None else island
        order = []
        for corner in corners:
            key = tuple(corner)
            if key not in island:
                island[key] = len(self.verts)
                self.verts.append(corner)
            order.append(island[key])
        if (corners[1] - corners[0]).cross(corners[2] - corners[0]).dot(Vector(unity(outside))) < 0:
            order.reverse()
        self.face(order, color)

    def timber(self, a, b, width, depth, color, face=(0, 0, 1), material=WOOD):
        """An eight-sided sawn beam with grain following the cut of the board."""
        a, b, front = Vector(a), Vector(b), Vector(face)
        axis = (b - a).normalized()
        side = axis.cross(front).normalized()
        front = side.cross(axis).normalized()
        self.grain(material, axis)
        w, h = width / 2, depth / 2
        r = min(.024, w * .25, h * .30)
        ring = [(-w+r,-h), (w-r,-h), (w,-h+r), (w,h-r),
                (w-r,h), (-w+r,h), (-w,h-r), (-w,-h+r)]
        ra, rb = [[end + side*u + front*v for u, v in ring] for end in (a, b)]
        timber = {}
        self.panel(ra, color, -axis, timber)
        self.panel(rb, color, axis, timber)
        for i in range(8):
            j = (i + 1) % 8
            self.panel([ra[i], ra[j], rb[j], rb[i]], color, ra[i] + ra[j] - 2*a, timber)

    def mesh(self, scene, parent, material):
        obj = super().mesh(scene, parent, material)
        mesh = obj.data
        # Add both layers first: allocating a CustomData layer may move existing layers.
        mesh.uv_layers.new(name="BrushMetres")
        mesh.uv_layers.new(name="SurfaceFamily")
        mesh.uv_layers.active_index = 0
        uv = mesh.uv_layers[0].data
        group = mesh.uv_layers[1].data
        for poly, (family, tangent) in zip(mesh.polygons, self.surfaces):
            n = poly.normal
            if tangent is None:
                tangent = Vector((0, -1, 0)) if abs(n.x) > .85 else Vector((1, 0, 0))
            u = tangent - n * n.dot(tangent)
            if u.length < .02:
                spare = Vector((1, 0, 0)) if abs(n.x) < .95 else Vector((0, 1, 0))
                u = spare - n * n.dot(spare)
            u.normalize()
            v = n.cross(u)
            unwrapped = self.face_uvs.get(poly.index)
            for corner, i in enumerate(poly.loop_indices):
                xyz = mesh.vertices[mesh.loops[i].vertex_index].co
                uv[i].uv = unwrapped[corner] if unwrapped else (xyz.dot(u), xyz.dot(v))
                group[i].uv = (family, float(poly.index in self.glazed_faces))
        return obj


def tiled_roof(house):
    ridge, slope = 3.16, .557
    eave, verge = 2.12, 1.81
    def on(side, distance, z, lift=0):
        return (side*distance, ridge - distance*slope + lift, z)

    rng = random.Random(774)
    tile_colors = ("be765a", "bf785e", "c17a5f", "c37c60", "c47d62", "bf765c")
    row_depth = eave / 6
    spacing = 2*verge / 8
    for sign in (-1, 1):
        normal = (slope*sign, 1, 0)
        house.grain(WOOD, (0,0,1))
        roof = [on(sign, d, z) for d,z in ((0,-verge), (eave,-verge), (eave,verge), (0,verge))]
        house.panel(roof, "936a54", normal)
        house.panel([(x,y-.09,z) for x,y,z in roof], "946e55", (-normal[0],-1,0))
        house.timber(on(sign,eave,-verge,-.045), on(sign,eave,verge,-.045),
                     .105,.115,"ad805c", face=(sign,0,0))
        for end in (-verge, verge):
            house.timber(on(sign,.015,end,-.035), on(sign,eave,end,-.035),
                         .14,.115,"b28865")
        # Taper the last few centimetres of each tile, round its two lower corners and
        # turn the nose down. The thick lip is present only where it can be seen.
        house.grain(CLAY, (0,0,1))
        for row in range(6):
            offset = (row % 2)*spacing*.5
            for column in range(-1,9):
                left = max(-verge, -verge + column*spacing + offset)
                right = min(verge, -verge + (column+1)*spacing + offset)
                if right-left < .12:
                    continue
                start = row*row_depth - (.032 if row else 0)
                end = (row+1)*row_depth + (0 if row == 5 else .041)
                end += rng.uniform(-.012,.012)
                color = rng.choice(tile_colors)
                mid = (left+right)*.5
                tile = {}
                bands = []
                for d, edge, inset, crown in ((start,.030,.005,.011),(end-.064,.075,.009,.018),
                                              (end-.023,.084,.018,.017),(end,.072,.038,.012)):
                    bands.append([on(sign,d-.021 if k!=1 and d==end else d,z,edge+(crown if k==1 else 0))
                                  for k,z in enumerate((left+inset,mid,right-inset))])
                for upper, lower in zip(bands,bands[1:]):
                    for k in (0,1):
                        house.panel([upper[k],upper[k+1],lower[k+1],lower[k]],color,normal,tile)
                tip = bands[-1]
                for k in (0,1):
                    a,b = tip[k:k+2]
                    house.panel([a,b,(b[0],b[1]-.035,b[2]),(a[0],a[1]-.035,a[2])],
                                color,(sign,0,0),tile)
                # The verges expose the side thickness; adjacent tiles hide all other sides.
                for k in (0,2):
                    if (k == 0 and left == -verge) or (k == 2 and right == verge):
                        for upper, lower in zip(bands,bands[1:]):
                            a,b = upper[k],lower[k]
                            house.panel([a,b,(b[0],b[1]-.035,b[2]),(a[0],a[1]-.035,a[2])],
                                        color,(0,0,-1 if k==0 else 1),tile)
    # Overlapping arched ridge caps; the dark front insert is the visible hollow of the clay.
    house.grain(CLAY,(0,0,1))
    for i in range(9):
        start = -1.88 + i*.414
        cap = {}
        rings = []
        for z,radius in ((start,.144),(start+.036,.150),(start+.080,.133),(start+.423,.128)):
            rings.append([(radius*math.cos(t*math.pi/8),3.175+radius*math.sin(t*math.pi/8),z)
                          for t in range(9)])
        for a,b in zip(rings,rings[1:]):
            for k in range(8):
                n = (a[k][0]+a[k+1][0],a[k][1]+a[k+1][1]-6.35,0)
                house.panel([a[k],a[k+1],b[k+1],b[k]],"d49770",n,cap)
        if i in (0,8):
            rim = rings[0] if i==0 else rings[-1]
            inside = [(x*.69,3.175+(y-3.175)*.69,z) for x,y,z in rim]
            face = (0,0,-1 if i==0 else 1)
            for k in range(8):
                house.panel([rim[k],rim[k+1],inside[k+1],inside[k]],"dfa77e",face,cap)
            house.panel(inside,"846a58",face,cap)


def foundation(h):
    h.grain(PLASTER)
    h.box((0,.18,0),(3.8,.36,2.82),"b9aa90",.07)
    stones = ("cab99c","c5b49a","d2c1a2","c5b7a0","ccbaa0")
    for z in (-1.405,1.405):
        for i in range(7):
            x = -1.59 + i*.53
            h.box((x,.193,z),(.513,.231,.052),stones[i%5],.032)
    for x in (-1.89,1.89):
        for i in range(5):
            h.box((x,.193,-1.09+i*.542),(.047,.227,.523),stones[(i+2)%5],.031)
    # Bedding, riser blocks and overhanging treads are distinct courses.
    h.box((-.38,.08,-1.717),(1.27,.153,.69),"a59985",.033)
    for x,w,color in ((-.773,.38,"b4b0a2"),(-.375,.391,"c3baaa"),(.014,.367,"b8b2a4")):
        h.box((x,.183,-1.748),(w,.151,.574),color,.026)
    for x,w,z,color in ((-.69,.547,-1.784,"c8c5b7"),(-.095,.605,-1.773,"cdc7b5")):
        h.box((x,.270,z),(w,.081,.647),color,.037)


def frames(h):
    h.grain(PLASTER)
    h.box((0,1.12,0),(3.58,1.95,2.62),"f3deb2",.09)
    for z in (-1.32,1.32):
        h.panel([(-1.79,1.99,z),(1.79,1.99,z),(0,3.10,z)],"ecd4a9",(0,0,z))
        h.timber((-1.74,1.97,z),(1.74,1.97,z),.115,.115,"b5926d")
        for s in (-1,1):
            h.timber((0,3.028,z),(s*1.76,1.99,z),.10,.09,"b5936e")
            h.timber((s*.99,2.03,z),(s*.72,2.40,z),.072,.089,"c5a378")
        h.timber((0,2.04,z),(0,3.01,z),.09,.082,"bc9972")
    for x in (-1.73,1.73):
        for z in (-1.29,1.29):
            h.timber((x,.28,z),(x,2.09,z),.16,.17,"a88157")
        for z in (-1.22,-.54,.14,.82,1.31):
            h.timber((x,2.01,z),(x*1.169,1.948,z),.09,.10,"ad895f")
    for z in (-1.31,1.31):
        h.timber((-1.79,.45,z),(1.79,.45,z),.16,.11,"c7a175")
    # Louvred attic vent in a weathered octagonal surround.
    base = Vector((0,2.45,-1.39))
    for r,z,col in ((.232,-1.384,"bd9a70"),(.175,-1.401,"576e66")):
        ring = [(r*math.cos(i*math.pi/4+math.pi/8),base.y+r*math.sin(i*math.pi/4+math.pi/8),z)
                for i in range(8)]
        h.grain(WOOD)
        h.panel(ring,col,(0,0,-1))
    for yy,half in ((2.375,.119),(2.445,.157),(2.515,.137)):
        h.timber((-half,yy,-1.416),(half,yy,-1.416),.024,.029,"c8b28b")


def door_windows(h):
    h.grain(WOOD,(0,1,0))
    h.box((-.39,.91,-1.333),(.86,1.48,.137),"a47b50",.07)
    h.box((-.39,.91,-1.425),(.69,1.36,.075),"5f9283",.05)
    for k in (-.2,0,.2):
        h.box((-.39+k,.85,-1.47),(.012,1.13,.016),"476f63")
    h.timber((-.70,.503,-1.465),(-.086,.503,-1.465),.089,.046,"608d7c")
    h.timber((-.70,1.362,-1.466),(-.087,1.362,-1.466),.093,.046,"659382")
    h.timber((-.676,.56,-1.471),(-.105,1.31,-1.471),.059,.028,"699783")
    h.grain(0)
    h.ell((-.15,.85,-1.50),(.046,.046,.033),"ddb775")
    for y in (.62,1.27):
        h.timber((-.712,y,-1.478),(-.576,y,-1.478),.031,.018,"63726a",material=0)
    h.timber((-.92,1.674,-1.424),(.14,1.674,-1.424),.118,.158,"b68b64")
    for x in (.91,-1.18):
        h.grain(WOOD,(0,1,0))
        h.box((x,1.19,-1.335),(.61,.64,.10),"ad8659")
        h.grain(0)
        h.box((x,1.19,-1.392),(.49,.51,.07),"8fae9b")
        h.timber((x,.945,-1.441),(x,1.435,-1.441),.048,.025,"f6e7c1")
        h.timber((x-.245,1.19,-1.444),(x+.245,1.19,-1.444),.046,.028,"f6e7c1")
        h.timber((x-.37,.865,-1.422),(x+.37,.865,-1.422),.074,.195,"ae875f")
        for sign in (-1,1):
            hx = x + sign*.384
            h.timber((hx,.937,-1.35),(hx,1.445,-1.35),.128,.054,"83a190")
            for yy in (1.06,1.30):
                h.timber((hx-.064,yy,-1.387),(hx+.064,yy,-1.387),.026,.025,"acc0a7")
    h.grain(WOOD,(0,1,0))
    h.box((1.756,1.23,-.045),(.13,.87,1.01),"ad8659")
    h.grain(0)
    h.box((1.839,1.23,-.045),(.07,.711,.85),"88aa9b")
    h.timber((1.89,.885,-.045),(1.89,1.575,-.045),.069,.04,"f6e7c1",face=(1,0,0))
    h.timber((1.89,1.23,-.454),(1.89,1.23,.363),.041,.032,"f6e7c1",face=(1,0,0))
    h.timber((1.863,.797,-.623),(1.863,.797,.534),.085,.20,"b18e66",face=(1,0,0))


def chimney(h):
    x,z = .95,.69
    h.grain(PLASTER)
    h.box((x,3.01,z),(.451,.95,.473),"c09b82",.031)
    # Clay courses only at the collar and the top; broad plaster remains visible between.
    h.grain(CLAY,(0,0,1))
    for y,w,clr in ((2.826,.487,"b38870"),(3.322,.48,"bc947e"),(3.438,.54,"b7866a")):
        h.box((x,y,z),(w,.068,w),clr,.022)
    h.box((x,3.505,z),(.585,.118,.589),"c59a7b",.030)
    h.grain(0)
    h.panel([(x-.199,3.565,z-.201),(x+.199,3.565,z-.201),
             (x+.199,3.565,z+.201),(x-.199,3.565,z+.201)],"75685c",(0,1,0))


def make_house():
    house = House()
    foundation(house)
    frames(house)
    door_windows(house)
    tiled_roof(house)
    chimney(house)
    return house


def mirror_for_unity(mesh):
    mesh.transform(Matrix.Diagonal((-1.0,1.0,1.0,1.0)))
    mesh.flip_normals()
    mesh.update()


def build():
    scene = bpy.data.scenes.new("Harbor Cottage Workshop")
    original = bpy.context.window.scene
    material = bpy.data.materials.new("Harbor Pigments")
    try:
        bpy.context.window.scene = scene
        material.use_nodes = True
        pigment = material.node_tree.nodes.new("ShaderNodeVertexColor")
        pigment.layer_name = "Pigment"
        surface = next(n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        material.node_tree.links.new(pigment.outputs["Color"],surface.inputs["Base Color"])
        root = bpy.data.objects.new("SH_Cottage",None)
        scene.collection.objects.link(root)
        ob = make_house().mesh(scene,root,material)
        mirror_for_unity(ob.data)
        root.select_set(True)
        ob.select_set(True)
        bpy.context.view_layer.objects.active = root
        bpy.context.view_layer.update()
        bpy.ops.export_scene.fbx(filepath=str(ROOT/"Assets/_Game/Resources/HarborArt/Cottage.fbx"),
            use_selection=True, object_types={"EMPTY","MESH"},axis_forward="-Z",axis_up="Y",
            apply_scale_options="FBX_SCALE_ALL",colors_type="SRGB",prioritize_active_color=True,
            bake_anim=False,add_leaf_bones=False)
        ob.data.calc_loop_triangles()
        print("HARBOR_COTTAGE", len(ob.data.loop_triangles),"triangles", len(ob.data.uv_layers),"UV layers")
    finally:
        bpy.context.window.scene = original
        for obj in list(scene.objects):
            data = obj.data
            bpy.data.objects.remove(obj,do_unlink=True)
            if data is not None:
                bpy.data.meshes.remove(data)
        bpy.data.scenes.remove(scene)
        bpy.data.materials.remove(material)


if __name__ == "__main__":
    build()
