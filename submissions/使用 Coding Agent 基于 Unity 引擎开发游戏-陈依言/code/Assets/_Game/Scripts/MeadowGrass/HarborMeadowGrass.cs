using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace SproutHarbor
{
    internal enum MeadowGrassMode { Off, Vibe, Spec, Layered }

    internal sealed class HarborMeadowGrass : IDisposable
    {
        [Serializable]
        sealed class Catalog
        {
            public int seed;
            public Group[] groups;
            public LeafStyle[] styles;
        }

        [Serializable]
        sealed class Group
        {
            public string name;
            public Patch[] patches, borderingPatches;
        }

        [Serializable]
        sealed class Patch
        {
            public float x, z, radiusX, radiusZ, height, yaw;
            public int tufts;
            public string style;
        }

        [Serializable]
        sealed class LeafStyle
        {
            public string id, root, tip;
            public float width, lean, flex;
            public int minLeaves, maxLeaves;
            [NonSerialized] public Color32 Root, Tip;
        }

        sealed class Batch
        {
            internal MeshFilter Filter;
            internal MeshRenderer Renderer;
            internal Group Group;
            internal Blade[] Blades;
            internal int DetailSeed;
            internal readonly Mesh[] Meshes = new Mesh[(int)MeadowGrassMode.Layered + 1];
        }

        readonly struct Blade
        {
            internal readonly Vector3 Root, Forward, Across;
            internal readonly float Height, HalfWidth, Lean, Curl, Phase, Flex;
            internal readonly Color32 Bottom, Top;

            internal Blade(Vector3 root, float angle, float height, float halfWidth, float lean, float curl,
                           float phase, float flex, Color32 bottom, Color32 top)
            {
                Root = root;
                Forward = new Vector3(Mathf.Cos(angle), 0, Mathf.Sin(angle));
                Across = Vector3.Cross(Vector3.up, Forward);
                Height = height;
                HalfWidth = halfWidth;
                Lean = lean;
                Curl = curl;
                Phase = phase;
                Flex = flex;
                Bottom = bottom;
                Top = top;
            }
        }

        static readonly float[] Stations = { 0f, .25f, .54f, .79f, 1f };
        static readonly Color32[] BaseColors =
        {
            new(73, 104, 56, 248), new(84, 113, 60, 247),
            new(80, 110, 64, 249), new(89, 123, 58, 245)
        };
        static readonly Color32[] TipColors =
        {
            new(160, 181, 93, 125), new(173, 181, 96, 117),
            new(149, 177, 107, 122), new(171, 192, 101, 120)
        };
        const float GoldenAngle = 2.3999632f;
        const float RootHeight = .004f;
        const float WindMargin = .24f;
        const int VerticesPerBlade = 13;
        const int TrianglesPerBlade = 14;
        readonly Batch[] batches;
        readonly Dictionary<string, LeafStyle> styles = new(StringComparer.Ordinal);

        internal MeadowGrassMode Mode { get; private set; }
        internal int BladeCount { get; }
        internal int BatchCount { get; }
        internal int VertexCount => BladeCount * VerticesPerBlade;
        internal int TriangleCount => BladeCount * TrianglesPerBlade;
        internal int VisibleBatches { get; private set; }
        internal int VisibleTriangles { get; private set; }

        internal HarborMeadowGrass(Transform parent, Material fallback)
        {
            var asset = Resources.Load<TextAsset>("MeadowGrass");
            if (!asset) throw new InvalidOperationException("Missing MeadowGrass.json");
            var spec = JsonUtility.FromJson<Catalog>(asset.text);
            foreach (var style in spec.styles)
            {
                if (!ColorUtility.TryParseHtmlString("#" + style.root, out var root) ||
                    !ColorUtility.TryParseHtmlString("#" + style.tip, out var tip) ||
                    style.minLeaves < 1 || style.maxLeaves < style.minLeaves ||
                    style.width <= 0 || style.lean <= 0 || style.flex <= 0)
                    throw new InvalidOperationException("Invalid meadow leaf style " + style.id);
                style.Root = root;
                style.Tip = tip;
                styles.Add(style.id, style);
            }
            var material = HarborSceneLooks.MaterialFor("MeadowGrass", "", 0, fallback);
            var random = new System.Random(spec.seed);
            batches = new Batch[spec.groups.Length];
            int blades = 0;
            for (int i = 0; i < batches.Length; i++)
            {
                var group = spec.groups[i];
                var first = group.patches.Length > 0 ? group.patches[0] : group.borderingPatches[0];
                var origin = new Vector3(first.x, 0, first.z);
                var node = new GameObject(group.name, typeof(MeshFilter), typeof(MeshRenderer));
                node.transform.SetParent(parent, false);
                // Batch pivots keep the phase continuous locally and offset it between regions.
                node.transform.localPosition = origin;
                var filter = node.GetComponent<MeshFilter>();
                var renderer = node.GetComponent<MeshRenderer>();
                renderer.sharedMaterial = material;
                renderer.shadowCastingMode = ShadowCastingMode.On;
                renderer.enabled = false;
                var instances = new List<Blade>();
                Scatter(instances, group.patches, origin, random);
                batches[i] = new Batch
                {
                    Filter = filter, Renderer = renderer, Group = group, Blades = instances.ToArray(),
                    DetailSeed = unchecked(spec.seed * 31 + i * 733)
                };
                if (instances.Count > 0) BatchCount++;
                blades += instances.Count;
            }
            BladeCount = blades;
        }

        void Scatter(List<Blade> result, Patch[] patches, Vector3 origin, System.Random random)
        {
            foreach (var patch in patches)
            {
                LeafStyle style = string.IsNullOrEmpty(patch.style) ? null : styles[patch.style];
                float rotation = Range(random, 0, 2 * Mathf.PI);
                float yaw = patch.yaw * Mathf.Deg2Rad;
                float cosine = Mathf.Cos(yaw), sine = Mathf.Sin(yaw);
                for (int i = 0; i < patch.tufts; i++)
                {
                    float radius = Mathf.Sqrt((i + .45f) / patch.tufts);
                    float turn = rotation + i * GoldenAngle + Range(random, -.25f, .25f);
                    float u = Mathf.Cos(turn) * patch.radiusX * radius;
                    float v = Mathf.Sin(turn) * patch.radiusZ * radius;
                    var tuft = new Vector3(patch.x + u * cosine - v * sine, RootHeight,
                        patch.z + u * sine + v * cosine) - origin;
                    float facing = Range(random, 0, 2 * Mathf.PI);
                    // Shorter, sparser edge shoots break up the elliptical planting footprint.
                    float edge = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(.45f, 1f, radius));
                    float scale = Range(random, .78f, 1.19f) * Mathf.Lerp(1.10f, .59f, edge);
                    int palette = random.Next(TipColors.Length);
                    int count = style == null ? random.Next(4, 7) : random.Next(style.minLeaves, style.maxLeaves + 1);
                    if (edge > .65f && count > 1) count--;
                    var bottom = style?.Root ?? BaseColors[palette];
                    var top = style?.Tip ?? TipColors[palette];
                    for (int blade = 0; blade < count; blade++)
                    {
                        float direction = facing + GoldenAngle * blade + Range(random, -.39f, .39f);
                        float spread = Range(random, .012f, .061f);
                        Vector3 root = tuft + new Vector3(Mathf.Cos(direction) * spread, 0, Mathf.Sin(direction) * spread);
                        float height = Mathf.Max(.07f, patch.height * scale * Range(random, .65f, 1.29f));
                        float width = Mathf.Clamp(height * Range(random, .082f, .137f) * (style?.width ?? 1f),
                            .009f, style == null ? .034f : .088f);
                        float lean = height * Range(random, .28f, .57f) * (style?.lean ?? 1f);
                        float curl = height * Range(random, -.16f, .24f);
                        result.Add(new Blade(root, direction, height, width, lean, curl,
                            Range(random, 0, 1), Range(random, .34f, .70f) * (style?.flex ?? 1f), bottom, top));
                    }
                }
            }
        }

        static float Range(System.Random random, float lo, float hi) =>
            Mathf.Lerp(lo, hi, (float)random.NextDouble());

        internal void Select(MeadowGrassMode mode)
        {
            if (Mode == mode) return;
            int visibleBatches = 0, visibleTriangles = 0;
            foreach (var batch in batches)
            {
                int index = (int)mode;
                if (mode != MeadowGrassMode.Off && !batch.Meshes[index])
                {
                    var blades = new List<Blade>(batch.Blades);
                    var patches = batch.Group.borderingPatches;
                    if (mode == MeadowGrassMode.Layered && patches?.Length > 0)
                        Scatter(blades, patches, batch.Filter.transform.localPosition, new System.Random(batch.DetailSeed));
                    if (blades.Count > 0) batch.Meshes[index] = BuildMesh(blades, mode);
                }

                var mesh = batch.Meshes[index];
                batch.Filter.sharedMesh = mesh;
                batch.Renderer.enabled = mesh;
                if (!mesh) continue;
                visibleBatches++;
                visibleTriangles += (int)mesh.GetIndexCount(0) / 3;
            }
            VisibleBatches = visibleBatches;
            VisibleTriangles = visibleTriangles;
            Mode = mode;
        }

        static Mesh BuildMesh(List<Blade> blades, MeadowGrassMode mode)
        {
            var vertices = new List<Vector3>(blades.Count * VerticesPerBlade);
            var normals = new List<Vector3>(vertices.Capacity);
            var colors = new List<Color32>(vertices.Capacity);
            var wind = new List<Vector2>(vertices.Capacity);
            var triangles = new List<int>(blades.Count * TrianglesPerBlade * 3);
            Func<float, float, float, float, float, Vector4> sample =
                mode == MeadowGrassMode.Vibe ? MeadowBladeVibe.Sample : MeadowBladeSpec.Sample;
            var centers = new Vector3[Stations.Length];
            var widths = new float[Stations.Length];

            foreach (var blade in blades)
            {
                int start = vertices.Count;
                for (int row = 0; row < Stations.Length; row++)
                {
                    var p = sample(Stations[row], blade.Height, blade.HalfWidth, blade.Lean, blade.Curl);
                    centers[row] = blade.Root + blade.Across * p.x + Vector3.up * p.y + blade.Forward * p.z;
                    widths[row] = p.w;
                }
                for (int row = 0; row < Stations.Length; row++)
                {
                    float t = Stations[row];
                    bool tip = row == Stations.Length - 1;
                    Vector3 tangent = centers[Mathf.Min(row + 1, Stations.Length - 1)] - centers[Mathf.Max(0, row - 1)];
                    Vector3 ribbonNormal = Vector3.Cross(blade.Across, tangent).normalized;
                    Color32 pigment = Color32.Lerp(blade.Bottom, blade.Top, Mathf.Pow(t, .81f));
                    float width = widths[row];
                    // The center of the ribbon rises into a soft fold, visible from either side.
                    for (int column = tip ? 0 : -1; column <= (tip ? 0 : 1); column++)
                    {
                        Vector3 vertex = centers[row] + blade.Across * (column * width);
                        if (column != 0) vertex -= blade.Forward * (.33f * width);
                        vertices.Add(vertex);
                        normals.Add((Vector3.up * .77f + ribbonNormal * .41f + blade.Across * (column * .25f)).normalized);
                        colors.Add(pigment);
                        wind.Add(new Vector2(blade.Phase, t * blade.Flex));
                    }
                    if (row == 0) continue;
                    int previous = start + (row - 1) * 3;
                    int current = start + row * 3;
                    for (int column = 0; column < 2; column++)
                    {
                        triangles.Add(previous + column);
                        triangles.Add(previous + column + 1);
                        triangles.Add(tip ? current : current + column + 1);
                        if (tip) continue;
                        triangles.Add(previous + column);
                        triangles.Add(current + column + 1);
                        triangles.Add(current + column);
                    }
                }
            }

            var mesh = new Mesh { name = "Meadow grass " + mode };
            if (vertices.Count > ushort.MaxValue) mesh.indexFormat = IndexFormat.UInt32;
            mesh.SetVertices(vertices);
            mesh.SetNormals(normals);
            mesh.SetColors(colors);
            mesh.SetUVs(0, wind);
            mesh.SetTriangles(triangles, 0);
            var bounds = mesh.bounds;
            bounds.Expand(WindMargin);
            mesh.bounds = bounds;
            mesh.UploadMeshData(true);
            return mesh;
        }

        internal void SetPreviewLayer(int layer)
        {
            foreach (var batch in batches) batch.Renderer.gameObject.layer = layer;
        }

        public void Dispose()
        {
            foreach (var batch in batches)
                foreach (var mesh in batch.Meshes)
                    if (mesh) UnityEngine.Object.Destroy(mesh);
        }
    }
}
