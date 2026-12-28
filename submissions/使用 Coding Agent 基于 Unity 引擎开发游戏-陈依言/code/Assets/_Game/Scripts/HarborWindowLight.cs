using System;
using UnityEngine;

namespace SproutHarbor
{
    internal enum WindowLightMode { Off, Vibe, Spec }

    internal sealed class HarborWindowLight : MonoBehaviour
    {
        [Serializable]
        internal sealed class Layout
        {
            public Vector3 center;
            public Vector2 halfSize, barHalfWidth;
            public float roomHeight, reach, surfaceStrength, airStrength;
        }

        internal readonly struct Frame
        {
            internal readonly Vector4 Screen, Aperture, Opening, Lean, Color, Power;
            internal Frame(Vector4 screen, Vector4 aperture, Vector4 opening, Vector4 lean, Vector4 color, Vector4 power)
            {
                Screen = screen;
                Aperture = aperture;
                Opening = opening;
                Lean = lean;
                Color = color;
                Power = power;
            }
        }

        const int MaxBlockers = 24;
        internal readonly Vector4[] BlockerMin = new Vector4[MaxBlockers];
        internal readonly Vector4[] BlockerMax = new Vector4[MaxBlockers];
        internal int BlockerCount { get; private set; }
        internal WindowLightMode Mode { get; set; }
        internal bool Indoors { get; set; }
        internal Vector3 Origin { get; private set; }
        internal Vector3 RoomMin { get; private set; }
        internal Vector3 RoomMax { get; private set; }
        readonly Color noonTint = new Color(1f, .87f, .69f).linear;
        readonly Color lowSunTint = new Color(1f, .65f, .37f).linear;
        readonly Color cloudTint = new Color(.78f, .87f, 1f).linear;
        Layout window;
        int staticBlockers;
        Vector3 farmer;

        internal static HarborWindowLight For(Camera camera) =>
            camera && camera.TryGetComponent<HarborWindowLight>(out var light) ? light : null;

        internal void Bind(Layout window, Vector3 origin, Rect floor)
        {
            if (window == null || window.halfSize.x <= window.barHalfWidth.x ||
                window.halfSize.y <= window.barHalfWidth.y || window.reach <= 0f)
                throw new InvalidOperationException("The cottage needs a valid window aperture");
            this.window = window;
            Origin = origin;
            RoomMin = new Vector3(floor.xMin, -.025f, floor.yMin);
            RoomMax = new Vector3(floor.xMax, window.roomHeight, window.center.z);
        }

        internal void AddBlocker(Rect floor, float height)
        {
            // Keep the last slot for the live character. The plot and path checks share these furniture sizes.
            if (BlockerCount >= MaxBlockers - 1) return;
            BlockerMin[BlockerCount] = new Vector4(floor.xMin, .045f, floor.yMin, 0f);
            BlockerMax[BlockerCount++] = new Vector4(floor.xMax, height, floor.yMax, 0f);
        }

        internal void SaveStaticBlockers() => staticBlockers = BlockerCount;
        internal void ResetFurniture() => BlockerCount = staticBlockers;

        internal void SetFarmer(Vector3 world) => farmer = world - Origin;

        internal bool TryGetFrame(Camera camera, out Frame frame)
        {
            frame = default;
            if (!Indoors || Mode == WindowLightMode.Off || window == null) return false;

            float minutes = HarborSceneLooks.FarmMinute;
            if (minutes < 0f) minutes = 13f * 60f;
            float arc = Mathf.InverseLerp(7f * 60f, 19.25f * 60f, minutes);
            float elevation = Mathf.Sin(arc * Mathf.PI);
            float daylight = 1f - HarborSceneLooks.NightAmount;
            if (daylight < .005f) return false;

            bool rain = HarborSceneLooks.Raining;
            // The front wall is cut away, so the cottage uses its own sun path through the north window.
            var lean = new Vector2(Mathf.Lerp(-.82f, .94f, arc), -Mathf.Lerp(.48f, 1.15f, elevation));
            float strength = daylight * (.69f + .31f * elevation);
            var tint = rain ? cloudTint : Color.Lerp(lowSunTint, noonTint, elevation);
            float air = window.airStrength * (rain ? .30f : 1f) * strength;
            float surface = window.surfaceStrength * (rain ? .16f : 1f) * strength;

            var half = window.halfSize;
            var extent = new Vector3(half.x + .19f, half.y + .19f, 0f);
            float inward = Mathf.Min(window.reach, (window.center.y + extent.y - RoomMin.y) / -lean.y);
            var last = window.center + new Vector3(lean.x * inward, lean.y * inward, -inward);
            var lo = Vector3.Max(RoomMin, Vector3.Min(window.center, last) - extent);
            var hi = Vector3.Min(RoomMax, Vector3.Max(window.center, last) + extent);
            if (!ViewportBounds(camera, lo, hi, out Vector4 screen)) return false;

            const float radius = HarborGame.FarmerRadius * .92f;
            BlockerMin[BlockerCount] = new Vector4(farmer.x - radius, farmer.y + .06f, farmer.z - radius, 0);
            BlockerMax[BlockerCount] = new Vector4(farmer.x + radius, farmer.y + 1.52f, farmer.z + radius, 0);
            frame = new Frame(screen,
                new Vector4(window.center.x, window.center.y, window.center.z, window.reach),
                new Vector4(half.x, half.y, window.barHalfWidth.x / half.x, window.barHalfWidth.y / half.y),
                new Vector4(lean.x, lean.y, rain ? .034f : 0f, BlockerCount + 1),
                new Vector4(tint.r, tint.g, tint.b, 0),
                new Vector4(surface, air, Application.isMobilePlatform ? 4 : 6, 0));
            return true;
        }

        bool ViewportBounds(Camera camera, Vector3 low, Vector3 high, out Vector4 screen)
        {
            var min = Vector2.one;
            var max = Vector2.zero;
            for (int i = 0; i < 8; i++)
            {
                var local = new Vector3((i & 1) == 0 ? low.x : high.x, (i & 2) == 0 ? low.y : high.y,
                    (i & 4) == 0 ? low.z : high.z);
                var p = camera.WorldToViewportPoint(Origin + local);
                if (p.z <= camera.nearClipPlane)
                {
                    screen = new Vector4(0, 0, 1, 1);
                    return true;
                }
                min = Vector2.Min(min, p);
                max = Vector2.Max(max, p);
            }
            screen = new Vector4(Mathf.Clamp01(min.x - .003f), Mathf.Clamp01(min.y - .003f),
                Mathf.Clamp01(max.x + .003f), Mathf.Clamp01(max.y + .003f));
            return screen.x < screen.z && screen.y < screen.w;
        }
    }
}
