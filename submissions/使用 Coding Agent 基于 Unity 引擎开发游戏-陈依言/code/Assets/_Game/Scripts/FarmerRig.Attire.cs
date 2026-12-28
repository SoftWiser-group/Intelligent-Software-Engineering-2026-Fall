using System;
using System.Collections.Generic;
using UnityEngine;

namespace SproutHarbor
{
    internal sealed partial class FarmerRig
    {
        readonly struct AttirePart
        {
            internal readonly MeshFilter Filter;
            internal readonly MeshRenderer Renderer;
            internal readonly Mesh Mesh;
            internal readonly Material Material;

            internal AttirePart(MeshFilter filter, MeshRenderer renderer, Mesh mesh, Material material)
            {
                Filter = filter;
                Renderer = renderer;
                Mesh = mesh;
                Material = material;
            }

            internal void Apply()
            {
                Filter.sharedMesh = Mesh;
                if (Renderer.sharedMaterial != Material) Renderer.sharedMaterial = Material;
            }
        }

        readonly Dictionary<string, AttirePart[]> attire = new(StringComparer.Ordinal);
        readonly Dictionary<string, AttirePart> baseAttire = new(StringComparer.Ordinal);
        string activeAttire;

        void BindAttire()
        {
            foreach (var filter in visual.GetComponentsInChildren<MeshFilter>(true))
            {
                if (filter.TryGetComponent<MeshRenderer>(out var renderer))
                    baseAttire.Add(filter.name, new AttirePart(filter, renderer, filter.sharedMesh, renderer.sharedMaterial));
            }
            world.RainChanged += ApplyAttire;
            RefreshAttire();
        }

        internal void RefreshAttire() => ApplyAttire(world.RainVisible);

        void ApplyAttire(bool raining)
        {
            var selected = FarmerOutfitCatalog.Current.Resolve(game.State.OutfitSelection, raining);
            if (activeAttire == selected.id) return;

            // Resolve the whole set before touching any of the live rig's renderer bindings.
            if (!attire.TryGetValue(selected.id, out var replacements))
                attire.Add(selected.id, replacements = LoadAttire(selected));

            if (activeAttire != null)
            {
                foreach (var replaced in attire[activeAttire])
                    baseAttire[replaced.Filter.name].Apply();
            }

            foreach (var replacement in replacements) replacement.Apply();
            activeAttire = selected.id;
        }

        AttirePart[] LoadAttire(FarmerOutfit outfit)
        {
            var parts = new List<AttirePart>();
            if (!string.IsNullOrEmpty(outfit.model))
            {
                foreach (var source in OutfitMeshes(outfit.model))
                {
                    var part = ReplacePart(source, source.name, outfit.model);
                    if (parts.Exists(entry => entry.Filter == part.Filter))
                        throw new InvalidOperationException("Repeated outfit mesh " + source.name);
                    parts.Add(part);
                }
            }

            if (!string.IsNullOrEmpty(outfit.head))
            {
                var head = OutfitMeshes(outfit.head);
                var part = ReplacePart(head[0], "FarmerHead", null);
                if (head.Length != 1 || parts.Exists(entry => entry.Filter == part.Filter))
                    throw new InvalidOperationException("The separate outfit head must replace a single farmer mesh");
                parts.Add(part);
            }
            return parts.ToArray();
        }

        static MeshFilter[] OutfitMeshes(string name)
        {
            var root = Resources.Load<GameObject>("HarborArt/" + name);
            var filters = root ? root.GetComponentsInChildren<MeshFilter>(true) : null;
            if (filters == null || filters.Length == 0)
                throw new InvalidOperationException("Missing outfit meshes for " + name);
            return filters;
        }

        AttirePart ReplacePart(MeshFilter source, string slot, string model)
        {
            if (!baseAttire.TryGetValue(slot, out var original) || !source.sharedMesh ||
                !original.Mesh || original.Mesh.subMeshCount != source.sharedMesh.subMeshCount)
                throw new InvalidOperationException("Outfit mesh does not fit the farmer rig slot " + slot);

            Material material = model == null ? original.Material :
                HarborSceneLooks.MaterialFor(model, slot, 0, original.Material);
            return new AttirePart(original.Filter, original.Renderer, source.sharedMesh, material);
        }
    }
}
