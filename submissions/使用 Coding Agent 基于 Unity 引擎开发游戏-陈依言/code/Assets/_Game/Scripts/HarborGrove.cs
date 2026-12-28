using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace SproutHarbor
{
    internal enum GroveMode { Original, Vibe, Spec, Sprays }

    // Each species shares its authored meshes across all of its placements.
    internal sealed class HarborGrove
    {
        [Serializable]
        sealed class Layout
        {
            public Placement[] trees;
        }

        [Serializable]
        internal sealed class Placement
        {
            public string species;
            public float x, z, size, yaw;
        }

        static HarborGrove shared;
        internal static HarborGrove Shared => shared ??= new HarborGrove();

        readonly Dictionary<string, Mesh[]> parts = new(StringComparer.Ordinal);
        internal IReadOnlyList<Placement> Trees { get; }

        HarborGrove()
        {
            var layout = Resources.Load<TextAsset>("ShoreGrove");
            var prefab = Resources.Load<GameObject>("HarborArt/ShoreGrove");
            if (!layout || !prefab) throw new InvalidOperationException("Missing ShoreGrove layout or model");
            Trees = JsonUtility.FromJson<Layout>(layout.text).trees;
            var meshes = prefab.GetComponentsInChildren<MeshFilter>()
                .ToDictionary(filter => filter.name, filter => filter.sharedMesh, StringComparer.Ordinal);
            var modes = Enum.GetValues(typeof(GroveMode)).Cast<GroveMode>().ToArray();
            foreach (var placement in Trees)
            {
                if (parts.ContainsKey(placement.species)) continue;
                var variants = new Mesh[modes.Length];
                foreach (var mode in modes)
                {
                    if (mode == GroveMode.Original) continue;
                    var name = mode.ToString() + placement.species;
                    if (!meshes.TryGetValue(name, out var source))
                        throw new InvalidOperationException("Missing grove model " + name);
                    // Keep the fruit stream explicit for the shared cutaway pass.
                    var crown = HarborOrchard.WithAttachment(source, Vector4.zero);
                    crown.UploadMeshData(true);
                    variants[(int)mode] = crown;
                }
                parts.Add(placement.species, variants);
            }
        }

        internal Mesh[] Crowns(string species) => parts[species];
    }
}
