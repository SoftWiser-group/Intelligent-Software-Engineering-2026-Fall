"""Build the shoreline meshes and bake their bed depths in the same metres."""
from math import ceil
import json
from pathlib import Path
from random import Random
from runpy import run_path
from struct import pack
from zlib import compress, crc32

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "Assets/_Game/Resources/HarborArt"
workshop = run_path(str(ROOT / "Tools/model_harbor.py"))
GroundPart = workshop["GroundPart"]
unity = workshop["unity"]
grass_edge = run_path(str(ROOT / "Tools/paint_farm_ground.py"))["GRASS_EDGE"]
settings = json.loads((ART.parent / "BankProfile.json").read_text(encoding="utf-8"))
WATER = settings["waterHeight"]
MAX_DEPTH = settings["maxDepth"]


def subdivide(rim):
    outline = [Vector((.981 * x, .981 * z)) for x, z in rim]
    samples = []
    along = 0
    for index, start in enumerate(outline):
        move = outline[(index + 1) % len(outline)] - start
        length = move.length
        if length < .001:
            continue
        steps = ceil(length / .43)
        for k in range(steps):
            blend = k / steps
            samples.append((start + move * blend, along + length * blend))
        along += length
    return samples, along


def radial_direction(samples, index):
    # The island is star-shaped around its center. Keeping rows on the same
    # rays avoids folded strips in the concave corners of the silhouette.
    center = samples[index][0]
    heading = (samples[(index + 2) % len(samples)][0] - samples[index - 2][0]).normalized()
    outward = Vector((heading.y, -heading.x))
    radial = center.normalized()
    return radial / max(.68, radial.dot(outward))


def build_band(style, samples, length):
    section = run_path(str(ROOT / f"Tools/BankStudy/{style}.py"))["section"]
    bank = GroundPart(style)
    rows = []
    seam = section(0)
    for index, (center, along) in enumerate(samples):
        profile = section(along)
        seam_blend = max(0.0, 1.0 - (length - along) / 1.8)
        profile = tuple((offset + (seam[k][0] - offset) * seam_blend, height,
                         grass_edge if k == 0 else color)
                        for k, (offset, height, color) in enumerate(profile))
        if profile[-1][1] > WATER - MAX_DEPTH + .001:
            offset, _, color = profile[-1]
            profile += ((offset + .82, WATER - MAX_DEPTH, color),)
        direction = radial_direction(samples, index)
        rows.append(profile)
        for offset, height, _ in profile:
            at = center + offset * direction
            bank.verts.append(unity((at.x, height, at.y)))

    rings = len(rows[0])
    for i in range(len(samples)):
        j = (i + 1) % len(samples)
        for k in range(rings - 1):
            tones = (rows[i][k][2], rows[j][k][2], rows[j][k+1][2], rows[i][k+1][2])
            bank.brush_faces[len(bank.faces)] = (0 if k == 0 else 6, tones)
            bank.face((i*rings+k, j*rings+k, j*rings+k+1, i*rings+k+1), tones[0], True)

    # Include the dry cap in the bake so bilinear filtering cannot pull deep
    # water into pixels right next to the above-water edge.
    cap = [i * rings for i in reversed(range(len(samples)))]
    depth_mesh = BVHTree.FromPolygons(bank.verts, [*bank.faces, cap])
    dress_bank(bank, samples, rows)
    return bank, depth_mesh


