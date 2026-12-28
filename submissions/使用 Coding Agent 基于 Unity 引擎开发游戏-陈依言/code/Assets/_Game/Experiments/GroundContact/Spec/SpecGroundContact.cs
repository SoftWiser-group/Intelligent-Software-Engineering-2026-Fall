using System.Collections.Generic;
using UnityEngine;

namespace SproutHarbor
{
    /// <summary>A world-aligned contact mask baked once from static ground footprints.</summary>
    internal static class SpecGroundContact
    {
        const float TexelsPerMetre = 18f;
        const int MaxSide = 512;
        const float MinimumPaddingMetres = 0.5f;

        static readonly int TextureId = Shader.PropertyToID("_HarborGroundField");
        static readonly int UvId = Shader.PropertyToID("_HarborGroundUV");
        static readonly int EnabledId = Shader.PropertyToID("_HarborGroundFieldEnabled");

        internal static IHarborGroundVariant Build(Renderer meadow, IReadOnlyList<HarborGroundStamp> stamps)
        {

            Bounds2 bounds = Measure(stamps);
            int width = Mathf.Clamp(Mathf.CeilToInt(bounds.Width * TexelsPerMetre), 1, MaxSide);
            int height = Mathf.Clamp(Mathf.CeilToInt(bounds.Height * TexelsPerMetre), 1, MaxSide);
            float pixelSize = Mathf.Max(bounds.Width / width, bounds.Height / height);
            Vector2 size = new Vector2(width * pixelSize, height * pixelSize);
            Vector2 origin = bounds.Center - size * 0.5f;
            var pixels = new byte[width * height];

            foreach (var stamp in stamps)
                RasterStamp(stamp, origin, pixelSize, width, height, pixels);

            var field = new Texture2D(width, height, TextureFormat.R8, false, true)
            {
                name = "Harbor Ground Contact (Spec)",
                wrapMode = TextureWrapMode.Clamp,
                filterMode = FilterMode.Bilinear,
                anisoLevel = 0,
                hideFlags = HideFlags.HideAndDontSave
            };
            field.SetPixelData(pixels, 0);
            field.Apply(false, true);

            // u = worldX / sizeX - originX / sizeX; v = worldZ / sizeZ - originZ / sizeZ.
            Vector4 uv = new Vector4(1f / size.x, 1f / size.y, -origin.x / size.x, -origin.y / size.y);
            return new GroundVariant(meadow, field, uv);
        }

        static Bounds2 Measure(IReadOnlyList<HarborGroundStamp> stamps)
        {
            if (stamps.Count == 0)
                return new Bounds2(Vector2.zero, Vector2.one);

            Vector2 min = new Vector2(float.PositiveInfinity, float.PositiveInfinity);
            Vector2 max = new Vector2(float.NegativeInfinity, float.NegativeInfinity);
            float maxFeather = 0f;
            for (int i = 0; i < stamps.Count; i++)
            {
                HarborGroundStamp s = stamps[i];
                Vector2 half = new Vector2(Mathf.Max(0.001f, Mathf.Abs(s.HalfSize.x)), Mathf.Max(0.001f, Mathf.Abs(s.HalfSize.y)));
                float radians = s.Yaw * Mathf.Deg2Rad;
                float c = Mathf.Abs(Mathf.Cos(radians)), sn = Mathf.Abs(Mathf.Sin(radians));
                Vector2 ext = new Vector2(c * half.x + sn * half.y, sn * half.x + c * half.y);
                min = Vector2.Min(min, s.Center - ext);
                max = Vector2.Max(max, s.Center + ext);
                maxFeather = Mathf.Max(maxFeather, Mathf.Max(0f, s.Feather));
            }

            float pad = maxFeather + MinimumPaddingMetres + 2f / TexelsPerMetre;
            min -= Vector2.one * pad;
            max += Vector2.one * pad;
            Vector2 span = max - min;
            return new Bounds2((min + max) * 0.5f, new Vector2(Mathf.Max(span.x, 0.25f), Mathf.Max(span.y, 0.25f)));
        }

