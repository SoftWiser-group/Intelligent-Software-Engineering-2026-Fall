"""Export the grove candidates in the same metre and palette layout as OrchardCrown."""
from pathlib import Path
from runpy import run_path

import bpy
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[1]
House = run_path(str(ROOT / "Tools/model_cottage_detail.py"))["House"]
trunk_tools = run_path(str(ROOT / "Tools/model_tree_trunk.py"))
section = trunk_tools["section"]
BARK = trunk_tools["BARK"]


class GroveTree(House):
    def __init__(self, name):
        super().__init__(name)
        self.leaf_colors = {}
        self.leaf_normals = {}
        self.branch_bend = {}

    def mesh(self, scene, parent, material):
        model = super().mesh(scene, parent, material)
        paint = model.data.color_attributes["Pigment"]
        for loop in model.data.loops:
            tint = self.leaf_colors.get(loop.vertex_index)
            if tint is not None:
                paint.data[loop.index].color_srgb = tint
        if self.branch_bend:
            # Match the existing border-plant vertex input in all rendering passes.
            layer = model.data.uv_layers[0]
            layer.name = "Branch phase and bend"
            for loop in model.data.loops:
                layer.data[loop.index].uv = self.branch_bend.get(loop.vertex_index, (0,0))
        self.bake_leaf_normals(model.data)
        return model

    def bake_leaf_normals(self, mesh, mirrored=False):
        if not self.leaf_normals:
            return
        normals = [(0, 0, 0)] * len(mesh.vertices)
        for index, normal in self.leaf_normals.items():
            normals[index] = (-normal.x, normal.y, normal.z) if mirrored else normal
        mesh.normals_split_custom_set_from_vertices(normals)


def build_trunk(tree, species):
    if species == "Willow":
        stem = (
            ((-.040, -.06, .021), .280), ((-.028, .10, .010), .228),
            ((-.032, .39, .024), .168), ((-.053, .85, .044), .140),
            ((.005, 1.18, .041), .130), ((.103, 1.58, .020), .105),
            ((.229, 1.94, -.008), .081), ((.370, 2.28, .010), .049),
        )
        branches = (
            (.8, (((-.033, .93, .05), .094), ((-.228, 1.29, .01), .082),
                  ((-.526, 1.64, -.106), .066), ((-.742, 1.94, -.174), .046),
                  ((-.752, 2.21, -.164), .023))),
            (2.1, (((.103, 1.55, .020), .075), ((.282, 1.78, .205), .055),
                   ((.403, 2.12, .421), .027))),
            (4.4, (((.193, 1.84, .015), .068), ((.423, 1.96, -.197), .048),
                   ((.686, 2.14, -.281), .023))),
        )
        tones = ("866b52", "93765a", "7e644c", "9b7e64", "735c47", "927358")
    else:
        stem = (
            ((.018, -.06, -.030), .276), ((.024, .080, -.022), .225),
            ((.005, .31, -.011), .173), ((-.057, .77, .040), .149),
            ((-.097, 1.20, .120), .126), ((-.144, 1.64, .178), .103),
            ((-.234, 2.02, .207), .061), ((-.331, 2.27, .210), .028),
        )
        branches = (
            (.6, (((-.038, .69, .04), .120), ((.105, 1.07, -.082), .104),
                  ((.255, 1.41, -.162), .081), ((.391, 1.80, -.179), .053),
                  ((.520, 2.21, -.159), .026))),
            (2.7, (((-.077, 1.06, .083), .095), ((-.338, 1.37, .205), .084),
                   ((-.576, 1.78, .141), .052), ((-.798, 2.17, .15), .023))),
            (4.8, (((.213, 1.32, -.14), .072), ((.409, 1.60, -.007), .054),
                   ((.720, 2.035, .271), .025))),
        )
        tones = ("946c50", "a27a59", "8c674b", "a9805e", "7f5e47", "987351")
    section(tree, stem, .44, sides=16)
    for phase, branch in branches:
        section(tree, branch, phase, sides=9)
    for index, (x, z) in enumerate(((-.52, -.17), (.41, .28), (.26, -.42), (-.18, .44))):
        section(tree, (((x * .16, .24, z * .16), .121), ((x * .50, .11, z * .50), .088),
                       ((x, -.045, z), .032)), .93 * index, sides=8)
    recolor = dict(zip(BARK, tones))
    tree.tints[:] = [recolor[pigment] for pigment in tree.tints]


def build():
    scene = bpy.data.scenes.new("Sprout Harbor shore grove")
    bpy.context.window.scene = scene
    root = bpy.data.objects.new("SH_ShoreGrove", None)
    scene.collection.objects.link(root)
    material = bpy.data.materials.new("Grove pigment")
    material.use_nodes = True
    surface = next(node for node in material.node_tree.nodes if node.type == "BSDF_PRINCIPLED")
    pigment = material.node_tree.nodes.new("ShaderNodeVertexColor")
    pigment.layer_name = "Pigment"
    material.node_tree.links.new(pigment.outputs["Color"], surface.inputs["Base Color"])
    surface.inputs["Roughness"].default_value = .85

    def triangle_count(part):
        return sum(len(face) - 2 for face in part.faces)

    trees = []
    for column, style in enumerate(("Vibe", "Spec", "Sprays")):
        build_crown = run_path(str(ROOT / f"Tools/GroveStudy/{style}.py"))["build_crown"]
        for row, species in enumerate(("Willow", "Alder")):
            name = style + species
            tree = GroveTree(name)
            build_trunk(tree, species)
            trunk_tris = triangle_count(tree)
            build_crown(tree, species.lower())
            total_tris = triangle_count(tree)
            if total_tris - trunk_tris > 3000:
                raise ValueError(f"{name} exceeds the foliage triangle budget")
            model = tree.mesh(scene, root, material)
            trees.append((model, tree))
            model.location = (column * 4.5, row * 4.3, 0)
            print(f"SPROUT_GROVE_MESH name={name} canopy={total_tris - trunk_tris} full={total_tris}")

    bpy.data.libraries.write(str(ROOT / "ArtSource/ShoreGrove.blend"), {scene}, compress=True)

    mirror = Matrix.Diagonal((-1., 1., 1., 1.))
    for model, tree in trees:
        model.location = (0, 0, 0)
        model.data.transform(mirror)
        model.data.flip_normals()
        model.data.update()
        tree.bake_leaf_normals(model.data, mirrored=True)
        model.select_set(True)
    root.select_set(True)
    bpy.context.view_layer.objects.active = root
    bpy.ops.export_scene.fbx(
        filepath=str(ROOT / "Assets/_Game/Resources/HarborArt/ShoreGrove.fbx"),
        use_selection=True, object_types={"EMPTY", "MESH"}, axis_forward="-Z", axis_up="Y",
        apply_scale_options="FBX_SCALE_ALL", colors_type="SRGB",
        prioritize_active_color=True, bake_anim=False,
    )


if __name__ == "__main__":
    build()
