"""Author the market's fishing path and east bank in Unity metres."""
from math import cos, hypot, sin, tau
from pathlib import Path
from random import Random
from runpy import run_path

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "Assets/_Game/Resources/HarborArt"
workshop = run_path(str(ROOT / "Tools/model_harbor.py"))
shore = run_path(str(ROOT / "Tools/model_bank_relief.py"))
botany = run_path(str(ROOT / "Tools/model_border_plants.py"))
ground_paint = run_path(str(ROOT / "Tools/paint_farm_ground.py"))
lane = run_path(str(ROOT / "Tools/model_farm_lane.py"))
wash_at, blend = (ground_paint[key] for key in ("wash_at", "blend"))
GroundPart, unity = workshop["GroundPart"], workshop["unity"]
Plant, shoot, folded_blade = (botany[key] for key in ("Plant", "shoot", "folded_blade"))
UP = Vector((0, 1, 0))

# From the worn path to the standing area, then around the south of the display.
PAVERS = (
    (5.36, -.32, .24, .17), (5.77, -.51, .25, .19),
    (6.18, -.65, .28, .20), (6.63, -.85, .31, .22),
    (7.14, -.96, .32, .26), (7.48, -.57, .23, .20),
    (6.92, -.45, .23, .15), (6.59, -1.28, .22, .17),
    (6.75, -1.63, .20, .16), (6.86, -1.98, .23, .17),
    (6.90, -2.41, .21, .19), (6.74, -2.84, .20, .15),
    (6.35, -3.08, .27, .18), (5.91, -3.13, .26, .16),
    (5.48, -3.10, .23, .16), (5.01, -3.16, .27, .20),
    (4.55, -3.15, .24, .17), (4.10, -3.12, .24, .18),
    (3.65, -3.13, .21, .15), (3.30, -3.08, .19, .15),
)
# Different widths and broken seams continue the same modern-day river strata.
OUTCROPS = (
    # x, z, width, depth, height, bedding angle, dry top, damp stone
    (8.81, 2.87, .67, 1.02, .61, -.45, "a39b88", "716e64"),
    (9.23, 2.12, .58, .80, .52, -.31, "a49f94", "6a726a"),
    (9.45, 1.48, .49, .53, .39, -.52, "959e97", "64746d"),
    (8.27, .37, .44, .73, .44, -.25, "a6a791", "6a776b"),
    (8.70, .92, .52, .44, .41, -.33, "939e94", "677670"),
    (8.66, -1.92, .61, .76, .55, -.25, "a6a491", "69776a"),
    (9.12, -2.51, .68, .80, .55, -.51, "9a9d8a", "617267"),
    (9.53, -2.95, .48, .58, .43, -.34, "939f96", "5f716e"),
    (8.82, -3.35, .52, .60, .44, -.48, "a6a396", "6d7469"),
    (8.39, -5.16, .53, .71, .54, -.31, "a4a290", "627369"),
    (8.85, -5.71, .61, .90, .48, -.39, "8f968f", "606e66"),
    (8.57, -6.46, .45, .64, .44, -.44, "9aa093", "65736c"),
)
# Tall stems avoid the two open fishing corridors. Small flowers mark the path.
PLANTINGS = (
    (8.39, 2.46, .38, .48, .88, 12, 4),
    (9.08, 1.88, .32, .36, .73, 9, 3),
    (8.08, .79, .27, .42, .79, 10, 4),
    (7.93, -1.59, .30, .33, .78, 12, 3),
    (8.42, -2.68, .37, .40, .97, 13, 4),
    (8.51, -3.69, .29, .32, .75, 11, 3),
    (7.88, -5.30, .26, .35, .89, 11, 4),
    (8.25, -6.69, .24, .43, .73, 11, 2),
)

def tint(hex_color, bias):
    values = (int(hex_color[i:i+2], 16) for i in (0, 2, 4))
    return "".join(f"{max(0, min(255, value + bias)):02x}" for value in values)


