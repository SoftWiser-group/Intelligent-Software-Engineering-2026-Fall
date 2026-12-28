using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace SproutHarbor
{
    internal static class VibeGroundContact
    {
        internal static IHarborGroundVariant Build(Transform parent, Renderer meadow, IReadOnlyList<HarborGroundStamp> stamps)
        {
            if (parent == null) throw new ArgumentNullException(nameof(parent));
            if (meadow == null) throw new ArgumentNullException(nameof(meadow));

            var vertices = new List<Vector3>();
            var uv = new List<Vector2>();
            var data = new List<Vector4>();
            var triangles = new List<int>();
            float groundY = meadow.bounds.max.y + .018f;
            if (stamps != null)
            {
                foreach (var stamp in stamps)
                {
                    float hx = Mathf.Max(.04f, stamp.HalfSize.x);
                    float hz = Mathf.Max(.04f, stamp.HalfSize.y);
                    float feather = Mathf.Clamp(stamp.Feather, .015f, Mathf.Min(hx, hz));
                    float angle = stamp.Yaw * Mathf.Deg2Rad;
                    Vector2 axisX = new Vector2(Mathf.Cos(angle), -Mathf.Sin(angle));
                    Vector2 axisZ = new Vector2(Mathf.Sin(angle), Mathf.Cos(angle));
                    int start = vertices.Count;
                    AddVertex(-1, -1); AddVertex(-1, 1); AddVertex(1, 1); AddVertex(1, -1);
                    triangles.Add(start); triangles.Add(start + 1); triangles.Add(start + 2);
                    triangles.Add(start); triangles.Add(start + 2); triangles.Add(start + 3);

                    void AddVertex(float sx, float sz)
                    {
                        float ex = hx + feather, ez = hz + feather;
                        Vector2 world = stamp.Center + axisX * (sx * ex) + axisZ * (sz * ez);
                        vertices.Add(parent.InverseTransformPoint(new Vector3(world.x, groundY, world.y)));
                        uv.Add(new Vector2(sx, sz));
                        float featherRatio = feather / Mathf.Max(hx, hz);
                        data.Add(new Vector4(hx / ex, hz / ez, stamp.RoundedBox ? -featherRatio : featherRatio,
                            Mathf.Clamp01(stamp.Strength)));
                    }
                }
            }

            var mesh = new Mesh { name = "Vibe ground contact" };
            mesh.SetVertices(vertices);
            mesh.SetUVs(0, uv);
            mesh.SetUVs(1, data);
            mesh.SetTriangles(triangles, 0);
            mesh.RecalculateBounds();
            var shader = Resources.Load<Shader>("VibeGroundContact");
            if (shader == null) { UnityEngine.Object.Destroy(mesh); throw new InvalidOperationException("Missing VibeGroundContact shader resource."); }
            var material = new Material(shader) { name = "Vibe ground contact material" };
            var go = new GameObject("Vibe ground contact", typeof(MeshFilter), typeof(MeshRenderer));
            go.transform.SetParent(parent, false);
            go.GetComponent<MeshFilter>().sharedMesh = mesh;
            var renderer = go.GetComponent<MeshRenderer>();
            renderer.sharedMaterial = material;
            renderer.shadowCastingMode = ShadowCastingMode.Off;
            renderer.receiveShadows = false;
            return new Variant(go, mesh, material);
        }

        sealed class Variant : IHarborGroundVariant
        {
            readonly GameObject root;
            readonly Mesh mesh;
            readonly Material material;
            bool disposed;
            internal Variant(GameObject root, Mesh mesh, Material material) { this.root = root; this.mesh = mesh; this.material = material; }
            public void SetEnabled(bool enabled) { if (!disposed && root != null) root.SetActive(enabled); }
            public void Dispose()
            {
                if (disposed) return;
                disposed = true;
                if (root != null) UnityEngine.Object.Destroy(root);
                if (mesh != null) UnityEngine.Object.Destroy(mesh);
                if (material != null) UnityEngine.Object.Destroy(material);
            }
        }
    }
}
