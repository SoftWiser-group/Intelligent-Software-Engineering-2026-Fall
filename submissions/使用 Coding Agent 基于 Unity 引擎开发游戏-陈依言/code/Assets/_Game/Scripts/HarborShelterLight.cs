using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Experimental.Rendering;

namespace SproutHarbor
{
    internal enum ShelterLightMode { Off, Vibe, Spec }

    internal readonly struct HarborSkyOccluder
    {
        internal readonly Vector3 Min, Max;

        internal HarborSkyOccluder(Vector3 min, Vector3 max)
        {
            Min = min;
            Max = max;
        }
    }

    public sealed class HarborShelterLight : IDisposable
    {
        [Serializable]
        sealed class Catalog
        {
            public Site[] sites;
        }

        [Serializable]
        sealed class Site
        {
            public string model;
            public Vector3 min, max, bounceTint;
            public Box[] blockers;
            internal int Index;
        }

        [Serializable]
        sealed class Box
        {
            public Vector3 min, max;
        }

        sealed class Volume
        {
            internal Site Site;
            internal Transform Anchor;
            internal HarborSkyOccluder[] Blockers;
            internal bool Active;
            internal Matrix4x4 Placement;
        }

        // The width grows by one tile per registered shelter. Limits match HarborShelter.hlsl.
        const int Capacity = 4;
        const int Width = 28, Height = 12, Depth = 26, TileBytes = Width * Height * Depth * 4;
        const int SignatureSize = 32;
        const string BakedName = "ShelterLightCoefficients";
        static readonly int Count = Shader.PropertyToID("_HarborShelterCount");
        static readonly int Atlas = Shader.PropertyToID("_HarborShelterAtlas");
        static readonly int Spacing = Shader.PropertyToID("_HarborShelterGrid");
        static readonly int AtlasScale = Shader.PropertyToID("_HarborShelterAtlasScale");
        static readonly int WorldToBox = Shader.PropertyToID("_HarborShelterWorldToBox");
        static readonly int BoundsMin = Shader.PropertyToID("_HarborShelterBoundsMin");
        static readonly int BoundsMax = Shader.PropertyToID("_HarborShelterBoundsMax");
        static readonly int Tint = Shader.PropertyToID("_HarborShelterTint");
        static readonly int LocalSize = Shader.PropertyToID("_HarborShelterLocalSize");

        readonly Dictionary<string, Site> catalog = new(StringComparer.Ordinal);
        readonly List<Volume> volumes = new(Capacity);
        readonly Texture3D[] atlases = new Texture3D[3];
        readonly double[] milliseconds = new double[3];
        readonly byte[] prebakedSpec;
        readonly Matrix4x4[] worldToBox = new Matrix4x4[Capacity];
        readonly Vector4[] boundsMin = new Vector4[Capacity], boundsMax = new Vector4[Capacity], tint = new Vector4[Capacity];
        readonly Vector4[] localSize = new Vector4[Capacity];
        int activeCount;

        internal ShelterLightMode Mode { get; private set; }
        internal int ActiveCount => activeCount;
        internal int AtlasBytes => TileBytes * volumes.Count;
        internal bool LoadedSpecBake => prebakedSpec != null;
        internal double BakeMilliseconds(ShelterLightMode mode) => milliseconds[(int)mode];

        internal HarborShelterLight()
        {
            Shader.SetGlobalInt(Count, 0);
            var asset = ReadCatalogAsset();
            var sites = JsonUtility.FromJson<Catalog>(asset.text).sites;
            var prebaked = Resources.Load<TextAsset>(BakedName);
            var bytes = prebaked ? prebaked.bytes : null;
            if (MatchesCatalog(bytes, asset, sites.Length)) prebakedSpec = bytes;
            foreach (var site in sites)
            {
                site.Index = catalog.Count;
                if (!Ordered(site.min, site.max) || site.blockers == null || site.blockers.Length == 0)
                    throw new InvalidOperationException("Invalid local light bounds for " + site.model);
                foreach (var box in site.blockers)
                    if (!Ordered(box.min, box.max))
                        throw new InvalidOperationException("Invalid sky blocker for " + site.model);
                catalog.Add(site.model, site);
            }
        }

