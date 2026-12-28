using System;
using System.Collections.Generic;
using UnityEngine;

namespace SproutHarbor
{
    public sealed class HarborOrchard
    {
        // The FBX stores each bare crown and each fruit once. Compose the small set of
        // variants once per session so every tree draws and casts shadows with one mesh.
        sealed class Geometry
        {
            public readonly Mesh[] fruits = new Mesh[OrchardCatalog.FruitSockets];
            public readonly Vector3[] anchors = new Vector3[OrchardCatalog.FruitSockets];
            public readonly Bounds[] peel = new Bounds[OrchardCatalog.FruitSockets];
            public readonly Mesh[,] crowns = new Mesh[2, OrchardCatalog.FruitSockets+1];

            public Geometry()
            {
                var prefab = Resources.Load<GameObject>("HarborArt/OrchardCrown");
                if (!prefab) throw new InvalidOperationException("Missing HarborArt/OrchardCrown");
                var parts = new Dictionary<string, MeshFilter>(StringComparer.Ordinal);
                foreach (var filter in prefab.GetComponentsInChildren<MeshFilter>(true))
                    parts.Add(filter.name, filter);
                for (int slot = 0; slot < fruits.Length; slot++)
                {
                    var fruit = parts["Mandarin" + (slot + 1)];
                    anchors[slot] = StemTip(fruit);
                    peel[slot] = PeelBounds(fruit.sharedMesh);
                    var tip = anchors[slot];
                    fruits[slot] = WithAttachment(fruit.sharedMesh, new Vector4(tip.x, tip.y, tip.z, 1));
                }
                Compose(0, WithAttachment(parts["OriginalCrown"].sharedMesh, Vector4.zero));
                Compose(1, WithAttachment(parts["LayeredCrown"].sharedMesh, Vector4.zero));
            }

            static Vector3 StemTip(MeshFilter fruit)
            {
                // The pedicel's upper cap is the highest geometry on this fruit.
                // Imported meshes can be Z-up in FBX units, so compare their heights in Unity space.
                var vertices = fruit.sharedMesh.vertices;
                Vector3 heightAxis = fruit.transform.localToWorldMatrix.GetRow(1);
                Vector3 tip = vertices[0];
                foreach (var vertex in vertices)
                    if (Vector3.Dot(vertex - tip, heightAxis) > 0) tip = vertex;
                return tip;
            }

            static Bounds PeelBounds(Mesh source)
            {
                var vertices = source.vertices;
                var attributes = source.uv2;
                if (attributes.Length != vertices.Length) return source.bounds;
                var bounds = new Bounds();
                bool found = false;
                for (int i = 0; i < vertices.Length; i++)
                {
                    if (attributes[i].y < .5f) continue;
                    if (found) bounds.Encapsulate(vertices[i]);
                    else { bounds = new Bounds(vertices[i], Vector3.zero); found = true; }
                }
                return found ? bounds : source.bounds;
            }

            void Compose(int shape, Mesh bare)
            {
                crowns[shape, 0] = bare;
                for (int count = 1; count <= fruits.Length; count++)
                {
                    var parts = new CombineInstance[count + 1];
                    parts[0].mesh = bare;
                    for (int slot = 0; slot < count; slot++) parts[slot + 1].mesh = fruits[slot];
                    var mesh = new Mesh { name = bare.name + " (" + count + " fruit)" };
                    // Every part is authored around the same trunk origin.
                    mesh.CombineMeshes(parts, mergeSubMeshes: true, useMatrices: false);
                    mesh.UploadMeshData(true);
                    crowns[shape, count] = mesh;
                }
            }
        }

        sealed class Tree
        {
            public readonly MeshFilter filter;
            public readonly MeshRenderer renderer;
            public readonly Mesh[] groveCrowns;
            public int count;

            public Tree(Transform instance, Mesh[] groveCrowns)
            {
                filter = instance.GetComponentInChildren<MeshFilter>();
                renderer = filter.GetComponent<MeshRenderer>();
                this.groveCrowns = groveCrowns;
            }

            public void SetMesh(Mesh mesh)
            {
                filter.sharedMesh = mesh;
                // Wind displaces by at most 0.094 world metres. Cover every direction
                // as the harvest animation tips the tree, including imported FBX scale.
                var inverse = filter.transform.worldToLocalMatrix;
                Vector3 padding = new Vector3(((Vector3)inverse.GetRow(0)).magnitude,
                    ((Vector3)inverse.GetRow(1)).magnitude, ((Vector3)inverse.GetRow(2)).magnitude) * .10f;
                var bounds = mesh.bounds;
                bounds.extents += padding;
                renderer.localBounds = bounds;
            }
        }

        internal static Mesh WithAttachment(Mesh source, Vector4 tip)
        {
            var mesh = UnityEngine.Object.Instantiate(source);
            mesh.name = source.name;
            var uv = new List<Vector4>(mesh.vertexCount);
            for (int i = 0; i < mesh.vertexCount; i++) uv.Add(tip);
            mesh.SetUVs(2, uv);
            return mesh;
        }

