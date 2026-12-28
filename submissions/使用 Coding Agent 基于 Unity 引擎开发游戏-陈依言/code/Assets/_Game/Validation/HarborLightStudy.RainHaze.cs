using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Text;
using UnityEngine;
using UnityEngine.Rendering;

namespace SproutHarbor
{
    internal sealed partial class HarborLightStudy
    {
        enum RainFog { Legacy, Thinned, GroundRelative, Disabled }

        const float ThinFogGain = .55f;
        static readonly RainFog[] RainViews = { RainFog.Legacy, RainFog.Thinned, RainFog.GroundRelative };
        RainFog rainFog;

        IEnumerator RunRainHazeStudy()
        {
            PrepareStudy();
            var farm = game.State;
            var strawberry = farm.Definition("strawberry");
            farm.Item(strawberry.id).seeds = 2;
            foreach (int bed in new[] { 0, 1 })
                Require(farm.Tend(bed, GardenTool.Seed, strawberry, out _) &&
                    farm.Tend(bed, GardenTool.Water, strawberry, out _), "Could not prepare the wet seedlings");
            farm.Sleep();
            game.World.Refresh(farm);
            Require(farm.IsRainy && game.World.RainVisible, "Expected the first summer shower");
            HarborSceneLooks.SetLightTreatment(HarborLightTreatment.Spec);
            Require(game.SelectSceneLook("wuthering", false), "Missing the coastal look");
            GameObject.Find("Harbor HUD").GetComponent<Canvas>().enabled = false;

            QualitySettings.vSyncCount = 0;
            Application.targetFrameRate = -1;
            OnDemandRendering.renderFrameInterval = 1;
            var exposure = new StringBuilder("view,candidate,camera,frame,ground_mix_pct,behind_8m_mix_pct,luma_mean_abs_change,changed_px\n");
            var performance = new StringBuilder("view,pair,order,candidate,valid_frames,median_gpu_ms,median_cpu_ms\n");

            // Override the existing material constants only for the controlled A/B/C
            // captures. User-facing lighting and weather continue through the usual callback.
            RenderPipelineManager.beginCameraRendering += ApplyStudyHaze;
            var target = RenderTexture.GetTemporary(Screen.width, Screen.height, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            var reader = new Texture2D(target.width, target.height, TextureFormat.RGBA32, false);
            try
            {
                foreach (var key in new[] { "porch", "farm", "river" })
                {
                    StageRainView(key);
                    int frame = Time.frameCount;
                    rainFog = RainFog.Disabled;
                    var reference = ReadFrame(target, reader);
                    foreach (var candidate in RainViews)
                    {
                        rainFog = candidate;
                        var shot = ReadFrame(target, reader, $"{key}-{FogLabel(candidate)}");
                        AppendFogSample(exposure, key, "normal", shot, reference);
                    }

                    if (key == "farm")
                    {
                        float original = FogMix(HarborSceneLooks.CameraDepthHaze, CentreGroundDepth());
                        float newFar = FogMix(Shader.GetGlobalVector(HarborSceneLooks.AerialHaze), CentreGroundDepth() + 8f);
                        var position = eye.transform.position;
                        eye.transform.position -= eye.transform.forward * 4f;
                        rainFog = RainFog.Disabled;
                        var movedReference = ReadFrame(target, reader);
                        foreach (var mode in new[] { RainFog.Legacy, RainFog.GroundRelative })
                        {
                            rainFog = mode;
                            var moved = ReadFrame(target, reader);
                            AppendFogSample(exposure, key, "back-4m", moved, movedReference);
                        }
                        float movedOld = FogMix(HarborSceneLooks.CameraDepthHaze, CentreGroundDepth());
                        var movedFog = Shader.GetGlobalVector(HarborSceneLooks.AerialHaze);
                        Require(Mathf.Abs(movedOld - original) > .04f, "The camera retraction did not reproduce the old fog drift");
                        Require(FogMix(movedFog, CentreGroundDepth()) < .001f &&
                            Mathf.Abs(FogMix(movedFog, CentreGroundDepth() + 8f) - newFar) < .0001f,
                            "Ground-relative fog changed after a move along the lens axis");
                        eye.transform.position = position;
                        Debug.Log(FormattableString.Invariant($"SPROUT_RAIN_HAZE_DOLLY oldBefore={original:F4} oldAfter={movedOld:F4} near=0 far={newFar:F4} retreat=4"));
                    }
                    Require(Time.frameCount == frame, "The controlled rain comparison advanced a frame");
                }

                File.WriteAllText(Path.Combine(path, "rain-frames.csv"), exposure.ToString());

                var timingBuffer = new FrameTiming[1];
                foreach (var key in new[] { "farm", "river" })
                {
                    StageRainView(key);
                    for (int pair = 0; pair < 6; pair++)
                    for (int order = 0; order < 2; order++)
                    {
                        rainFog = (pair + order) % 2 == 0 ? RainFog.Legacy : RainFog.GroundRelative;
                        for (int i = 0; i < Warmup; i++)
                        {
                            FrameTimingManager.CaptureFrameTimings();
                            yield return null;
                        }

                        ulong stamp = FrameTimingManager.GetLatestTimings(1, timingBuffer) != 0 ? timingBuffer[0].frameStartTimestamp : 0;
                        var gpu = new List<double>(Samples);
                        var cpu = new List<double>(Samples);
                        for (int i = 0; i < Samples; i++)
                        {
                            FrameTimingManager.CaptureFrameTimings();
                            yield return null;
                            if (FrameTimingManager.GetLatestTimings(1, timingBuffer) == 0) continue;
                            var timing = timingBuffer[0];
                            if (timing.frameStartTimestamp <= stamp || !double.IsFinite(timing.gpuFrameTime) || timing.gpuFrameTime <= 0) continue;
                            stamp = timing.frameStartTimestamp;
                            gpu.Add(timing.gpuFrameTime);
                            cpu.Add(timing.cpuFrameTime);
                        }
                        Require(gpu.Count >= 24, "Not enough distinct GPU samples for " + key);
                        performance.AppendLine(FormattableString.Invariant($"{key},{pair+1},{order+1},{FogLabel(rainFog)},{gpu.Count},{Median(gpu):F4},{Median(cpu):F4}"));
                    }
                }
                File.WriteAllText(Path.Combine(path, "rain-timings.csv"), performance.ToString());
                Debug.Log($"SPROUT_RAIN_HAZE_DEVICE gpu={SystemInfo.graphicsDeviceName} api={SystemInfo.graphicsDeviceType}");
            }
            finally
            {
                RenderPipelineManager.beginCameraRendering -= ApplyStudyHaze;
                RenderTexture.ReleaseTemporary(target);
                Destroy(reader);
            }
        }

        void ApplyStudyHaze(ScriptableRenderContext context, Camera camera)
        {
            if (camera != eye || rainFog == RainFog.GroundRelative) return;
            var haze = HarborSceneLooks.CameraDepthHaze;
            if (rainFog == RainFog.Thinned) haze.z *= ThinFogGain;
            else if (rainFog == RainFog.Disabled) haze.z = 0f;
            Shader.SetGlobalVector(HarborSceneLooks.AerialHaze, haze);
        }

        void StageRainView(string key)
        {
            if (key == "porch")
            {
                var step = game.World.TrailWater.Center("cottage");
                game.Warp(step + Vector3.back * .20f);
                FrameSubject(step + Vector3.up * .51f, new Vector3(.65f, .96f, -1f), 1.77f);
                game.Player.rotation = Quaternion.Euler(0, 146, 0);
            }
            else if (key == "river")
            {
                FrameSubject(new Vector3(8.75f, 0, 1.1f), new Vector3(0, 12, -15), 3.65f);
            }
            else
            {
                game.Warp(HarborWorld.Center(4) + Vector3.left * .8f);
                game.Player.rotation = Quaternion.Euler(0, 85, 0);
                FrameFarm();
            }
            game.World.Target(-1, false);
        }

        float CentreGroundDepth() => eye.transform.position.y / -eye.transform.forward.y;

        static float FogMix(Vector4 fog, float depth) =>
            Mathf.SmoothStep(0f, 1f, (depth - fog.x) * fog.y) * fog.z;

        void AppendFogSample(StringBuilder output, string view, string camera, Color32[] pixels, Color32[] reference)
        {
            long total = 0;
            int changed = 0;
            for (int i = 0; i < pixels.Length; i++)
            {
                int difference = Math.Abs(Luma(pixels[i]) - Luma(reference[i]));
                total += difference;
                if (difference >= 500) changed++;
            }
            var fog = Shader.GetGlobalVector(HarborSceneLooks.AerialHaze);
            float depth = CentreGroundDepth();
            output.AppendLine(FormattableString.Invariant($"{view},{FogLabel(rainFog)},{camera},{Time.frameCount},{100f*FogMix(fog,depth):F2},{100f*FogMix(fog,depth+8f):F2},{total/(100.0*pixels.Length):F3},{changed}"));
        }

        static string FogLabel(RainFog mode) => mode switch
        {
            RainFog.Legacy => "legacy",
            RainFog.Thinned => "thinned",
            RainFog.GroundRelative => "ground-relative",
            _ => "disabled"
        };
    }
}