def stone(ground, rng, x, z, base, width, depth, height, angle, dry, damp, land=False):
    """Draw four offset contours, keeping seams legible in the normal game view."""
    corners = (
        (-.85, -.59), (-.32, -.92), (.52, -.87), (.99, -.26),
        (.81, .61), (.19, .96), (-.60, .69), (-.98, .16),
    )
    irregularity = .09 if land else .23
    outline = [(u*rng.uniform(1-irregularity, 1+irregularity),
                v*rng.uniform(1-irregularity, 1+irregularity)) for u, v in corners]
    facets = [rng.randint(-9, 5) for _ in outline]
    bedding = rng.uniform(.12, .27)
    slump = [(-u*bedding - v*.13 + rng.uniform(-.10, .10)) * height for u, v in outline]
    rings = []
    c, s = cos(angle), sin(angle)
    profiles = ((0, .87, 0), (.67, 1, 0), (1, .78, .04)) if land else (
        (0, .84, -.03), (.32, 1, 0), (.72, .89, -.07), (1, .60, -.21),
    )
    for level, scale, drift in profiles:
        ring = []
        for i, (u, v) in enumerate(outline):
            local_x = (u * scale + drift) * width
            local_z = v * scale * depth
            ring.append(len(ground.verts))
            ground.verts.append(unity((
                x + local_x*c - local_z*s,
                base + height*level + slump[i]*level,
                z + local_x*s + local_z*c,
            )))
        rings.append(ring)

    def face(points, tones):
        ground.brush_faces[len(ground.faces)] = (6, tones)
        ground.face(points, tones[0])

    moss_direction = rng.uniform(-1.0, .30)
    colors = []
    for band, (level, _, _) in enumerate(profiles):
        row = []
        for i, (u, v) in enumerate(outline):
            if land:
                color = blend(damp, dry, level)
            else:
                y = base + (height+slump[i])*level
                dryness = max(0, min(1, (y+.46)/.55))
                moss = max(0, 1 - abs(v-moss_direction)*1.6) * max(0, .50-u*.63)
                speckle = (.83 + .17*cos(x+z+3*u)) * dryness * level
                color = blend(blend(damp, dry, dryness), "7d8c66", min(.69,moss*speckle))
            row.append(tint(color, facets[i] + (3 if band == len(profiles)-1 else -1)))
        colors.append(row)
    for band, (bottom, top) in enumerate(zip(rings, rings[1:])):
        dark, light = colors[band], colors[band+1]
        for i in range(len(facets)):
            j = (i + 1) % len(facets)
            face((bottom[i], top[i], top[j], bottom[j]), (dark[i], light[i], light[j], dark[j]))

    center = len(ground.verts)
    ground.verts.append(unity((x - width*.13, base+height*(1.02 if land else 1.08), z - depth*.13)))
    cap = colors[-1]
    crown = blend(cap[1], cap[4], .43)
    for i in range(len(facets)):
        j = (i + 1) % len(facets)
        face((rings[-1][j], rings[-1][i], center), (cap[j], cap[i], crown))


def worn_ground(ground, knots, width):
    spine = lane["rounded_spine"](knots, .32)
    rows = []
    for i, (x, z) in enumerate(spine):
        a, b = spine[max(0,i-1)], spine[min(i+1,len(spine)-1)]
        dx, dz = b[0]-a[0], b[1]-a[1]
        length = hypot(dx,dz)
        taper = min(1.0, .34 + min(i,len(spine)-1-i)*.37)
        edge = sin(i*2.37)*.08
        row = []
        for offset, mix in ((-1,0),(-.64,.27),(-.26,.71),(.35,.68),(.73,.22),(1,0)):
            # The outer edge picks up the meadow's original seasonal pigment.
            spread = (offset + edge)*width*taper
            px, pz = x-dz/length*spread, z+dx/length*spread
            pigment = blend(wash_at(px,pz), "b4a284", mix*taper)
            row.append((len(ground.verts), pigment))
            ground.verts.append(unity((px,.007 + .007*mix,pz)))
        rows.append(row)
    for a, b in zip(rows,rows[1:]):
        for j in range(len(a)-1):
            indices, colors = zip(a[j+1], b[j+1], b[j], a[j])
            ground.brush_faces[len(ground.faces)] = (0, colors)
            ground.face(indices, colors[0])