        static readonly int WindClock = Shader.PropertyToID("_HarborCrownClock");
        static Geometry shared;
        readonly List<Tree> trees = new();
        readonly List<MeshRenderer> renderers = new();
        readonly Dictionary<string, Tree> harvestable = new(StringComparer.Ordinal);
        readonly Material[] looks;
        readonly Material grovePaint;
        internal GroveMode Grove { get; private set; } = GroveMode.Sprays;
        int shape;
        bool windEnabled;
        public int FruitSlots => shared.fruits.Length;
        public int Mode { get; private set; }
        public IReadOnlyList<MeshRenderer> Trees => renderers;
        internal const string ModePreference = "harbor.orchard";
        internal const int DefaultMode = 2;
        public static readonly string[] Labels = { "圆冠", "层叠叶冠", "手绘叶冠" };

        public HarborOrchard(Material paint,int? initialMode=null)
        {
            shared ??= new Geometry();
            grovePaint = HarborSceneLooks.MaterialFor("GroveTree", "", 0, paint);
            looks = new[] { paint, new Material(paint), new Material(paint) };
            looks[1].EnableKeyword("HARBOR_CROWN_SPEC");
            looks[2].EnableKeyword("HARBOR_CROWN_VIBE");
            SetMode(Mathf.Clamp(initialMode ?? PlayerPrefs.GetInt(ModePreference, DefaultMode), 0, 2));
        }

        internal void Add(Transform tree, string treeId, Mesh[] groveCrowns = null)
        {
            var entry = new Tree(tree, groveCrowns);
            if (treeId != null) harvestable.Add(treeId, entry);
            trees.Add(entry);
            renderers.Add(entry.renderer);
            SetCrown(entry, looks[Mode]);
        }

        public void SetFruitCount(string id, int count)
        {
            var tree = harvestable[id];
            if ((uint)count > shared.fruits.Length) throw new ArgumentOutOfRangeException(nameof(count));
            if (tree.count == count) return;
            tree.count = count;
            tree.SetMesh(shared.crowns[shape, count]);
        }

        public MeshRenderer RendererFor(string treeId) => harvestable[treeId].renderer;
        internal Mesh FruitMesh(int slot) => shared.fruits[slot];
        // Rest bounds center for camera framing, independent of the wind clock.
        public Vector3 FruitPosition(string treeId, int slot)
        {
            return harvestable[treeId].filter.transform.TransformPoint(FruitMesh(slot).bounds.center);
        }

        public Vector3 FruitAnchorPosition(string treeId, int slot) =>
            harvestable[treeId].filter.transform.TransformPoint(shared.anchors[slot]);

        // Samples the same world-space displacement as CrownMotion.hlsl at an explicit wind time.
        public Vector3 FruitPosition(string treeId, int slot, float windSeconds) =>
            FruitPosition(treeId, slot) + FruitWindOffset(harvestable[treeId].filter.transform, slot, windSeconds);

        internal (Vector3 center, float diameter) FruitDeparture(string treeId, int slot)
        {
            var pose = harvestable[treeId].filter.transform;
            var peel = shared.peel[slot];
            float clock = Shader.GetGlobalFloat(WindClock);
            Vector3 center = pose.TransformPoint(peel.center) + FruitWindOffset(pose, slot, clock > 0f ? clock : Time.time);
            var size = Vector3.Scale(peel.size, pose.lossyScale);
            return (center, Mathf.Max(Mathf.Abs(size.x), Mathf.Abs(size.y), Mathf.Abs(size.z)));
        }

        Vector3 FruitWindOffset(Transform pose, int slot, float windSeconds)
        {
            if (!windEnabled) return Vector3.zero;
            Vector3 anchor = pose.TransformPoint(shared.anchors[slot]);
            float height = anchor.y - pose.position.y;
            float weight = Mathf.SmoothStep(0, 1, Mathf.InverseLerp(.9f, 2.75f, height));
            float gust = Mathf.Sin(windSeconds * 1.28f + anchor.x * .39f + anchor.z * .21f)
                + .28f * Mathf.Sin(windSeconds * 2.43f + height * 1.23f + anchor.z * .59f);
            float flex = weight * gust * .066f;
            return new Vector3(flex, -.10f * Mathf.Abs(flex), flex * .47f);
        }

        internal void SetGroveMode(GroveMode mode)
        {
            if (Grove == mode) return;
            Grove = mode;
            foreach (var tree in trees)
                if (tree.groveCrowns != null) SetCrown(tree, looks[Mode]);
        }

        void SetCrown(Tree tree, Material orchardPaint)
        {
            tree.SetMesh(CrownFor(tree));
            bool authoredLeaves = Grove == GroveMode.Sprays && shape != 0 && tree.groveCrowns != null;
            tree.renderer.sharedMaterial = authoredLeaves ? grovePaint : orchardPaint;
        }

        Mesh CrownFor(Tree tree)
        {
            var grove = shape == 0 ? null : tree.groveCrowns?[(int)Grove];
            if (grove) return grove;
            return shared.crowns[shape, tree.count];
        }

        internal void SetGeometryOnlyForStudy() => Apply(1, looks[0]);

        public void SetMode(int mode)
        {
            if ((uint)mode >= looks.Length) throw new ArgumentOutOfRangeException(nameof(mode));
            Mode = mode;
            Apply(mode == 0 ? 0 : 1, looks[mode]);
        }

        void Apply(int crown, Material look)
        {
            shape = crown;
            windEnabled = look.IsKeywordEnabled("HARBOR_CROWN_SPEC") || look.IsKeywordEnabled("HARBOR_CROWN_VIBE");
            foreach (var tree in trees) SetCrown(tree, look);
        }
    }
}
