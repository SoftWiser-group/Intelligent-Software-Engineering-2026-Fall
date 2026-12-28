using System;
using System.Collections.Generic;
using UnityEngine;

namespace SproutHarbor
{
    internal enum GroundContactMode { Original, Vibe, Spec }

    internal readonly struct HarborGroundStamp
    {
        public readonly Vector2 Center, HalfSize;
        public readonly float Yaw, Feather, Strength;
        public readonly bool RoundedBox;

        public HarborGroundStamp(Vector2 center, Vector2 halfSize, float yaw, float feather, float strength, bool roundedBox)
        {
            Center = center;
            HalfSize = halfSize;
            Yaw = yaw;
            Feather = feather;
            Strength = strength;
            RoundedBox = roundedBox;
        }
    }

    internal interface IHarborGroundVariant : IDisposable
    {
        void SetEnabled(bool enabled);
    }

    internal sealed class HarborGroundContact : IDisposable
    {
        [Serializable]
        sealed class Catalog
        {
            public Source[] sources;
        }

        [Serializable]
        sealed class Source
        {
            public string model;
            public Stamp[] stamps;
        }

        [Serializable]
        sealed class Stamp
        {
            public Vector2 center, halfSize;
            public float yaw, feather, strength;
            public bool box;
        }

        readonly Transform parent;
        readonly Dictionary<string, Stamp[]> byModel = new(StringComparer.Ordinal);
        readonly List<HarborGroundStamp> stamps = new();
        IHarborGroundVariant vibe, spec, active;
        Renderer meadow;
        Transform original;

        public GroundContactMode Mode { get; private set; }
        internal IReadOnlyList<HarborGroundStamp> Stamps => stamps;
        internal Renderer Meadow => meadow;
        internal Transform Original => original;

        public HarborGroundContact(Transform parent)
        {
            this.parent = parent;
            var asset = Resources.Load<TextAsset>("GroundContacts");
            if (!asset) throw new InvalidOperationException("Missing GroundContacts.json");
            foreach (var source in JsonUtility.FromJson<Catalog>(asset.text).sources)
                byModel.Add(source.model, source.stamps);
        }

        public void SetReceiver(Renderer receiver, Transform baseline)
        {
            meadow = receiver;
            original = baseline;
        }

        public void Register(string key, Transform source)
        {
            if (!byModel.TryGetValue(key, out var footprints)) return;
            float scale = Mathf.Abs(source.lossyScale.x);
            foreach (var stamp in footprints)
            {
                Vector3 position = source.TransformPoint(stamp.center.x, 0, stamp.center.y);
                stamps.Add(new HarborGroundStamp(new Vector2(position.x, position.z), stamp.halfSize * scale,
                    source.eulerAngles.y + stamp.yaw, stamp.feather * scale, stamp.strength, stamp.box));
            }
        }

        public void Select(GroundContactMode mode)
        {
            if (Mode == mode) return;
            var next = mode switch
            {
                GroundContactMode.Original => null,
                GroundContactMode.Vibe => vibe ??= VibeGroundContact.Build(parent, meadow, stamps),
                GroundContactMode.Spec => spec ??= SpecGroundContact.Build(meadow, stamps),
                _ => throw new ArgumentOutOfRangeException(nameof(mode))
            };
            active?.SetEnabled(false);
            original.gameObject.SetActive(mode == GroundContactMode.Original);
            next?.SetEnabled(true);
            active = next;
            Mode = mode;
        }

        public void Dispose()
        {
            active?.SetEnabled(false);
            vibe?.Dispose();
            spec?.Dispose();
        }
    }
}
