using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace SproutHarbor
{
    internal sealed class CanPourView : IDisposable
    {
        const float Start = .17f, Impact = .53f;
        const int Beads = 7;
        const float EmissionStep = .049f, DashSpan = .088f;
        const float Flight = Impact - Start;
        const float End = Impact + (Beads - 1) * EmissionStep + DashSpan * Flight;
        readonly Camera camera;
        readonly Transform node;
        readonly MeshRenderer renderer;
        readonly Mesh mesh;
        readonly List<Vector3> vertices = new(3 * Beads * 6);
        readonly List<Vector3> normals = new(3 * Beads * 6);
        readonly List<Color32> colors = new(3 * Beads * 6);
        readonly List<int> indices = new(3 * Beads * 12);

        public CanPourView(HarborWorld world, Transform parent)
        {
            camera = world.View;
            var stream = new GameObject("Watering can stream", typeof(MeshFilter), typeof(MeshRenderer));
            node = stream.transform;
            node.SetParent(parent, false);
            mesh = new Mesh { name = "Water from the rose" };
            mesh.MarkDynamic();
            stream.GetComponent<MeshFilter>().sharedMesh = mesh;
            renderer = stream.GetComponent<MeshRenderer>();
            renderer.sharedMaterial = world.Tint("ffffff");
            renderer.shadowCastingMode = ShadowCastingMode.Off;
            renderer.receiveShadows = false;
            renderer.lightProbeUsage = LightProbeUsage.Off;
            renderer.reflectionProbeUsage = ReflectionProbeUsage.Off;
            renderer.enabled = false;
        }

        public void Show(Vector3 spout, int cells, float normalizedAction)
        {
            if (cells == 0 || normalizedAction <= Start || normalizedAction >= End)
            {
                if (renderer.enabled) renderer.enabled = false;
                return;
            }
            vertices.Clear();
            normals.Clear();
            colors.Clear();
            indices.Clear();
            var local = node.worldToLocalMatrix;
            var normal = node.InverseTransformDirection(Vector3.up);
            var view = camera.transform.forward;
            for (int cell = 0; cell < FarmState.Side * FarmState.Side; cell++)
            {
                if ((cells & (1 << cell)) == 0) continue;
                var landing = HarborWorld.Center(cell) + Vector3.up * .14f;
                var horizontal = Vector3.ProjectOnPlane(landing - spout, Vector3.up);
                var across = Vector3.Cross(Vector3.up, horizontal).normalized;
                float rise = .13f + horizontal.magnitude * .18f;
                for (int bead = 0; bead < Beads; bead++)
                {
                    float head = (normalizedAction - Start - bead * EmissionStep) / Flight;
                    if (head <= 0f || head >= 1f + DashSpan) continue;
                    float spread = ((bead + 1) % 3 - 1) * .047f;
                    var end = landing + across * spread;
                    var lead = Arc(spout, end, rise, Mathf.Min(head, 1f));
                    var tail = Arc(spout, end, rise, Mathf.Max(head - DashSpan, 0f));
                    var along = lead - tail;
                    if (along.sqrMagnitude < .00003f) continue;
                    var side = Vector3.Cross(view, along).normalized;
                    if (side.sqrMagnitude < .1f) side = camera.transform.right;
                    float radius = Mathf.Min(bead % 3 == 0 ? .025f : .018f, along.magnitude * .32f);
                    AddDrop(local, normal, tail, along, side * radius);
                }
            }
            renderer.enabled = vertices.Count > 0;
            if (!renderer.enabled) return;
            mesh.Clear();
            mesh.SetVertices(vertices);
            mesh.SetNormals(normals);
            mesh.SetColors(colors);
            mesh.SetTriangles(indices, 0);
        }

        static Vector3 Arc(Vector3 from, Vector3 to, float rise, float t) =>
            Vector3.LerpUnclamped(from, to, t) + Vector3.up * (4f * rise * t * (1f - t));

        void AddDrop(Matrix4x4 local, Vector3 normal, Vector3 tail, Vector3 along, Vector3 side)
        {
            int first = vertices.Count;
            var middle = tail + along * .34f;
            var head = tail + along * .78f;
            var light = new Color32(220, 248, 249, 255);
            var blue = new Color32(103, 186, 217, 255);
            vertices.Add(local.MultiplyPoint3x4(tail));
            vertices.Add(local.MultiplyPoint3x4(middle + side * .65f));
            vertices.Add(local.MultiplyPoint3x4(head + side));
            vertices.Add(local.MultiplyPoint3x4(tail + along));
            vertices.Add(local.MultiplyPoint3x4(head - side));
            vertices.Add(local.MultiplyPoint3x4(middle - side * .65f));
            colors.Add(blue); colors.Add(light); colors.Add(light);
            colors.Add(light); colors.Add(blue); colors.Add(blue);
            for (int i = 0; i < 6; i++) normals.Add(normal);
            for (int i = 1; i < 5; i++)
            {
                indices.Add(first);
                indices.Add(first + i);
                indices.Add(first + i + 1);
            }
        }

        public void Dispose()
        {
            if (mesh) UnityEngine.Object.Destroy(mesh);
            if (node) UnityEngine.Object.Destroy(node.gameObject);
        }
    }
}