def dress_bank(bank, samples, rows):
    details = run_path(str(ROOT / "Tools/model_riverbank.py"))
    rock, leaf = details["rock"], details["leaf"]
    rng = Random(531)
    shades = ("a4997f", "aca28d", "b6a98f", "928a78", "b1a78f")
    next_patch = .60
    for i, (center, along) in enumerate(samples):
        if along < next_patch:
            continue
        next_patch = along + rng.uniform(1.25, 2.45)
        if center.x < 6.4 and center.y < 9.67:
            continue
        direction = radial_direction(samples, i)
        outer = rows[i][2]
        inner = rows[i][1]
        for k in range(rng.randrange(2, 5)):
            spread = rng.uniform(.30, .99)
            offset = inner[0] + (outer[0] - inner[0]) * spread
            bed = inner[1] + (outer[1] - inner[1]) * spread
            tangent = Vector((-direction.y, direction.x)).normalized()
            at = center + direction * offset + tangent * rng.uniform(-.32, .32)
            rock(bank, at.x, at.y, bed + .015,
                 rng.uniform(.18, .31) if k == 0 else rng.uniform(.059, .144), rng, shades)
        if rng.random() < .68:
            for k in range(rng.randrange(5, 9)):
                tx, tz = center + Vector((rng.uniform(-.12, .12), rng.uniform(-.16, .16)))
                leaf(bank, unity, tx, tz, rng.uniform(.17, .43), rng.uniform(0, 6.28),
                     rng.choice(("899d62", "788d5b", "99a46d")))


def png_chunk(label, payload):
    body = label + payload
    return pack(">I", len(payload)) + body + pack(">I", crc32(body))


def save_depth(style, mesh):
    size = settings["resolution"]
    bounds = settings["bounds"]
    scanlines = bytearray()
    for row in range(size - 1, -1, -1):
        z = bounds["y"] + bounds["w"] * (row + .5) / size
        scanlines.append(0)
        for column in range(size):
            x = bounds["x"] + bounds["z"] * (column + .5) / size
            point = mesh.ray_cast((x, -z, 1), (0, 0, -1), 4)[0]
            value = 1 if point is None else max(0.0, min(1, (WATER - point.z) / MAX_DEPTH))
            scanlines.append(round(value * 255))
    png = b"\x89PNG\r\n\x1a\n"
    png += png_chunk(b"IHDR", pack(">IIBBBBB", size, size, 8, 0, 0, 0, 0))
    png += png_chunk(b"IDAT", compress(scanlines, 9)) + png_chunk(b"IEND", b"")
    (ART / f"BankDepth{style}.png").write_bytes(png)


def build():
    scene = bpy.data.scenes.new("Sprout Harbor bank sections")
    bpy.context.window.scene = scene
    root = bpy.data.objects.new("SH_BankRelief", None)
    scene.collection.objects.link(root)
    material = bpy.data.materials.new("Bank pigment")
    material.use_nodes = True
    surface = next(node for node in material.node_tree.nodes if node.type == "BSDF_PRINCIPLED")
    pigment = material.node_tree.nodes.new("ShaderNodeVertexColor")
    pigment.layer_name = "Pigment"
    material.node_tree.links.new(pigment.outputs["Color"], surface.inputs["Base Color"])

    rim, _ = workshop["meadow_rim"]()
    samples, length = subdivide(rim)
    parts = []
    for index, style in enumerate(("Vibe", "Spec")):
        bank, depth_mesh = build_band(style, samples, length)
        save_depth(style, depth_mesh)
        model = bank.mesh(scene, root, material)
        model.location.x = index * 33
        parts.append(model)
        triangles = sum(len(face) - 2 for face in bank.faces)
        print(f"SPROUT_BANK_MODEL mode={style} stations={len(samples)} triangles={triangles}")

    bpy.data.libraries.write(str(ROOT / "ArtSource/ShoreBank.blend"), {scene}, compress=True)
    reflection = Matrix.Diagonal((-1., 1., 1., 1.))
    for obj in parts:
        obj.location.x = 0
        obj.data.transform(reflection)
        obj.data.flip_normals()
        obj.data.update()
        obj.select_set(True)
    root.select_set(True)
    bpy.context.view_layer.objects.active = root
    bpy.ops.export_scene.fbx(filepath=str(ART / "BankRelief.fbx"), use_selection=True,
                             object_types={"MESH", "EMPTY"}, axis_forward="-Z", axis_up="Y",
                             apply_scale_options="FBX_SCALE_ALL", colors_type="SRGB",
                             prioritize_active_color=True, bake_anim=False)


if __name__ == "__main__":
    build()
