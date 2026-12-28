"""Author the four seasonal hydrangea meshes and the reusable, empty flower box."""
from math import cos, sin, sqrt, tau
from pathlib import Path
from random import Random
from runpy import run_path

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "Tools"
shared = run_path(str(TOOLS / "model_border_plants.py"))
Plant, shoot = shared["Plant"], shared["shoot"]
UP = Vector((0, 1, 0))
FRONT = Vector((0, 0, 1))

STATES = {
    "SpringBud": (("a8be6c", "8fa653", "587a4e"), ("91a662", "afb974", "d9ce9a", "71834f"), .062, 6, 2),
    "SummerBloom": (("799a67", "63875a", "426553"), ("8f99cb", "b1c6ed", "d5ddf4", "717cac"), .166, 15, 2),
    "AutumnFade": (("b59057", "a1774f", "795340"), ("9c777b", "c0948b", "dab59b", "85666a"), .121, 11, 1),
    "WinterStem": (None, ("866a57", "ad8b6d", "c8aa87", "6d5749"), .087, 7, 0),
}
SILVER = ("a296c6", "c6b9e6", "e6d7ed", "8778a9")


def leaf(mesh, base, axis, width, palette, phase, weight):
    side = Vector((axis.z, 0, -axis.x)).normalized()
    normal = axis.cross(side).normalized()
    length = axis.length
    stations = ((0, 0), (.13, .55), (.30, .90), (.45, .82), (.57, 1),
                (.69, .73), (.79, .75), (.90, .40), (1, 0))
    for underside in (False,True):
        rows = []
        for fraction, spread in stations:
            peak = sin(fraction * tau * .5)
            lift = length * (.09 if underside else .15) * peak
            center = base + axis * fraction + normal * lift
            midpoint = mesh.vert(center, phase, weight + fraction * .26)
            if spread == 0:
                rows.append((midpoint, midpoint, midpoint))
                continue
            border = center - normal * (length * .14 * peak)
            rows.append((mesh.vert(border - width * spread * side, phase, weight + fraction * .26),
                         midpoint,
                         mesh.vert(border + width * spread * side, phase, weight + fraction * .26)))
        for a, b in zip(rows, rows[1:]):
            for j, color in enumerate(palette[:2]):
                panel = tuple(dict.fromkeys((a[j], b[j], b[j+1], a[j+1])))
                mesh.outward(panel, palette[2] if underside else color,
                             -normal if underside else normal, True)
    # A fine pale midrib helps read the leaf above the flower box.
    for (start,_),(end,_) in zip(stations[1:5],stations[2:6]):
        p = base + axis*start + normal*(length*.15*sin(start*tau*.5)+.002)
        q = base + axis*end + normal*(length*.15*sin(end*tau*.5)+.002)
        indices = (mesh.vert(p-side*.0016,phase,weight+start*.26),
                   mesh.vert(p+side*.0016,phase,weight+start*.26),
                   mesh.vert(q,phase,weight+end*.26))
        mesh.outward(indices,palette[0],normal)


def floret(mesh, center, normal, scale, palette, phase, turn):
    horizontal = normal.cross(FRONT).normalized()
    other = horizontal.cross(normal).normalized()
    for lobe in range(4):
        a = turn + lobe * tau / 4
        axis = horizontal * cos(a) + other * sin(a)
        side = -horizontal * sin(a) + other * cos(a)
        petals = ((.08, 0, .04), (.38, .31, .03), (.79, .39, .06),
                  (1, .06, .18), (.87, -.29, .16), (.47, -.32, .04))
        def vertex(position):
            x, y, z = position
            return mesh.vert(center + scale*(axis*x+side*y+normal*z), phase, .76)
        outline = [vertex(p) for p in petals]
        ridge = vertex((.61, 0, .085))
        lower = vertex((.56, 0, -.02))
        for i, start in enumerate(outline):
            end = outline[(i+1)%len(outline)]
            mesh.outward((start,end,ridge),palette[2 if i in (2,3) else 1 if i in (1,4) else 0],normal)
            mesh.outward((start,end,lower),palette[3],-normal)
    button = mesh.vert(center + normal * (scale * .12), phase, .76)
    rim = [mesh.vert(center + scale*.135*(horizontal*cos(tau*i/5)+other*sin(tau*i/5)),
                     phase,.76) for i in range(5)]
    for i, start in enumerate(rim):
        mesh.outward((start,rim[(i+1)%5],button),palette[2],normal)