def sedges(plants, rng, ground_height, has_space, x, z, rx, rz, height, blades, stems):
    palettes = (
        ("8ca274", "6f8b5e", "5c7860"),
        ("9eaf71", "789256", "5c7553"),
        ("899d72", "768d6c", "587461"),
        ("b2b475", "8b9c5d", "697e54"),
    )
    for i in range(blades):
        angle = i * 2.399963 + rng.uniform(-.42, .42)
        r = rng.uniform(.08, 1)
        px, pz = x + rx * r*cos(angle), z + rz * r*sin(angle)
        y = ground_height(px, pz)
        if y < -.44 or not has_space(px, pz, y+.037):
            continue
        direction = Vector((cos(angle) * rng.uniform(.14, .35),
                            height * rng.uniform(.45, .86), sin(angle) * rng.uniform(.14, .30)))
        if not all(has_space(px + direction.x*t, pz + direction.z*t, y + direction.y*t-.035)
                   for t in (.3,.6,.9)):
            continue
        folded_blade(plants, Vector((px, y-.028, pz)), direction, rng.uniform(.028, .044),
                     rng.uniform(-.49, .46), palettes[i % len(palettes)], rng.random(), 0, .88)

    for i in range(stems):
        px, pz = x + rng.uniform(-rx*.58, rx*.58), z + rng.uniform(-rz*.61, rz*.61)
        y = ground_height(px, pz)
        if y < -.41 or not has_space(px, pz, y+.023):
            continue
        foot = Vector((px, y-.040, pz))
        rise = height*rng.uniform(.77, 1.11)
        phase = rng.random()
        elbow = foot + Vector((.039, rise*.52, -.014))
        top = foot + Vector((rng.uniform(.082, .17), rise, rng.uniform(-.13, .11)))
        if not has_space(elbow.x, elbow.z, elbow.y-.03):
            continue
        shoot(plants, ((foot, .016, 0), (elbow, .011, .22), (top, .007, .84)), phase, "798258", sides=4)
        seed = top + Vector((.018, rise*.16, .016))
        shoot(plants, ((top, .016, .84), (top.lerp(seed,.40), .037, .89),
                      (seed, .016, .98)),
              phase, ("8f6446", "af8054", "96714d")[i % 3], sides=5)


def path_flowers(plants, rng):
    petal = botany["petal"]
    for x, z, count in ((6.18, .09, 3), (6.72, -3.41, 5), (3.24, -3.64, 3)):
        for i in range(count):
            foot = Vector((x + rng.uniform(-.21, .21), -.020, z + rng.uniform(-.19, .19)))
            phase = rng.random()
            top = foot + Vector((rng.uniform(-.06, .09), rng.uniform(.135, .255), rng.uniform(-.05, .07)))
            elbow = foot.lerp(top, .51)
            shoot(plants, ((foot, .009, 0), (elbow, .007, .14), (top, .006, .42)), phase, "697e58", sides=4)
            folded_blade(plants, elbow, Vector((.07, .03, .05 if i % 2 else -.06)),
                         .017, .22, ("8fa577", "7d986c", "657e5c"), phase, .14, .40)
            shoot(plants, ((top, .025, .76), (top + UP*.014, .017, .77)), phase, "efc674", sides=6)
            for j in range(5):
                angle = (j/5 + phase) * tau
                across = Vector((-sin(angle), 0, cos(angle)))
                axis = Vector((cos(angle), 0, sin(angle)))
                petal(plants, top, axis, across, UP, rng.uniform(.040, .058), .025,
                      ("f1e0c1", "fff4d6", "e6d2b0", "c5a993"), phase, False)