        static bool Ordered(Vector3 min, Vector3 max) => min.x < max.x && min.y < max.y && min.z < max.z;

        static TextAsset ReadCatalogAsset()
        {
            var asset = Resources.Load<TextAsset>("ShelterLight");
            if (!asset) throw new InvalidOperationException("Missing ShelterLight.json");
            return asset;
        }

        static byte[] Signature(TextAsset asset) => System.Text.Encoding.ASCII.GetBytes(
            Hash128.Compute($"v1:{Width}x{Height}x{Depth}\n{asset.text}").ToString());

        static bool MatchesCatalog(byte[] bytes, TextAsset asset, int sites)
        {
            if (bytes == null || bytes.Length != SignatureSize + TileBytes * sites) return false;
            return bytes.AsSpan(0, SignatureSize).SequenceEqual(Signature(asset));
        }

        static HarborSkyOccluder[] BlockersFor(Site site) =>
            Array.ConvertAll(site.blockers, box => new HarborSkyOccluder(box.min, box.max));

        internal void Register(string model, Transform anchor)
        {
            if (!catalog.TryGetValue(model, out var site)) return;
            if (volumes.Count >= Capacity || Mode != ShelterLightMode.Off)
                throw new InvalidOperationException("Register the local light volumes during world creation");
            volumes.Add(new Volume { Site = site, Anchor = anchor, Blockers = BlockersFor(site) });
        }

        internal void Select(ShelterLightMode mode)
        {
            if (mode != ShelterLightMode.Off && (!SystemInfo.supports3DTextures || volumes.Count == 0))
                mode = ShelterLightMode.Off;
            if (mode == Mode) return;
            if (mode != ShelterLightMode.Off)
            {
                int index = (int)mode;
                atlases[index] ??= Bake(mode);
                Shader.SetGlobalTexture(Atlas, atlases[index]);
                Shader.SetGlobalVector(Spacing, new Vector4(Width - 1, Height - 1, Depth - 1, Width));
                Shader.SetGlobalVector(AtlasScale, new Vector4(1f / atlases[index].width, 1f / Height, 1f / Depth, 0));
            }
            Mode = mode;
            UploadPlacement();
        }

        internal void RefreshPlacement()
        {
            if (Mode == ShelterLightMode.Off) return;
            foreach (var volume in volumes)
            {
                if (volume.Active == volume.Anchor.gameObject.activeInHierarchy &&
                    volume.Placement == volume.Anchor.localToWorldMatrix) continue;
                UploadPlacement();
                return;
            }
        }

        void UploadPlacement()
        {
            activeCount = 0;
            if (Mode == ShelterLightMode.Off)
            {
                Shader.SetGlobalInt(Count, 0);
                return;
            }

            for (int i = 0; i < volumes.Count; i++)
            {
                var volume = volumes[i];
                volume.Active = volume.Anchor.gameObject.activeInHierarchy;
                volume.Placement = volume.Anchor.localToWorldMatrix;
                if (volume.Active) activeCount++;

                var size = volume.Site.max - volume.Site.min;
                localSize[i] = size;
                var inverse = new Vector3(1f / size.x, 1f / size.y, 1f / size.z);
                worldToBox[i] = Matrix4x4.Scale(inverse) * Matrix4x4.Translate(-volume.Site.min) *
                    volume.Anchor.worldToLocalMatrix;

                var localCenter = (volume.Site.min + volume.Site.max) * .5f;
                var center = volume.Placement.MultiplyPoint3x4(localCenter);
                var extent = .5f * (Abs(volume.Placement.MultiplyVector(Vector3.right * size.x)) +
                    Abs(volume.Placement.MultiplyVector(Vector3.up * size.y)) +
                    Abs(volume.Placement.MultiplyVector(Vector3.forward * size.z)));
                var minimum = center - extent;
                boundsMin[i] = new Vector4(minimum.x, minimum.y, minimum.z, volume.Active ? 1f : 0f);
                boundsMax[i] = center + extent;
                tint[i] = volume.Site.bounceTint;
            }

            Shader.SetGlobalMatrixArray(WorldToBox, worldToBox);
            Shader.SetGlobalVectorArray(BoundsMin, boundsMin);
            Shader.SetGlobalVectorArray(BoundsMax, boundsMax);
            Shader.SetGlobalVectorArray(Tint, tint);
            Shader.SetGlobalVectorArray(LocalSize, localSize);
            Shader.SetGlobalInt(Count, activeCount == 0 ? 0 : volumes.Count);
        }