        static void RasterStamp(HarborGroundStamp stamp, Vector2 origin, float pixelSize,
            int width, int height, byte[] pixels)
        {
            float strength = Mathf.Clamp01(stamp.Strength);
            if (strength <= 0f) return;
            float hx = Mathf.Max(0.001f, Mathf.Abs(stamp.HalfSize.x));
            float hz = Mathf.Max(0.001f, Mathf.Abs(stamp.HalfSize.y));
            float feather = Mathf.Max(0f, stamp.Feather);
            float radians = stamp.Yaw * Mathf.Deg2Rad;
            float sin = Mathf.Sin(radians), cos = Mathf.Cos(radians);
            float c = Mathf.Abs(cos), sn = Mathf.Abs(sin);
            int pad = Mathf.CeilToInt((feather + pixelSize) / pixelSize) + 1;
            int minX = Mathf.Max(0, Mathf.FloorToInt((stamp.Center.x - (c * hx + sn * hz) - origin.x) / pixelSize) - pad);
            int maxX = Mathf.Min(width - 1, Mathf.CeilToInt((stamp.Center.x + (c * hx + sn * hz) - origin.x) / pixelSize) + pad);
            int minY = Mathf.Max(0, Mathf.FloorToInt((stamp.Center.y - (sn * hx + c * hz) - origin.y) / pixelSize) - pad);
            int maxY = Mathf.Min(height - 1, Mathf.CeilToInt((stamp.Center.y + (sn * hx + c * hz) - origin.y) / pixelSize) + pad);
            float cornerRadius = Mathf.Min(hx, hz) * 0.22f;

            for (int y = minY; y <= maxY; y++)
            {
                float wz = origin.y + (y + 0.5f) * pixelSize - stamp.Center.y;
                for (int x = minX; x <= maxX; x++)
                {
                    float wx = origin.x + (x + 0.5f) * pixelSize - stamp.Center.x;
                    // Inverse Y rotation maps world XZ into the stamp's local footprint.
                    float lx = cos * wx - sin * wz;
                    float lz = sin * wx + cos * wz;
                    float distance = stamp.RoundedBox
                        ? RoundedBoxDistance(lx, lz, hx, hz, cornerRadius)
                        : EllipseDistance(lx, lz, hx, hz);
                    float coverage = feather <= 0.0001f
                        ? (distance <= 0f ? 1f : 0f)
                        : 1f - Smooth01(Mathf.Clamp01(distance / feather));
                    byte value = (byte)Mathf.RoundToInt(Mathf.Clamp01(coverage * strength) * 255f);
                    int index = y * width + x;
                    if (value > pixels[index]) pixels[index] = value;
                }
            }
        }

        static float RoundedBoxDistance(float x, float z, float hx, float hz, float radius)
        {
            float qx = Mathf.Abs(x) - (hx - radius);
            float qz = Mathf.Abs(z) - (hz - radius);
            float ox = Mathf.Max(qx, 0f), oz = Mathf.Max(qz, 0f);
            return Mathf.Sqrt(ox * ox + oz * oz) + Mathf.Min(Mathf.Max(qx, qz), 0f) - radius;
        }

        static float EllipseDistance(float x, float z, float hx, float hz)
        {
            float nx = x / hx, nz = z / hz;
            float radial = Mathf.Sqrt(nx * nx + nz * nz);
            // The outer feather is measured in metres along the ray from the ellipse centre.
            return radial > 1f ? Mathf.Sqrt(x * x + z * z) * (1f - 1f / radial) : 0f;
        }

        static float Smooth01(float t) => t * t * (3f - 2f * t);

        readonly struct Bounds2
        {
            internal readonly Vector2 Center;
            internal readonly Vector2 Size;
            internal float Width => Size.x;
            internal float Height => Size.y;
            internal Bounds2(Vector2 center, Vector2 size) { Center = center; Size = size; }
        }

        sealed class GroundVariant : IHarborGroundVariant
        {
            readonly Renderer renderer;
            readonly Texture2D field;
            readonly Vector4 uv;
            readonly MaterialPropertyBlock block = new MaterialPropertyBlock();
            readonly Texture originalField;
            readonly Vector4 originalUV;
            readonly float originalEnabled;
            bool enabled;
            bool disposed;

            internal GroundVariant(Renderer target, Texture2D texture, Vector4 mapping)
            {
                renderer = target;
                field = texture;
                uv = mapping;
                renderer.GetPropertyBlock(block);
                var previous = block.GetTexture(TextureId);
                originalField = previous ? previous : Texture2D.blackTexture;
                originalUV = block.GetVector(UvId);
                originalEnabled = block.GetFloat(EnabledId);
            }

            public void SetEnabled(bool value)
            {
                if (disposed || renderer == null || enabled == value) return;
                renderer.GetPropertyBlock(block);
                block.SetTexture(TextureId, value ? field : originalField);
                block.SetVector(UvId, value ? uv : originalUV);
                block.SetFloat(EnabledId, value ? 1f : originalEnabled);
                renderer.SetPropertyBlock(block);
                enabled = value;
            }

            public void Dispose()
            {
                if (disposed) return;
                SetEnabled(false);
                disposed = true;
                UnityEngine.Object.Destroy(field);
            }
        }
    }
}
