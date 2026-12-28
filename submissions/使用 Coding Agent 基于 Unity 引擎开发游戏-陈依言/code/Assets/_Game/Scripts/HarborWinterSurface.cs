using System;
using UnityEngine;

namespace SproutHarbor
{
    internal enum WinterSurfaceMode { Off, Vibe, Spec }

    internal sealed class HarborWinterSurface : IDisposable
    {
        const int Size = 512;
        const float HorizontalSpan = 22f, VerticalSpan = 20f;
        static readonly int Params = Shader.PropertyToID("_HarborWinterParams");
        static readonly int Footprints = Shader.PropertyToID("_HarborSnowTracks");
        static readonly int WorldToUv = Shader.PropertyToID("_HarborSnowWorldToUv");

        Texture2D trackTexture;
        byte[] pixels;
        GameObject roofCap;
        int day;
        float accumulation;

        internal WinterSurfaceMode Mode { get; private set; }
        internal bool WinterClimate => accumulation > 0f;
        internal bool Covered => Mode != WinterSurfaceMode.Off && WinterClimate;
        internal int Steps { get; private set; }
        internal Vector3 LastStep { get; private set; }
        internal bool RoofVisible => roofCap && roofCap.activeSelf;

        internal HarborWinterSurface()
        {
            Shader.SetGlobalVector(WorldToUv, new Vector4(1f / HorizontalSpan, 1f / VerticalSpan, .5f, .5f));
            Shader.SetGlobalTexture(Footprints, Texture2D.blackTexture);
            Publish();
        }

        internal void BindRoof(GameObject cap)
        {
            roofCap = cap;
            Publish();
        }

        internal void Select(WinterSurfaceMode mode)
        {
            Mode = mode;
            Publish();
        }

        internal void SetDay(int nextDay, FarmCalendar.Date date)
        {
            if (day == nextDay) return;
            day = nextDay;
            accumulation = date.Snow * Mathf.Lerp(.85f, 1f, Mathf.Clamp01((date.Day - 1) / 3f));
            if (Steps > 0)
            {
                Array.Clear(pixels, 0, pixels.Length);
                trackTexture.SetPixelData(pixels, 0);
                trackTexture.Apply(false);
            }
            Steps = 0;
            LastStep = default;
            Publish();
        }

        void Publish()
        {
            Shader.SetGlobalVector(Params, new Vector4((int)Mode, accumulation, Steps > 0 ? 1f : 0f, 0f));
            if (roofCap && roofCap.activeSelf != Covered) roofCap.SetActive(Covered);
        }

        internal void LandStep(Vector3 sole, Vector3 heading, int side)
        {
            if (!Covered) return;
            Vector2 centre = new((sole.x / HorizontalSpan + .5f) * Size, (sole.z / VerticalSpan + .5f) * Size);
            if (centre.x < 0f || centre.x >= Size || centre.y < 0f || centre.y >= Size) return;
            Vector2 forward = new Vector2(heading.x, heading.z).normalized;
            if (forward.sqrMagnitude < .5f) return;
            if (!trackTexture)
            {
                pixels = new byte[Size * Size];
                trackTexture = new Texture2D(Size, Size, TextureFormat.R8, false, true)
                {
                    name = "Harbor snow impressions",
                    filterMode = FilterMode.Bilinear,
                    wrapMode = TextureWrapMode.Clamp
                };
                Shader.SetGlobalTexture(Footprints, trackTexture);
            }

            Vector2 right = new(forward.y, -forward.x);
            forward = (forward + right * (.10f * side)).normalized;
            right = new Vector2(forward.y, -forward.x);
            const float xMetres = HorizontalSpan / Size, yMetres = VerticalSpan / Size;
            const int stampRadius = 6;
            int minX = Mathf.Max(0, (int)centre.x - stampRadius);
            int maxX = Mathf.Min(Size - 1, (int)centre.x + stampRadius);
            int minY = Mathf.Max(0, (int)centre.y - stampRadius);
            int maxY = Mathf.Min(Size - 1, (int)centre.y + stampRadius);
            bool changed = false;
            for (int y = minY; y <= maxY; y++)
            for (int x = minX; x <= maxX; x++)
            {
                Vector2 sample = new((x + .5f - centre.x) * xMetres, (y + .5f - centre.y) * yMetres);
                float u = Vector2.Dot(sample, right);
                float v = Vector2.Dot(sample, forward);
                float toe = Impression(u, v - .028f, .086f, .113f);
                float heel = Impression(u + .009f * side, v + .086f, .069f, .061f);
                byte depth = (byte)Mathf.RoundToInt(Mathf.Max(toe, heel * .82f) * 255f);
                int index = y * Size + x;
                if (depth <= pixels[index]) continue;
                pixels[index] = depth;
                changed = true;
            }
            if (!changed) return;
            bool first = Steps == 0;
            Steps++;
            LastStep = sole;
            trackTexture.SetPixelData(pixels, 0);
            trackTexture.Apply(false);
            if (first) Publish();
        }

        static float Impression(float u, float v, float width, float length)
        {
            float ellipse = (u * u) / (width * width) + (v * v) / (length * length);
            return 1f - Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(.22f, 1.12f, ellipse));
        }

        public void Dispose()
        {
            Shader.SetGlobalVector(Params, Vector4.zero);
            Shader.SetGlobalTexture(Footprints, Texture2D.blackTexture);
            if (trackTexture) UnityEngine.Object.Destroy(trackTexture);
        }
    }
}
