using System;
using UnityEngine;
using UnityEngine.Rendering;

namespace SproutHarbor
{
    internal sealed class HarborAquarium
    {
        const float CellWidth = 1.057f;
        const float CaseHeight = 1.227f;
        const int Columns = 3;

        readonly struct Cell
        {
            internal readonly string Species;
            internal readonly Transform Fish;
            internal Cell(string species, Transform fish) { Species = species; Fish = fish; }
        }

        readonly Transform cabinet;
        readonly Cell[] cells;
        readonly float halfWidth, height;
        static Mesh glass;

        internal Vector3 Position => cabinet.position;
        internal Vector3 ViewCenter => cabinet.position + Vector3.up * (height * .57f);
        internal Vector3 Access => cabinet.position + Vector3.back * 1.03f;
        internal float HalfWidth => halfWidth;

        internal HarborAquarium(HarborWorld world, Transform parent)
        {
            cabinet = new GameObject("River fish exhibit").transform;
            cabinet.SetParent(parent, false);
            cabinet.localPosition = new Vector3(4.98f, .018f, -2.40f);
            var species = FishingCatalog.Current.species;
            cells = new Cell[species.Length];
            int columns = Mathf.Min(species.Length, Columns);
            halfWidth = .51f + (columns - 1) * CellWidth * .5f;
            height = ((species.Length + Columns - 1) / Columns) * CaseHeight;
            var material = Resources.Load<Material>("HarborArt/AquariumGlass");
            if (!material) throw new InvalidOperationException("Missing aquarium glass material");
            if (!glass) glass = MakeGlass();
            for (int i = 0; i < species.Length; i++)
            {
                var point = new Vector3((i % Columns - (columns - 1) * .5f) * CellWidth,
                    i / Columns * CaseHeight, 0);
                var tank = world.Model("RiverAquarium", point, parent: cabinet);
                var collider = tank.gameObject.AddComponent<BoxCollider>();
                collider.center = new Vector3(0, .61f, 0);
                collider.size = new Vector3(1.017f, 1.22f, .77f);
                var pane = new GameObject("Glass and water", typeof(MeshFilter), typeof(MeshRenderer));
                pane.transform.SetParent(tank, false);
                pane.GetComponent<MeshFilter>().sharedMesh = glass;
                var renderer = pane.GetComponent<MeshRenderer>();
                renderer.sharedMaterial = material;
                renderer.shadowCastingMode = ShadowCastingMode.Off;
                renderer.receiveShadows = false;
                var fish = world.Model(species[i].produceModel, new Vector3(0, .79f, 0), .60f, 90f, tank);
                fish.gameObject.SetActive(false);
                cells[i] = new Cell(species[i].id, fish);
            }
        }

        internal bool CanReach(Vector3 player)
        {
            var spot = cabinet.InverseTransformPoint(player);
            return spot.z >= -1.48f && spot.z <= -.36f && Mathf.Abs(spot.x) <= halfWidth + .31f;
        }

        internal void Refresh(FarmState farm)
        {
            foreach (var cell in cells)
            {
                bool shown = farm.ShowsFish(cell.Species);
                if (cell.Fish.gameObject.activeSelf != shown) cell.Fish.gameObject.SetActive(shown);
            }
        }

        internal Transform VisibleFish(string id)
        {
            foreach (var cell in cells)
                if (cell.Species == id && cell.Fish.gameObject.activeSelf) return cell.Fish;
            return null;
        }

        internal void Tick(float time)
        {
            for (int i = 0; i < cells.Length; i++)
            {
                var fish = cells[i].Fish;
                if (!fish.gameObject.activeSelf) continue;
                float u = time * (.64f + .065f * (i % Columns)) + i * 2.18f;
                float s = Mathf.Sin(u), c = Mathf.Cos(u);
                var position = new Vector3(.154f * c, .792f + .074f * Mathf.Sin(u * 1.53f), .032f * s);
                var forward = new Vector3(-.154f * s, 0, .032f * c);
                var turn = Quaternion.LookRotation(forward)
                    * Quaternion.Euler(2f * c, Mathf.Sin(u * 9.2f) * 8f, s * 6f);
                fish.SetLocalPositionAndRotation(position, turn);
            }
        }

        static Mesh MakeGlass()
        {
            const float x = .474f, z = .342f, bottom = .510f, surface = 1.129f, top = 1.173f;
            var vertices = new[]
            {
                new Vector3(-x,bottom,-z), new(-x,top,-z), new(x,top,-z), new(x,bottom,-z),
                new(-x,bottom,z), new(-x,top,z), new(-x,top,-z), new(-x,bottom,-z),
                new(x,bottom,-z), new(x,top,-z), new(x,top,z), new(x,bottom,z),
                new(-x,surface,-z), new(-x,surface,z), new(x,surface,z), new(x,surface,-z)
            };
            var indices = new int[24];
            var uv = new System.Collections.Generic.List<Vector3>(vertices.Length);
            for (int i = 0; i < 4; i++)
            {
                int v = i * 4, t = i * 6;
                indices[t] = v; indices[t + 1] = v + 1; indices[t + 2] = v + 2;
                indices[t + 3] = v; indices[t + 4] = v + 2; indices[t + 5] = v + 3;
                float water = i == 3 ? 1f : 0f;
                uv.Add(new(0,0,water)); uv.Add(new(0,1,water));
                uv.Add(new(1,1,water)); uv.Add(new(1,0,water));
            }
            var mesh = new Mesh { name = "River aquarium glazing", vertices = vertices, triangles = indices };
            mesh.SetUVs(0, uv);
            mesh.RecalculateNormals();
            mesh.RecalculateBounds();
            mesh.UploadMeshData(true);
            return mesh;
        }
    }
}
