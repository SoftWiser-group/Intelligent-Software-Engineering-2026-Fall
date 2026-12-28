using System;
using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace SproutHarbor
{
    public sealed partial class HarborAcceptance
    {
        IEnumerator ProfileRainSurfaces()
        {
            const int pairs = 6, warmup = 14, samples = 48;
            var weather = game.GetComponentInChildren<HarborWeatherVisuals>();
            Need(game.State.IsRainy && weather && weather.Visible && game.State.Open, "rain timing requires the open market in a shower");
            var camera = game.World.View;
            var pose = camera.transform;
            var canvas = GameObject.Find("Harbor HUD").GetComponent<Canvas>();
            var position = pose.position;
            var rotation = pose.rotation;
            float zoom = camera.orthographicSize;
            bool originalGame = game.enabled, originalHUD = canvas.enabled, originalRunoff = weather.RunoffEnabled;
            var originalLook = HarborSceneLooks.Current.id;
            bool originalStyle = HarborLighting.Stylized;
            float originalRipple = Shader.GetGlobalFloat(HarborSceneLooks.RainRipple);
            float originalFurrow = Shader.GetGlobalFloat(HarborSceneLooks.WetFurrowDetail);
            float originalClock = Shader.GetGlobalFloat(RainStudyClock), originalCrown = Shader.GetGlobalFloat(RainStudyCrownClock);
            int originalCap = Application.targetFrameRate, originalVsync = QualitySettings.vSyncCount;
            int originalInterval = OnDemandRendering.renderFrameInterval;
            float originalScale = Time.timeScale;
            var frameTiming = new FrameTiming[1];
            var wallMs = new double[2];
            var gpuMs = new double[2];
            var gpuCount = new int[2];

            void Clock(int step)
            {
                float seconds = RainExposure + step / 60f;
                Shader.SetGlobalFloat(RainStudyClock, seconds);
                Shader.SetGlobalFloat(RainStudyCrownClock, seconds);
            }

            IEnumerator Measure(bool effects)
            {
                int slot = effects ? 1 : 0;
                Shader.SetGlobalFloat(HarborSceneLooks.RainRipple, slot);
                Shader.SetGlobalFloat(HarborSceneLooks.WetFurrowDetail, slot);
                weather.SetRunoff(effects);
                Clock(0);
                for (int frame = 0; frame < warmup; frame++)
                {
                    FrameTimingManager.CaptureFrameTimings();
                    yield return null;
                }

                // The driver can publish timings late or return the same frame several times.
                ulong previous = FrameTimingManager.GetLatestTimings(1, frameTiming) > 0 ? frameTiming[0].frameStartTimestamp : 0;
                int valid = 0;
                double total = 0;
                double start = Time.realtimeSinceStartupAsDouble;
                for (int frame = 0; frame < samples; frame++)
                {
                    Clock(frame);
                    FrameTimingManager.CaptureFrameTimings();
                    yield return null;
                    if (FrameTimingManager.GetLatestTimings(1, frameTiming) == 0) continue;
                    var timing = frameTiming[0];
                    if (timing.frameStartTimestamp <= previous || !(timing.gpuFrameTime > 0) || double.IsInfinity(timing.gpuFrameTime)) continue;
                    previous = timing.frameStartTimestamp;
                    total += timing.gpuFrameTime;
                    valid++;
                }
                wallMs[slot] = 1000.0 * (Time.realtimeSinceStartupAsDouble - start) / samples;
                gpuCount[slot] = valid;
                gpuMs[slot] = valid > 0 ? total / valid : double.NaN;
            }

            try
            {
                game.enabled = false;
                canvas.enabled = false;
                Time.timeScale = 0;
                QualitySettings.vSyncCount = 0;
                Application.targetFrameRate = -1;
                OnDemandRendering.renderFrameInterval = 1;
                Need(game.SelectSceneLook("wuthering", false), "missing coastal lighting for rain timing");
                var pipeline = (UniversalRenderPipelineAsset)GraphicsSettings.currentRenderPipeline;
                Debug.Log(FormattableString.Invariant($"SPROUT_RAIN_TIMING_DEVICE gpu={SystemInfo.graphicsDeviceName} api={SystemInfo.graphicsDeviceType} screen={Screen.width}x{Screen.height} scale={pipeline.renderScale:F2} msaa={pipeline.msaaSampleCount} pairs={pairs} warmup={warmup} frames={samples}"));
                foreach (string view in new[] { "bank", "market" })
                {
                    bool bank = view == "bank";
                    Vector3 focus = bank ? new Vector3(9, 0, 1.1f) : game.World.Awning.position + new Vector3(0, 1.20f, -.06f);
                    Vector3 offset = bank ? new Vector3(0, 12, -15) : new Vector3(.42f, .29f, -1) * 5;
                    pose.SetPositionAndRotation(focus + offset, Quaternion.LookRotation(-offset));
                    camera.orthographicSize = bank ? 3.65f : 1.85f;
                    var wallDifferences = new List<double>(pairs);
                    var gpuDifferences = new List<double>(pairs);
                    for (int pair = 0; pair < pairs; pair++)
                    {
                        bool firstOn = pair % 2 != 0;
                        yield return Measure(firstOn);
                        yield return Measure(!firstOn);
                        double wallDifference = wallMs[1] - wallMs[0], gpuDifference = gpuMs[1] - gpuMs[0];
                        wallDifferences.Add(wallDifference);
                        if (gpuCount[0] >= samples / 2 && gpuCount[1] >= samples / 2) gpuDifferences.Add(gpuDifference);
                        Debug.Log(FormattableString.Invariant($"SPROUT_RAIN_TIMING_PAIR view={view} pair={pair+1} firstOn={firstOn} wallOff={wallMs[0]:F4} wallOn={wallMs[1]:F4} wallDelta={wallDifference:F4} gpuOff={gpuMs[0]:F4} gpuOn={gpuMs[1]:F4} gpuDelta={gpuDifference:F4} gpuOffCount={gpuCount[0]} gpuOnCount={gpuCount[1]}"));
                    }
                    wallDifferences.Sort();
                    gpuDifferences.Sort();
                    Debug.Log(FormattableString.Invariant($"SPROUT_RAIN_TIMING_SUMMARY view={view} pairs={pairs} wallMedian={Median(wallDifferences):F4} wallMin={wallDifferences[0]:F4} wallMax={wallDifferences[pairs-1]:F4} gpuPairs={gpuDifferences.Count} gpuMedian={Median(gpuDifferences):F4} gpuMin={(gpuDifferences.Count>0?gpuDifferences[0]:double.NaN):F4} gpuMax={(gpuDifferences.Count>0?gpuDifferences[gpuDifferences.Count-1]:double.NaN):F4}"));
                }
            }
            finally
            {
                game.SelectSceneLook(originalLook, false);
                HarborLighting.Apply(originalStyle);
                Shader.SetGlobalFloat(HarborSceneLooks.RainRipple, originalRipple);
                Shader.SetGlobalFloat(HarborSceneLooks.WetFurrowDetail, originalFurrow);
                weather.SetRunoff(originalRunoff);
                Shader.SetGlobalFloat(RainStudyClock, originalClock);
                Shader.SetGlobalFloat(RainStudyCrownClock, originalCrown);
                pose.SetPositionAndRotation(position, rotation);
                camera.orthographicSize = zoom;
                Time.timeScale = originalScale;
                OnDemandRendering.renderFrameInterval = originalInterval;
                Application.targetFrameRate = originalCap;
                QualitySettings.vSyncCount = originalVsync;
                canvas.enabled = originalHUD;
                game.enabled = originalGame;
            }

            static double Median(List<double> sorted)
            {
                int count = sorted.Count;
                return count == 0 ? double.NaN : (sorted[(count - 1) / 2] + sorted[count / 2]) * .5;
            }
        }
    }
}
