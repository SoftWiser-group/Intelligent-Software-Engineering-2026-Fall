using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Experimental.Rendering;

namespace SproutHarbor
{
    internal enum RiverMistMode { Off, Vibe, Spec }

    internal sealed class HarborRiverMist : IDisposable
    {
        [Serializable]
        sealed class Catalog
        {
            public Region[] regions;
            public float clearExtinction, rainExtinction, maximumOpacity, sunlight, anisotropy;
            public Vector3 ambient;
        }

        [Serializable]
        sealed class Region
        {
            public Vector3 min, max;
            public float feather, heightFalloff, strength;
        }

        const int Capacity = 3;
        static readonly Dictionary<Camera, HarborRiverMist> Cameras = new();
        readonly Camera view;

        internal readonly Vector4[] Minimum = new Vector4[Capacity];
        internal readonly Vector4[] Maximum = new Vector4[Capacity];
        internal readonly Vector4[] Shape = new Vector4[Capacity];
        internal readonly Vector4 Air, Lighting;
        internal readonly int Count;

        internal RiverMistMode Mode { get; set; }
        internal bool FullResolutionReference { get; set; }
        internal bool IgnoreSunShadows { get; set; }
        internal Vector2Int LastGrid { get; set; }

        internal bool IntegratesAtQuarterSize => Mode == RiverMistMode.Spec && !FullResolutionReference &&
            SystemInfo.IsFormatSupported(GraphicsFormat.R16G16B16A16_SFloat, GraphicsFormatUsage.Render);

        internal static HarborRiverMist For(Camera camera) => Cameras.GetValueOrDefault(camera);

        internal HarborRiverMist(Camera view)
        {
            this.view = view;
            var asset = Resources.Load<TextAsset>("RiverMist");
            if (!asset) throw new InvalidOperationException("Missing RiverMist.json");
            var data = JsonUtility.FromJson<Catalog>(asset.text);
            if (data.regions == null || data.regions.Length == 0 || data.regions.Length > Capacity)
                throw new InvalidOperationException("River mist needs one to three bounded regions");
            Count = data.regions.Length;
            for (int i = 0; i < Count; i++)
            {
                var volume = data.regions[i];
                var size = volume.max - volume.min;
                if (Mathf.Min(size.x, size.y, size.z, volume.feather, volume.heightFalloff, volume.strength) <= 0f)
                    throw new InvalidOperationException("River mist bounds and density must be positive");
                Minimum[i] = volume.min;
                Maximum[i] = volume.max;
                Shape[i] = new Vector4(1f / volume.feather, volume.heightFalloff, volume.strength, 0);
            }

            Air = new Vector4(data.clearExtinction, data.rainExtinction, data.maximumOpacity, data.anisotropy);
            Lighting = new Vector4(data.ambient.x, data.ambient.y, data.ambient.z, data.sunlight);
            Cameras.Add(view, this);
        }

        public void Dispose() => Cameras.Remove(view);
    }
}