        static Vector3 Abs(Vector3 value) => new(Mathf.Abs(value.x), Mathf.Abs(value.y), Mathf.Abs(value.z));

        Texture3D Bake(ShelterLightMode mode)
        {
            var measure = System.Diagnostics.Stopwatch.StartNew();
            int width = Width * volumes.Count;
            var pixels = new byte[AtlasBytes];
            for (int i = 0; i < volumes.Count; i++)
            {
                var volume = volumes[i];
                bool fromBake = mode == ShelterLightMode.Spec && prebakedSpec != null;
                byte[] tile = fromBake ? prebakedSpec : CreateTile(volume.Site, volume.Blockers, mode);
                int offset = fromBake ? SignatureSize + TileBytes * volume.Site.Index : 0;
                const int lineBytes = Width * 4;
                for (int line = 0; line < Height * Depth; line++)
                    Buffer.BlockCopy(tile, offset + line * lineBytes, pixels, (line * width + i * Width) * 4, lineBytes);
            }

            var texture = new Texture3D(width, Height, Depth, GraphicsFormat.R8G8B8A8_UNorm, TextureCreationFlags.None)
            {
                name = "Harbor " + mode + " sky visibility",
                filterMode = FilterMode.Bilinear,
                wrapMode = TextureWrapMode.Clamp
            };
            texture.SetPixelData(pixels, 0);
            texture.Apply(false, true);
            measure.Stop();
            milliseconds[(int)mode] = measure.Elapsed.TotalMilliseconds;
            return texture;
        }

        static byte[] CreateTile(Site site, HarborSkyOccluder[] blockers, ShelterLightMode mode)
        {
            var tile = new byte[TileBytes];
            Func<Vector3, IReadOnlyList<HarborSkyOccluder>, Vector4> evaluate = mode == ShelterLightMode.Spec
                ? SpecShelterProbe.Evaluate : VibeShelterProbe.Evaluate;
            Vector3 size = site.max - site.min;
            int index = 0;
            for (int z = 0; z < Depth; z++)
            for (int y = 0; y < Height; y++)
            for (int x = 0; x < Width; x++)
            {
                var fraction = new Vector3(x / (Width - 1f), y / (Height - 1f), z / (Depth - 1f));
                var position = site.min + Vector3.Scale(size, fraction);
                var value = evaluate(position, blockers);
                tile[index++] = (byte)Mathf.RoundToInt(255f * Mathf.Clamp01(value.x));
                tile[index++] = EncodeSigned(value.y);
                tile[index++] = EncodeSigned(value.z);
                tile[index++] = EncodeSigned(value.w);
            }
            return tile;
        }

#if UNITY_EDITOR
        [UnityEditor.MenuItem("芽湾/烘焙檐下光照")]
        public static void WriteSpecBake()
        {
            var source = ReadCatalogAsset();
            var sites = JsonUtility.FromJson<Catalog>(source.text).sites;
            var payload = new byte[SignatureSize + sites.Length * TileBytes];
            Signature(source).CopyTo(payload, 0);
            for (int i = 0; i < sites.Length; i++)
            {
                var site = sites[i];
                CreateTile(site, BlockersFor(site), ShelterLightMode.Spec).CopyTo(payload, SignatureSize + i * TileBytes);
            }

            string path = $"Assets/_Game/Resources/{BakedName}.bytes";
            if (System.IO.File.Exists(path) && payload.AsSpan().SequenceEqual(System.IO.File.ReadAllBytes(path))) return;
            System.IO.File.WriteAllBytes(path, payload);
            UnityEditor.AssetDatabase.ImportAsset(path, UnityEditor.ImportAssetOptions.ForceSynchronousImport);
        }
#endif

        static byte EncodeSigned(float value) => (byte)(128 + Mathf.RoundToInt(127f * Mathf.Clamp(value, -1f, 1f)));

        public void Dispose()
        {
            Select(ShelterLightMode.Off);
            foreach (var texture in atlases)
                if (texture) UnityEngine.Object.Destroy(texture);
        }
    }
}