def build():
    rng = Random(17043)
    rim, _ = workshop["meadow_rim"]()
    samples, length = shore["subdivide"](rim)
    _, bed = shore["build_band"]("Spec", samples, length)

    down = Vector(unity((0, -1, 0)))

    def top_height(mesh, x, z):
        hit, _, _, _ = mesh.ray_cast(Vector(unity((x, 3, z))), down, 7)
        return hit.z if hit is not None else -1.48

    def bank_height(x, z):
        return top_height(bed, x, z)

    rocks = GroundPart("LandingStone")
    paver_colors = ("a5aba2", "a8a69a", "aeb0a4", "9fa9a4", "b4ada0")
    for i, (x, z, width, depth) in enumerate(PAVERS):
        pigment = paver_colors[i % len(paver_colors)]
        stone(rocks, rng, x, z, -.028, width, depth, rng.uniform(.063, .087),
              rng.uniform(-.42,.52), pigment, tint(pigment, -25), land=True)
    for index, (x, z, width, depth, h, angle, dry, damp) in enumerate(OUTCROPS):
        lift = (1.03, .80, .70, .90)[index % 4]
        stone(rocks, rng, x, z, bank_height(x,z)-.15, width, depth, h*lift, angle, dry, damp)
        for j in range(2):
            px, pz = x + rng.uniform(.14, .53), z + rng.uniform(-.62,.47)
            surface = bank_height(px,pz)
            if surface < -.57:
                continue
            stone(rocks, rng, px, pz, surface-.065, width*rng.uniform(.23,.45), depth*.30,
                  h*rng.uniform(.30,.52), angle + .24*j, tint(dry, -6), damp)
    rock_surface = BVHTree.FromPolygons(rocks.verts, rocks.faces)

    def has_space(x, z, y):
        return top_height(rock_surface, x, z) <= y

    worn_ground(rocks, ((5.38,-.32),(6.15,-.65),(6.86,-.84),(7.52,-.86)), .50)
    worn_ground(rocks, ((3.36,-3.14),(5.97,-3.04),(6.76,-2.79),
                        (6.94,-1.98),(6.59,-1.27)), .39)
    plants = Plant("LandingPlant")
    for group in PLANTINGS:
        sedges(plants, rng, bank_height, has_space, *group)
    path_flowers(plants, rng)

    scene = bpy.data.scenes.new("Sprout Harbor river landing")
    bpy.context.window.scene = scene
    material = bpy.data.materials.new("River landing pigments")
    material.use_nodes = True
    pigment = material.node_tree.nodes.new("ShaderNodeVertexColor")
    pigment.layer_name = "Pigment"
    surface = next(node for node in material.node_tree.nodes if node.type == "BSDF_PRINCIPLED")
    material.node_tree.links.new(pigment.outputs["Color"], surface.inputs["Base Color"])
    surface.inputs["Roughness"].default_value = .82
    root = bpy.data.objects.new("SH_RiverLanding", None)
    scene.collection.objects.link(root)
    models = []
    for part in (rocks, plants):
        obj = part.mesh(scene, root, material)
        obj.data.calc_loop_triangles()
        print(f"SPROUT_LANDING_MESH {part.name} triangles={len(obj.data.loop_triangles)}")
        models.append(obj)
    bpy.data.libraries.write(str(ROOT / "ArtSource/RiverLanding.blend"), {scene}, compress=True)

    mirror = Matrix.Diagonal((-1., 1., 1., 1.))
    for model in models:
        model.data.transform(mirror)
        model.data.flip_normals()
        model.data.update()
        model.select_set(True)
    root.select_set(True)
    bpy.context.view_layer.objects.active = root
    bpy.ops.export_scene.fbx(
        filepath=str(ART / "RiverLanding.fbx"), use_selection=True, object_types={"MESH", "EMPTY"},
        axis_forward="-Z", axis_up="Y", apply_scale_options="FBX_SCALE_ALL",
        colors_type="SRGB", prioritize_active_color=True, bake_anim=False,
    )


if __name__ == "__main__":
    build()
