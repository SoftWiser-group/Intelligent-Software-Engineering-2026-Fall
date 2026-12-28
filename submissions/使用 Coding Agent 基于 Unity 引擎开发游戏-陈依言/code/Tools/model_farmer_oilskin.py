"""Sew the farmer's wet-weather outfit around the existing rig pivots."""

from math import cos, sin, sqrt, tau
from pathlib import Path
from runpy import run_path

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
workshop = run_path(str(ROOT / "Tools/model_cottage_detail.py"))
House, unity = workshop["House"], workshop["unity"]

# The live character shader reads these roles from the second UV.
SKIN, OILSKIN = 1, 4
NAVY = "304957"
INK_BLUE = "223745"
SEAM = "ac783b"
BRASS = "d4ad67"


def pigment(hex_color):
    return Vector(tuple(int(hex_color[i:i+2], 16)/255 for i in (0,2,4)))


class OilskinPiece(House):
    def __init__(self, name, pivot=(0,0,0)):
        super().__init__(name)
        self.pivot = pivot
        self.corner_colors = {}

    def tint_face(self, vertices, colors, smooth=True):
        self.corner_colors[len(self.faces)] = colors
        self.face(vertices, "ad7937", smooth)

    def mesh(self, scene, parent, material):
        model = super().mesh(scene, parent, material)
        paint = model.data.color_attributes["Pigment"]
        for face, colors in self.corner_colors.items():
            for corner, color in zip(model.data.polygons[face].loop_indices, colors):
                paint.data[corner].color_srgb = (*color, 1)
        return model


def shell(part, sections, spokes=20, fold=0):
    """Painted rings give the fabric a soft shoulder and a legible hem."""
    rings, colors = [], []
    for y, x, z, rx, rz, tone in sections:
        row, color = [], []
        base = pigment(tone)
        for j in range(spokes):
            a = j*tau/spokes
            ease = 1 + fold*(.42*sin(3*a + 2.4*y) + .58*cos(5*a - 3*y))
            position = (x + rx*cos(a)*ease, y, z + rz*sin(a)*ease)
            row.append(len(part.verts))
            part.verts.append(unity(position))
            wash = .98 + .04*sin(a+.45) + .025*cos(3*a-.7)
            color.append(tuple(min(1, v*wash) for v in base))
        rings.append(row)
        colors.append(color)

    part.tint_face(rings[0], colors[0], False)
    for k, (lower, upper) in enumerate(zip(rings, rings[1:])):
        for j in range(spokes):
            n = (j+1) % spokes
            low, high = colors[k], colors[k+1]
            part.tint_face((lower[j],upper[j],upper[n],lower[n]), (low[j],high[j],high[n],low[n]))
    part.tint_face(rings[-1][::-1], colors[-1][::-1], False)


JACKET = (
    (.468,0,.013,.230,.173,"6d4b2e"),
    (.478,0,.015,.240,.177,"354c54"),
    (.501,0,.015,.248,.187,"b67e38"),
    (.558,0,.019,.244,.198,"cc923f"),
    (.626,0,.012,.238,.201,"d59a43"),
    (.723,0,.008,.241,.188,"dca44d"),
    (.814,0,.004,.248,.173,"e7b35d"),
    (.873,0,-.004,.225,.151,"eabc70"),
    (.920,0,-.016,.160,.126,"d6a663"),
    (.944,0,-.009,.100,.097,"a9763d"),
)


def cloth_depth(x, y, forward=1):
    for a, b in zip(JACKET, JACKET[1:]):
        if y <= b[0]:
            t = max(0,min(1,(y-a[0])/(b[0]-a[0])))
            _, z, rx, rz = ((1-t)*a[i]+t*b[i] for i in range(1,5))
            width = sqrt(max(.03,1-(x/rx)**2))
            return z + forward*rz*width
    return forward*.09


def trim_panel(part, shape, tint, lift=.013, forward=1):
    points = [(x,y,cloth_depth(x,y,forward)+lift*forward) for x,y in shape]
    part.panel(points, tint, (0,0,forward))


