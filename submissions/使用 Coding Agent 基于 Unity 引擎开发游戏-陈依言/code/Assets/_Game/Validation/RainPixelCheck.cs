using System;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace SproutHarbor
{
    internal static class RainPixelCheck
    {
        // Count clearly visible changes in 8-bit sRGB; tiny rounding differences do not count.
        const int VisibleDelta = 8;
        static readonly int WeatherClock = Shader.PropertyToID("_HarborStudyClock");
        static readonly int CrownClock = Shader.PropertyToID("_HarborCrownClock");

        internal static void Verify(HarborGame game, string look)
        {
            var weather = game.GetComponentInChildren<HarborWeatherVisuals>();
            var rain = weather ? weather.GetComponent<MeshRenderer>() : null;
            if (!rain || !rain.enabled || !rain.sharedMaterial || !rain.sharedMaterial.shader.isSupported)
                throw new InvalidOperationException("Missing or unsupported active spring rain");

            var camera = game.World.View;
            var position = camera.transform.position;
            float zoom = camera.orthographicSize;
            int width = Screen.width, height = Screen.height;
            var target = RenderTexture.GetTemporary(width, height, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            var reader = new Texture2D(width, height, TextureFormat.RGBA32, false, false);
            var active = RenderTexture.active;
            float weatherClock = Shader.GetGlobalFloat(WeatherClock), crownClock = Shader.GetGlobalFloat(CrownClock);
            try
            {
                // Submit synchronously, in a single game frame, from the ordinary field camera.
                camera.transform.position = new Vector3(0, .74f, 1.38f) - camera.transform.forward * 20.6f;
                camera.orthographicSize = HarborWorld.DefaultZoom;
                Shader.SetGlobalFloat(WeatherClock, 2.25f);
                Shader.SetGlobalFloat(CrownClock, 2.25f);
                var request = new UniversalRenderPipeline.SingleCameraRequest { destination = target };
                if (!RenderPipeline.SupportsRenderRequest(camera, request))
                    throw new InvalidOperationException("No URP camera readback for rain check");
                Color32[] Capture()
                {
                    RenderPipeline.SubmitRenderRequest(camera, request);
                    RenderTexture.active = target;
                    reader.ReadPixels(new Rect(0, 0, width, height), 0, 0, false);
                    return reader.GetPixels32();
                }

                rain.enabled = false;
                // The first render after a look change can differ before the off frames settle.
                RenderPipeline.SubmitRenderRequest(camera, request);
                var off = Capture();
                var offRepeat = Capture();
                rain.enabled = true;
                var on = Capture();
                int visible = 0, control = 0, pink = 0;
                var quadrants = new int[4];
                for (int i = 0; i < on.Length; i++)
                {
                    if (Difference(off[i], offRepeat[i]) >= VisibleDelta) control++;
                    if (Difference(offRepeat[i], on[i]) < VisibleDelta) continue;
                    visible++;
                    int quadrant = (i % width >= width / 2 ? 1 : 0) + (i / width >= height / 2 ? 2 : 0);
                    quadrants[quadrant]++;
                    if (on[i].r > 200 && on[i].b > 200 && on[i].g < 80) pink++;
                }
                int minimum = Math.Max(1, on.Length / 2000);
                if (control != 0 || pink != 0 || visible < minimum || visible > on.Length / 5 ||
                    Array.Exists(quadrants, count => count < Math.Max(1, minimum / 8)))
                    throw new InvalidOperationException($"Rain pixels {look}: visible={visible}, control={control}, magenta={pink}, minimum={minimum}, quadrants={string.Join("/",quadrants)}");
                Debug.Log($"SPROUT_RAIN_PIXELS look={look} changed={visible} offRepeat={control} magenta={pink} quadrants={string.Join(",",quadrants)} screen={width}x{height}");
            }
            finally
            {
                rain.enabled = true;
                camera.transform.position = position;
                camera.orthographicSize = zoom;
                Shader.SetGlobalFloat(WeatherClock, weatherClock);
                Shader.SetGlobalFloat(CrownClock, crownClock);
                RenderTexture.active = active;
                RenderTexture.ReleaseTemporary(target);
                UnityEngine.Object.Destroy(reader);
            }
        }

        static int Difference(Color32 a, Color32 b) =>
            Math.Max(Math.Abs(a.r-b.r),Math.Max(Math.Abs(a.g-b.g),Math.Abs(a.b-b.b)));
    }
}
