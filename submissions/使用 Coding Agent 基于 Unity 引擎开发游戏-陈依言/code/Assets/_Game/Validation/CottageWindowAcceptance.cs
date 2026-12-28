using System;
using System.Collections;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace SproutHarbor
{
    public sealed partial class HarborAcceptance
    {
        readonly struct WindowDifference
        {
            internal readonly int Changed;
            internal readonly long Lift;
            internal readonly float CenterX;
            internal WindowDifference(int changed, long lift, float centerX)
            {
                Changed = changed;
                Lift = lift;
                CenterX = centerX;
            }
        }

        IEnumerator CheckCottageWindow()
        {
            Need(Screen.width == 1600 && Screen.height == 900, "Use the native room capture size");
            var room = game.World.Cottage;
            var light = room.WindowLight;
            Need(light.Mode == WindowLightMode.Spec && !light.Indoors, "detailed graphics enable window light in the room only");

            testPointer = gameObject.AddComponent<HarborStudyPointer>();
            EventSystem.current.GetComponent<StandaloneInputModule>().inputOverride = testPointer;
            EnterHomeMenu();
            yield return ClickVisible("进屋");
            var chair = game.State.FindGarden("cabin_chair", false);
            var table = game.State.GrantGarden("cabin_tea_table");
            Need(game.State.PlaceGarden(chair, new Vector3(.70f, 0, -.76f), 1, true) &&
                game.State.PlaceGarden(table, new Vector3(.88f, 0, .71f), 0, true),
                "use the dressed cottage arrangement for the study");
            int fixtureCount = light.BlockerCount;
            game.World.RefreshGarden(game.State);
            Need(light.BlockerCount == fixtureCount + 2, "arranged furniture participates in window occlusion");

            var neutral = room.ToWorld(new Vector3(-.66f, 0, -.56f));
            game.Warp(neutral);
            var eye = game.World.View;
            game.Player.rotation = Quaternion.LookRotation(Vector3.ProjectOnPlane(-eye.transform.forward, Vector3.up));
            HarborSceneLooks.SetRain(false);
            HarborSceneLooks.SetFarmTime(13f * 60f);
            yield return rendered;
            Need(light.TryGetFrame(eye, out var daylight) &&
                (daylight.Screen.z - daylight.Screen.x) * (daylight.Screen.w - daylight.Screen.y) < .70f,
                "the pass is limited to the window's screen bounds");
            var baseline = ReadWindow(WindowLightMode.Off, "CottageWindow-Off");
            var vibe = ReadWindow(WindowLightMode.Vibe, "CottageWindow-Vibe");
            var spec = ReadWindow(WindowLightMode.Spec, "CottageWindow-Spec");
            var vignette = CompareWindow(baseline, vibe);
            var filtered = CompareWindow(baseline, spec);
            int distinct = CompareWindow(vibe, spec).Changed;
            Debug.Log(FormattableString.Invariant(
                $"SPROUT_WINDOW_COMPARE vibePixels={vignette.Changed} specPixels={filtered.Changed} distinct={distinct} viewportShare={(daylight.Screen.z - daylight.Screen.x) * (daylight.Screen.w - daylight.Screen.y):F3} vibeLift={vignette.Lift} specLift={filtered.Lift}"));
            Need(vignette.Changed > 2500 && filtered.Changed > 2500 && distinct > 150,
                "both modes project real light, with distinguishable radiance at soft edges");

            HarborSceneLooks.SetFarmTime(9.4f * 60f);
            var morning = CompareWindow(ReadWindow(WindowLightMode.Off), ReadWindow(WindowLightMode.Spec));
            HarborSceneLooks.SetFarmTime(16.2f * 60f);
            game.World.Frame(game.Player.position, true);
            var afternoon = CompareWindow(ReadWindow(WindowLightMode.Off), ReadWindow(WindowLightMode.Spec, "CottageWindow-Late"));
            float shift = Mathf.Abs(morning.CenterX - afternoon.CenterX);
            Need(morning.Changed > 1600 && afternoon.Changed > 1600 && shift > 34,
                "the window footprint travels visibly between morning and afternoon");

            HarborSceneLooks.SetFarmTime(13f * 60f);
            HarborSceneLooks.SetRain(true);
            var cloud = CompareWindow(ReadWindow(WindowLightMode.Off), ReadWindow(WindowLightMode.Spec));
            Need(cloud.Lift < filtered.Lift * .40 && cloud.Lift > 0,
                "rain keeps ambient spill and dims direct window light");
            HarborSceneLooks.SetRain(false);

            light.Mode = WindowLightMode.Spec;
            Need(light.TryGetFrame(eye, out daylight), "clear noon returns the same projection");
            Vector2 pane = new(daylight.Aperture.x - .44f, daylight.Aperture.y - .18f);
            float depth = pane.y / -daylight.Lean.y;
            var ray = new Vector3(daylight.Lean.x, daylight.Lean.y, -1);
            var origin = new Vector3(pane.x, pane.y, daylight.Aperture.z);
            var floor = room.ToWorld(origin + ray * depth);
            var mask = room.ToWorld(new Vector3(pane.x, 0, daylight.Aperture.z) +
                new Vector3(ray.x, 0, ray.z) * (depth * .44f));
            var sample = eye.WorldToScreenPoint(floor);
            float unblocked = WindowSample(spec, baseline, sample);
            light.SetFarmer(mask);
            var blocked = ReadWindow(WindowLightMode.Spec);
            float shaded = WindowSample(blocked, baseline, sample);
            light.SetFarmer(game.Player.position);
            Debug.Log(FormattableString.Invariant(
                $"SPROUT_WINDOW_OCCLUSION clear={unblocked:F2} shaded={shaded:F2}"));
            Need(unblocked > 5 && shaded < unblocked * .64f,
                "the same visible floor pixels receive less window light behind the character proxy");

            game.OpenLookMenu();
            yield return ClickVisible("小屋窗光");
            Need(light.Mode == WindowLightMode.Off, "the graphics panel can disable window light");
            yield return ClickVisible("小屋窗光");
            Need(light.Mode == WindowLightMode.Spec, "the graphics panel restores the preferred mode");
            game.Hud.Close();
            if (HarborGame.Flag("-harbor-window-timing")) yield return TimeWindowLight(light);

            HarborSceneLooks.SetFarmTime(22 * 60);
            var closed = CompareWindow(ReadWindow(WindowLightMode.Off), ReadWindow(WindowLightMode.Spec));
            Need(closed.Changed == 0, "window light yields to the room lamp at night");
            game.Warp(room.Entry);
            game.Player.rotation = Quaternion.Euler(0, 180, 0);
            Need(game.Interact() && !room.Active, "exit via the normal doorway");
            HarborSceneLooks.SetFarmTime(13 * 60);
            var outside = CompareWindow(ReadWindow(WindowLightMode.Off), ReadWindow(WindowLightMode.Spec));
            Need(outside.Changed == 0, "viewport effect stays inside the cottage");
            Debug.Log(FormattableString.Invariant(
                $"SPROUT_WINDOW_ROUTE shiftPx={shift:F1} rainLift={cloud.Lift} nightChanged={closed.Changed} exteriorChanged={outside.Changed} furniture=true option=true"));
        }

        Color32[] ReadWindow(WindowLightMode mode, string still = null)
        {
            game.World.Cottage.WindowLight.Mode = mode;
            var eye = game.World.View;
            int width = Screen.width, height = Screen.height;
            var target = RenderTexture.GetTemporary(width, height, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            var previous = RenderTexture.active;
            var pixels = new Texture2D(width, height, TextureFormat.RGBA32, false, false);
            try
            {
                var request = new UniversalRenderPipeline.SingleCameraRequest { destination = target };
                Need(RenderPipeline.SupportsRenderRequest(eye, request), "URP camera readback unavailable");
                RenderPipeline.SubmitRenderRequest(eye, request);
                RenderTexture.active = target;
                pixels.ReadPixels(new Rect(0, 0, width, height), 0, 0, false);
                if (still != null && CaptureRequested(still)) SavePlayerPicture(still, pixels, true);
                return pixels.GetPixels32();
            }
            finally
            {
                Destroy(pixels);
                RenderTexture.active = previous;
                RenderTexture.ReleaseTemporary(target);
            }
        }

        WindowDifference CompareWindow(Color32[] baseFrame, Color32[] current)
        {
            int changed = 0;
            long amount = 0, center = 0;
            for (int i = 0; i < current.Length; i++)
            {
                int delta = WindowLuma(current[i]) - WindowLuma(baseFrame[i]);
                if (Mathf.Abs(delta) < 4) continue;
                changed++;
                if (delta <= 0) continue;
                amount += delta;
                center += (long)delta * (i % Screen.width);
            }
            return new WindowDifference(changed, amount, amount == 0 ? 0 : center / (float)amount);
        }

        float WindowSample(Color32[] current, Color32[] baseline, Vector3 at)
        {
            int x = Mathf.Clamp(Mathf.RoundToInt(at.x), 4, Screen.width - 5);
            int y = Mathf.Clamp(Mathf.RoundToInt(at.y), 4, Screen.height - 5);
            float sum = 0;
            for (int dy = -3; dy <= 3; dy++)
            for (int dx = -3; dx <= 3; dx++)
            {
                int i = (y + dy) * Screen.width + x + dx;
                sum += WindowLuma(current[i]) - WindowLuma(baseline[i]);
            }
            return sum / 49;
        }

        static int WindowLuma(Color32 pixel) => (54 * pixel.r + 183 * pixel.g + 19 * pixel.b) >> 8;

        IEnumerator TimeWindowLight(HarborWindowLight light)
        {
            var timing = new FrameTiming[1];
            var modes = new[] { WindowLightMode.Off, WindowLightMode.Vibe, WindowLightMode.Spec };
            int savedRate = Application.targetFrameRate;
            Application.targetFrameRate = -1;
            try
            {
                for (int round = 0; round < 3; round++)
                for (int mode = 0; mode < modes.Length; mode++)
                {
                    light.Mode = modes[(mode + round) % modes.Length];
                    for (int i = 0; i < 14; i++) { FrameTimingManager.CaptureFrameTimings(); yield return null; }
                    ulong stamp = FrameTimingManager.GetLatestTimings(1, timing) == 0 ? 0 : timing[0].frameStartTimestamp;
                    var values = new double[23];
                    int good = 0;
                    for (int i = 0; i < 70 && good < values.Length; i++)
                    {
                        FrameTimingManager.CaptureFrameTimings();
                        yield return null;
                        if (FrameTimingManager.GetLatestTimings(1, timing) == 0 ||
                            timing[0].frameStartTimestamp <= stamp || !double.IsFinite(timing[0].gpuFrameTime) ||
                            timing[0].gpuFrameTime <= 0) continue;
                        stamp = timing[0].frameStartTimestamp;
                        values[good++] = timing[0].gpuFrameTime;
                    }
                    if (good < 5)
                    {
                        Debug.Log($"SPROUT_WINDOW_GPU_UNAVAILABLE samples={good}");
                        TimeWindowReadback(light);
                        yield break;
                    }
                    Array.Sort(values, 0, good);
                    double median = values[good / 2];
                    Debug.Log(FormattableString.Invariant(
                        $"SPROUT_WINDOW_GPU mode={light.Mode} round={round + 1} samples={good} medianMs={median:F3}"));
                }
            }
            finally
            {
                light.Mode = WindowLightMode.Spec;
                Application.targetFrameRate = savedRate;
            }
        }

        void TimeWindowReadback(HarborWindowLight light)
        {
            var eye = game.World.View;
            int width = Screen.width, height = Screen.height;
            var target = RenderTexture.GetTemporary(width, height, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            var previous = RenderTexture.active;
            var texel = new Texture2D(1, 1, TextureFormat.RGBA32, false, false);
            var request = new UniversalRenderPipeline.SingleCameraRequest { destination = target };
            var pixel = new Rect(width / 2, height / 2, 1, 1);
            var clock = new System.Diagnostics.Stopwatch();
            var modes = new[] { WindowLightMode.Off, WindowLightMode.Vibe, WindowLightMode.Spec };
            var samples = new double[15];
            try
            {
                for (int round = 0; round < 4; round++)
                for (int order = 0; order < modes.Length; order++)
                {
                    light.Mode = modes[(round + (round % 2 == 0 ? order : modes.Length - order)) % modes.Length];
                    for (int i = 0; i < 5; i++) Render();
                    for (int i = 0; i < samples.Length; i++)
                    {
                        clock.Restart();
                        Render();
                        clock.Stop();
                        samples[i] = clock.Elapsed.TotalMilliseconds;
                    }
                    Array.Sort(samples);
                    Debug.Log(FormattableString.Invariant(
                        $"SPROUT_WINDOW_READBACK mode={light.Mode} round={round + 1} samples={samples.Length} medianMs={samples[samples.Length / 2]:F3}"));
                }
            }
            finally
            {
                Destroy(texel);
                RenderTexture.active = previous;
                RenderTexture.ReleaseTemporary(target);
            }

            void Render()
            {
                RenderPipeline.SubmitRenderRequest(eye, request);
                RenderTexture.active = target;
                texel.ReadPixels(pixel, 0, 0, false);
            }
        }
    }
}