def jacket():
    part = OilskinPiece("FarmerBody")
    part.grain(OILSKIN, (0,1,0))
    shell(part, JACKET, 26, .043)

    # Storm flap and double snap heads follow the curved front.
    part.grain(0)
    edge = (-.021, .030)
    for base, top, shade in ((.502,.593,"815233"),(.593,.741,"9b652e"),
                             (.741,.849,"ad7234"),(.849,.915,"ba843f")):
        a,b = edge
        trim_panel(part, [(a,base),(b,base),(b,top),(a,top)],shade)
        trim_panel(part, [(a+.005,base),(a+.011,base),(a+.011,top),(a+.005,top)],"eab967", .015)
    for y in (.561,.672,.776,.856):
        z = cloth_depth(.006,y) + .020
        part.ell((.006,y,z),(.014,.014,.008),"8d6844",10,5)
        part.ell((.004,y+.003,z+.004),(.0095,.009,.005),BRASS,10,4)

    # Rounded bellows pocket corners and a raised opening.
    for side in (-1,1):
        def patch(coords, tint, depth):
            trim_panel(part, [(side*x,y) for x,y in coords], tint, depth)

        patch(((.071,.514),(.164,.518),(.180,.545),(.179,.615),(.063,.615)),"ab7035", .019)
        part.grain(OILSKIN, (0,1,0))
        patch(((.075,.527),(.156,.530),(.168,.553),(.169,.606),(.069,.606)),"c28e45", .024)
        part.grain(0)
        patch(((.059,.604),(.177,.603),(.183,.629),(.063,.639)),"eabc71", .025)
        patch(((.059,.604),(.177,.603),(.177,.609),(.058,.610)),SEAM, .026)
        patch(((.153,.607),(.170,.607),(.171,.621),(.153,.623)),NAVY, .027)

    # The folded collar turns up without covering the jaw.
    collar = (
        (.870,0,-.014,.160,.135,"86663c"),
        (.886,0,-.017,.158,.135,"425968"),
        (.924,0,-.015,.140,.111,"385466"),
        (.941,0,-.010,.121,.103,"4c6571"),
        (.947,0,-.010,.112,.100,"283e4c"),
    )
    shell(part, collar, 20, .025)
    part.grain(SKIN)
    part.ell((0,.943,-.003),(.093,.032,.086),"efc19c",16,7)

    # Shoulder yoke and hanging loop make the back read from the farm camera.
    part.grain(0)
    trim_panel(part, [(-.142,.846),(-.097,.804),(0,.786),(.097,.804),(.142,.846),
                      (.083,.823),(0,.802),(-.083,.823)], "a87843", .015,-1)
    part.beam((-.033,.892,-.144),(-.009,.916,-.142),.005,"5d7075",n=5)
    part.beam((-.009,.916,-.142),(.031,.894,-.142),.005,"5d7075",n=5)
    return part


def sleeve(side, name):
    part = OilskinPiece("FarmerArm"+name,(side*.235,.801,0))
    part.grain(OILSKIN, (0,-1,0))
    shell(part, (
        (-.231,side*.027,.008,.062,.063,"253e49"),
        (-.223,side*.026,.007,.074,.074,"426372"),
        (-.205,side*.026,.009,.075,.073,"52717a"),
        (-.197,side*.024,.006,.076,.075,"9a6e3d"),
        (-.153,side*.025,.004,.085,.080,"b9833f"),
        (-.105,side*.023,.001,.089,.089,"d4a04d"),
        (-.061,side*.019,-.004,.097,.097,"dba550"),
        (-.018,side*.018,-.006,.096,.096,"e4ad59"),
        (.023,side*.008,-.005,.077,.078,"e8b968"),
        (.044,side*.002,0,.042,.043,"d4a253"),
    ), 18, .065)

    part.grain(0)
    part.ell((side*.024,-.212,.080),(.014,.012,.008),"769095",10,5)
    part.grain(SKIN)
    part.ell((side*.028,-.250,.016),(.063,.055,.062),"f2c29d",14,8)
    part.ell((side*.006,-.247,.053),(.030,.029,.027),"edb998",10,6)
    return part


