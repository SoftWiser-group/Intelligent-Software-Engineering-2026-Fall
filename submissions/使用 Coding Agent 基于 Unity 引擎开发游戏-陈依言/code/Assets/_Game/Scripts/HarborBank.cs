using System;
using System.Linq;
using UnityEngine;

namespace SproutHarbor
{
    internal enum BankMode { Original, Vibe, Spec }

    internal sealed class HarborBank
    {
        [Serializable]
        sealed class Profile
        {
            public float waterHeight, maxDepth;
            public Vector4 bounds;
            public int resolution;
        }

        static readonly int Depth = Shader.PropertyToID("_HarborBankDepth");
        static readonly int WorldBounds = Shader.PropertyToID("_HarborBankWorld");
        static readonly int DepthMeters = Shader.PropertyToID("_HarborBankDepthMeters");

        readonly Profile profile;
        readonly MaterialPropertyBlock waterProperties = new();
        readonly (Mesh mesh, Texture2D depth)[] versions = new (Mesh, Texture2D)[3];
        MeshFilter bank;
        Renderer water;

        internal float WaterHeight => profile.waterHeight;
        internal BankMode Mode { get; private set; }
        internal Mesh ActiveMesh => bank.sharedMesh;
        internal Texture2D ActiveDepth => versions[(int)Mode].depth;

        internal HarborBank()
        {
            var asset = Resources.Load<TextAsset>("BankProfile");
            if (!asset) throw new InvalidOperationException("Missing BankProfile");
            profile = JsonUtility.FromJson<Profile>(asset.text);
        }

        internal MeshRenderer Bind(Transform meadow, Renderer river)
        {
            water = river;
            var parts = meadow.GetComponentsInChildren<MeshFilter>();
            bank = parts.Single(part => part.name == "Riverbank");
            versions[(int)BankMode.Original].mesh = bank.sharedMesh;
            return parts.Single(part => part != bank).GetComponent<MeshRenderer>();
        }

        internal void Select(BankMode mode)
        {
            int index = (int)mode;
            if (mode == Mode) return;
            if (!versions[index].mesh)
            {
                string name = mode.ToString();
                var shelf = Resources.Load<GameObject>("HarborArt/BankRelief");
                if (!shelf) throw new InvalidOperationException("Missing BankRelief");
                var part = shelf.GetComponentsInChildren<MeshFilter>().Single(filter => filter.name == name);
                var depth = Resources.Load<Texture2D>("HarborArt/BankDepth" + name);
                if (!depth || depth.width != profile.resolution || depth.height != profile.resolution)
                    throw new InvalidOperationException($"Missing or incorrectly sized riverbed depth for {name}");
                versions[index] = (part.sharedMesh, depth);
            }

            var selection = versions[index];
            bank.sharedMesh = selection.mesh;
            water.GetPropertyBlock(waterProperties);
            bool sampleDepth = mode != BankMode.Original;
            waterProperties.SetFloat(DepthMeters, sampleDepth ? profile.maxDepth : 0);
            if (sampleDepth)
            {
                Vector4 bounds = profile.bounds;
                waterProperties.SetTexture(Depth, selection.depth);
                waterProperties.SetVector(WorldBounds, new Vector4(bounds.x, bounds.y, 1 / bounds.z, 1 / bounds.w));
            }
            water.SetPropertyBlock(waterProperties);
            Mode = mode;
        }
    }
}
