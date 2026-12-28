"""Author the farmer's sewn oilskin cap on the original head mesh and pivot."""
from math import cos, pi, sin
from pathlib import Path
from runpy import run_path

import bpy
from mathutils import Matrix, Vector


def sew_rain_hat(head, to_blender):
    count = 48
    angles = [2 * pi * index / count for index in range(count)]

    def ring(rx, rz, height, brim=0.0, rear=0.0, shift=-.035):
        points = []
        panel_fold = max(0.0, 1 - abs(height - .327) / .112)
        for angle in angles:
            fore = sin(angle)
            back = max(0.0, -fore)
            curl = brim * (.019 * cos(angle)**4 - .049 * back**2 + .005 * sin(angle * 3 + .7))
            wrinkle = .0045 * panel_fold * sin(3 * angle + .4)
            z = shift + (rz + rear * back) * fore
            x = rx * cos(angle) * (1 + .014 * cos(4 * angle))
            points.append((x, height + curl + wrinkle, z))
        start = len(head.verts)
        head.verts.extend(to_blender(point) for point in points)
        return list(range(start, start + count)), points

    # The brim folds under at the edge, hangs down at the nape and lifts
    # away from the face. The front reaches a little less than the straw hat.
    sections = [
        ((.230, .198, .204), "3d506a"),
        ((.300, .265, .186, .50, .029), "536983"),
        ((.368, .345, .184, 1.0, .075), "466681"),
        ((.375, .349, .190, 1.0, .078), "3e5873"),
        ((.376, .350, .198, 1.0, .078), "e7c9a0"),
        ((.367, .344, .205, 1.0, .075), "80a3bb"),
        ((.353, .327, .211, .92, .059), "6087a5"),
        ((.333, .303, .221, .55, .032), "688ead"),
        ((.311, .271, .230, .14, .008), "769bb5"),
        ((.309, .267, .240), "47566b"),
        ((.307, .265, .257), "52637c"),
        ((.300, .259, .265), "547491"),
        ((.293, .249, .290), "5d84a6"),
        ((.281, .236, .323), "688eae"),
        ((.260, .217, .356), "7197b5"),
        ((.227, .190, .386), "7da2be"),
        ((.183, .154, .408), "86abc4"),
        ((.132, .113, .426), "8bafc7"),
        ((.073, .066, .434), "91b3ca"),
        ((.023, .022, .436), "97b7ce"),
    ]
    rings = [ring(*shape) for shape, _ in sections]
    head.portrait_role = 4
    head.face(rings[0][0], sections[0][1])
    for row, ((lower, _), (upper, _)) in enumerate(zip(rings, rings[1:])):
        tint = sections[row + 1][1]
        head.portrait_role = 3 if tint == "e7c9a0" else 4
        for a in range(count):
            b = (a + 1) % count
            shade = tint
            # A narrow dyed seam runs between each pair of waxed panels.
            if row in range(11, 18) and a in (5, 17, 29, 41):
                shade = "4e6f8c" if row < 15 else "7194b0"
            head.face((lower[a], upper[a], upper[b], lower[b]), shade, True)
    head.face(reversed(rings[-1][0]), sections[-1][1])

    head.portrait_role = 0
    # Small raised stitches catch light against the satin cloth without a decal.
    for index in (5, 17, 29, 41):
        for row in range(12, 18):
            a = Vector(rings[row][1][index])
            b = Vector(rings[row + 1][1][index])
            normal = Vector((cos(angles[index]), .68, sin(angles[index]))).normalized()
            head.beam(a.lerp(b, .20) + normal * .0022, a.lerp(b, .62) + normal * .0022,
                      .0016, "dcd2bb", n=4)

    # The buckle is sewn into the band's side. The opposite side stays soft.
    head.box((.307, .248, -.056), (.017, .032, .077), "927044", .009)
    head.box((.317, .248, -.050), (.010, .029, .046), "c28b51", .005)
    head.ell((.322, .250, -.054), (.004, .007, .008), "f1c577", 8, 4)


def build(project, destination, source_directory=None):
    project = Path(project)
    destination = Path(destination)
    source_directory = Path(source_directory) if source_directory is not None else destination
    destination.mkdir(parents=True, exist_ok=True)
    source_directory.mkdir(parents=True, exist_ok=True)
    shared = run_path(str(project / "Tools/model_harbor.py"))
    head = shared["farmer_head"]()
    head.name = "FarmerRainHead"
    face_vertices = len(head.verts)
    face_triangles = sum(len(face) - 2 for face in head.faces)
    sew_rain_hat(head, shared["unity"])
    hat_triangles = sum(len(face) - 2 for face in head.faces) - face_triangles

    workshop = bpy.data.scenes.new("Farmer Oilskin Workshop")
    window = bpy.context.window
    original_scene = window.scene
    fabric = bpy.data.materials.new("Sprout Harbor pigments")
    saved_names = []
    try:
        # Re-exporting from an open source scene must keep Unity's mesh and hierarchy names.
        for block, name in ((bpy.data.objects, "SH_FarmerRainHead"),
                            (bpy.data.objects, head.name),
                            (bpy.data.meshes, head.name)):
            existing = block.get(name)
            if existing:
                saved_names.append((existing, name))
                existing.name = name + " (editing)"
        window.scene = workshop
        fabric.use_nodes = True
        shader = next(node for node in fabric.node_tree.nodes if node.type == "BSDF_PRINCIPLED")
        pigment = fabric.node_tree.nodes.new("ShaderNodeVertexColor")
        pigment.layer_name = "Pigment"
        fabric.node_tree.links.new(pigment.outputs["Color"], shader.inputs["Base Color"])
        shader.inputs["Roughness"].default_value = .71

        group = bpy.data.objects.new("SH_FarmerRainHead", None)
        workshop.collection.objects.link(group)
        model = head.mesh(workshop, group, fabric)
        # Match the Farmer FBX facing convention used at the head's attachment point.
        model.data.transform(Matrix.Diagonal((-1., 1., 1., 1.)))
        model.data.flip_normals()
        model.data.update()
        head.bake_lighting(model.data, mirrored=True)
        hat_group = model.vertex_groups.new(name="Oilskin hat")
        hat_group.add(list(range(face_vertices, len(head.verts))), 1.0, "REPLACE")

        group.select_set(True)
        model.select_set(True)
        window.view_layer.objects.active = model
        window.view_layer.update()
        bpy.ops.export_scene.fbx(
            filepath=str(destination / "FarmerRainHead.fbx"), use_selection=True,
            object_types={"MESH", "EMPTY"}, axis_forward="-Z", axis_up="Y",
            apply_scale_options="FBX_SCALE_ALL", colors_type="SRGB",
            prioritize_active_color=True, bake_anim=False, add_leaf_bones=False,
        )
        bpy.data.libraries.write(str(source_directory / "FarmerRainHead.blend"), {workshop}, compress=True)
        print(f"Farmer rain head: face={face_triangles} hat={hat_triangles} "
              f"total={face_triangles + hat_triangles} slots={len(model.material_slots)}")
    finally:
        window.scene = original_scene
        for obj in list(workshop.objects):
            mesh = obj.data
            bpy.data.objects.remove(obj, do_unlink=True)
            if isinstance(mesh, bpy.types.Mesh):
                bpy.data.meshes.remove(mesh)
        bpy.data.scenes.remove(workshop)
        bpy.data.materials.remove(fabric)
        for block, name in saved_names:
            block.name = name