def heads(mesh, origin, radius, count, palette, phase, rng):
    shoot(mesh, [(origin-UP*radius*.19,radius*.60,.76),
                 (origin+UP*radius*.25,radius*.88,.76),
                 (origin+UP*radius*.69,radius*.66,.76)],
          phase,palette[3],7)
    for i in range(count):
        y = .19 + .81 * (i+.5) / count
        angle = i*2.39996 + .32
        ring = sqrt(max(0,1-y*y))
        normal = Vector((cos(angle)*ring,y,sin(angle)*ring))
        node = origin + normal*radius*rng.uniform(.88,1.08)
        size = radius*(.34 if count>=11 else .31)*rng.uniform(.85,1.19)
        floret(mesh,node,normal,size,palette,phase,rng.uniform(0,tau))


def plant(phase_name):
    mesh = Plant(phase_name)
    palette, blooms, radius, count, leaf_pairs = STATES[phase_name]
    rng = Random(180417)
    for i, (angle, reach, height) in enumerate((
            (.13,.26,.50),(1.39,.21,.67),(2.62,.28,.54),(3.74,.22,.65),(5.12,.25,.47))):
        outward = Vector((cos(angle),0,sin(angle)))
        sideways = Vector((-sin(angle),0,cos(angle)))
        trunk = outward*.043 - UP*.012
        fork = outward*(.065+reach*.28) + UP*(height*.47)
        crown = outward*reach + UP*height
        phase = (.10+i*.618034) % 1
        color = "8d6953" if phase_name=="WinterStem" else "7a8252"
        shoot(mesh,[(trunk,.021,0),(trunk.lerp(fork,.45),.017,.04),(fork,.012,.20),
                    (fork.lerp(crown,.45),.009,.44),(crown,.004,.76)],phase,color)
        if leaf_pairs:
            for pair in range(leaf_pairs):
                place = fork.lerp(crown,.14+.35*pair)
                weight = .28+pair*.24
                for sign in (-1,1):
                    vector = outward*(.38+.15*pair) + sideways*(.78*sign) + UP*(.18+.16*pair)
                    length = rng.uniform(.212,.305)*(1-.15*pair)
                    leaf(mesh,place,vector.normalized()*length,rng.uniform(.064,.101),palette,phase,weight)
        else:
            for sign in (-1,1):
                twig = fork + UP*.114 + sideways*sign*.10 + outward*.037
                shoot(mesh,[(fork,.008,.20),(fork.lerp(twig,.58),.005,.44),(twig,.002,.64)],phase,"926e59")
        color_set = SILVER if phase_name=="SummerBloom" and i in (2,4) else blooms
        heads(mesh,crown,radius*rng.uniform(.82,1.09),count,color_set,phase,rng)
    return mesh


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = "Sprout Harbor Seasonal Hydrangeas"
    material = bpy.data.materials.new("Harbor Pigments")
    material.use_nodes = True
    painter = material.node_tree.nodes.new("ShaderNodeVertexColor")
    painter.layer_name = "Pigment"
    surface = next(node for node in material.node_tree.nodes if node.type == "BSDF_PRINCIPLED")
    material.node_tree.links.new(painter.outputs["Color"],surface.inputs["Base Color"])
    surface.inputs["Roughness"].default_value = .87
    reflect = Matrix.Diagonal((-1.,1.,1.,1.))

    def export(key, pieces):
        group = bpy.data.objects.new("SH_"+key,None)
        scene.collection.objects.link(group)
        bodies = []
        for part in pieces:
            node = part.mesh(scene,group,material)
            node.data.transform(reflect)
            node.data.flip_normals()
            node.data.update()
            node.data.calc_loop_triangles()
            print("SPROUT_BED_MODEL",node.name,len(node.data.loop_triangles),"triangles")
            bodies.append(node)
        for node in scene.objects:
            node.select_set(node==group or node in bodies)
        bpy.context.view_layer.objects.active = group
        bpy.context.view_layer.update()
        bpy.ops.export_scene.fbx(filepath=str(ROOT/"Assets/_Game/Resources/HarborArt"/(key+".fbx")),
            use_selection=True, object_types={"MESH","EMPTY"},axis_forward="-Z",axis_up="Y",
            apply_scale_options="FBX_SCALE_ALL",colors_type="SRGB",prioritize_active_color=True,
            bake_anim=False,add_leaf_bones=False)
        return bodies

    shrub = export("SeasonalHydrangea", (plant(phase) for phase in STATES))
    box = run_path(str(TOOLS/"model_garden_props.py"))["planter"]
    stand, = export("FlowerBox",(box(),))
    for i, node in enumerate(shrub):
        node.location.x = (i-1.5)*1.52
    stand.location = (-.76,0,-.33)
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/"ArtSource/SeasonalHydrangeas.blend"),compress=True,copy=True)


if __name__=="__main__":
    build()