def rain_boot(side, name):
    shin = OilskinPiece("FarmerShin"+name,(side*.109,.278,0))
    boot = OilskinPiece("FarmerBoot"+name,(side*.109,.112,.018))
    shin.ell((0,-.014,.001),(.078,.081,.084),"49736f",14,8)
    shin.grain(OILSKIN)
    shell(shin, (
        (-.206,0,.018,.045,.050,INK_BLUE),
        (-.185,0,.018,.065,.072,NAVY),
        (-.148,0,.014,.079,.085,"374e5c"),
        (-.105,0,.009,.084,.089,"3d5d6a"),
        (-.070,0,.005,.086,.089,"4c6d79"),
        (-.057,0,.005,.091,.093,"b68a49"),
        (-.042,0,.005,.087,.090,"354d5c"),
        (-.038,0,.005,.081,.086,NAVY),
    ), 16, .02)
    boot.grain(OILSKIN)
    shell(boot, (
        (-.082,0,.018,.041,.057,"262d35"),
        (-.076,0,.018,.073,.111,"262d35"),
        (-.061,0,.018,.097,.145,"29343c"),
        (-.051,0,.019,.106,.157,"35465a"),
        (-.037,0,.018,.106,.157,"384958"),
        (-.031,0,.016,.106,.156,"72868b"),
        (-.024,0,.018,.104,.152,"3a5967"),
        (-.006,0,.023,.098,.143,"486976"),
        (.017,0,.016,.092,.122,"4c6d7b"),
        (.036,0,.009,.082,.095,"405e6b"),
        (.050,0,.002,.071,.076,"395562"),
        (.059,0,0,.059,.060,"314b5c"),
    ), 18, .022)
    return shin, boot


def build():
    scene = bpy.data.scenes.new("Farmer Oilskin Outfit")
    bpy.context.window.scene = scene
    material = bpy.data.materials.new("Farmer oilskin pigments")
    material.use_nodes = True
    nodes = material.node_tree.nodes
    surface = next(node for node in nodes if node.type == "BSDF_PRINCIPLED")
    colors = nodes.new("ShaderNodeVertexColor")
    colors.layer_name = "Pigment"
    material.node_tree.links.new(colors.outputs["Color"], surface.inputs["Base Color"])
    surface.inputs["Roughness"].default_value = .63
    root = bpy.data.objects.new("SH_FarmerOilskin", None)
    scene.collection.objects.link(root)

    parts = [jacket(), sleeve(-1,"L"), sleeve(1,"R"),
             *rain_boot(-1,"L"), *rain_boot(1,"R")]
    models = []
    for part in parts:
        obj = part.mesh(scene, root, material)
        obj.data.calc_loop_triangles()
        print(f"SPROUT_OILSKIN_MESH part={part.name} triangles={len(obj.data.loop_triangles)}")
        models.append(obj)
    bpy.data.libraries.write(str(ROOT / "ArtSource/FarmerOilskin.blend"), {scene}, compress=True)

    mirror = Matrix.Diagonal((-1., 1., 1., 1.))
    for model in models:
        model.data.transform(mirror)
        model.data.flip_normals()
        model.data.update()
        model.location.x *= -1
        model.select_set(True)
    root.select_set(True)
    bpy.context.view_layer.objects.active = root
    bpy.ops.export_scene.fbx(
        filepath=str(ROOT / "Assets/_Game/Resources/HarborArt/FarmerOilskin.fbx"),
        use_selection=True, object_types={"MESH", "EMPTY"},
        axis_forward="-Z", axis_up="Y", apply_scale_options="FBX_SCALE_ALL",
        colors_type="SRGB", prioritize_active_color=True, bake_anim=False,
    )


if __name__ == "__main__":
    build()
