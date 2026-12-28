using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.UI;

namespace SproutHarbor
{
    internal sealed partial class HarborLightStudy : MonoBehaviour
    {
        static readonly HarborLightTreatment[] Modes =
        {
            HarborLightTreatment.Original, HarborLightTreatment.Vibe, HarborLightTreatment.Spec
        };

        const float Clock = 2.25f;
        const int Warmup = 24, Samples = 64;
        readonly StringBuilder photos = new("view,weather,style,mode,frame,sun_elevation,sun_yaw,sun_intensity,shadow_strength,haze,mean_luma,changed_px,cast_shadow_px\n");
        readonly StringBuilder timings = new("weather,round,order,mode,valid_frames,median_gpu_ms,median_cpu_ms\n");
        HarborGame game;
        Camera eye;
        Light sun;
        string path;

        IEnumerator Start()
        {
            bool rainHaze = HarborGame.Flag("-harbor-rain-haze-study");
            bool planetLook = HarborGame.Flag("-harbor-planet-look-study");
            bool characterLines = HarborGame.Flag("-harbor-character-line-study");
            bool groundContact = HarborGame.Flag("-harbor-ground-study");
            bool edges = HarborGame.Flag("-harbor-edge-study");
            bool portraits = HarborGame.Flag("-harbor-portrait-study");
            bool grade = HarborGame.Flag("-harbor-grade-study");
            bool shelter = HarborGame.Flag("-harbor-shelter-study");
            bool workshop = HarborGame.Flag("-harbor-workshop-study");
            bool mist = HarborGame.Flag("-harbor-mist-study");
            bool terrain = HarborGame.Flag("-harbor-terrain-study");
            bool meadow = HarborGame.Flag("-harbor-meadow-study");
            bool shore = HarborGame.Flag("-harbor-shore-study");
            bool ambientOcclusion = HarborGame.Flag("-harbor-ao-study");
            bool glaze = HarborGame.Flag("-harbor-glaze-study");
            bool dayNight = HarborGame.Flag("-harbor-day-night-study");
            bool practicals = HarborGame.Flag("-harbor-night-light-study");
            bool glow = HarborGame.Flag("-harbor-glow-study");
            bool grove = HarborGame.Flag("-harbor-grove-study");
            bool bank = HarborGame.Flag("-harbor-bank-study");
            bool fishing = HarborGame.Flag("-harbor-fishing-study");
            bool landing = HarborGame.Flag("-harbor-river-landing-study");
            var study = glow ? RunGlowStudy() : landing ? RunRiverLandingStudy() : grade ? RunGradeStudy() : fishing ? RunFishingStudy() : bank ? RunBankStudy() : grove ? RunGroveStudy() : practicals ? RunPracticalStudy() : dayNight ? RunDayNightStudy() : glaze ? RunGlazeStudy() : ambientOcclusion ? RunAmbientOcclusionStudy() : shore ? RunShoreStudy() : meadow ? (HarborGame.Flag("-harbor-meadow-layout") ? RunMeadowLayout() : RunMeadowStudy()) : terrain ? RunTerrainStudy() : mist ? RunRiverMistStudy() : workshop ? RunWorkshopStudy() : shelter ? RunShelterStudy() : portraits ? RunPortraitStudy() : edges ? RunEdgeStudy() : groundContact ? RunGroundStudy() : characterLines ? RunCharacterLineStudy()
                : planetLook ? RunPlanetLookStudy() : rainHaze ? RunRainHazeStudy() : Run();
            while (true)
            {
                bool more;
                try { more = study.MoveNext(); }
                catch (Exception error)
                {
                    Debug.LogException(error);
                    Application.Quit(2);
                    break;
                }
                if (!more)
                {
                    if (glow)
                        Debug.Log($"SPROUT_NIGHT_GLOW_VERIFIED screen={Screen.width}x{Screen.height}");
                    else if (landing)
                        Debug.Log($"SPROUT_RIVER_LANDING_VERIFIED screen={Screen.width}x{Screen.height}");
                    else if (grade)
                        Debug.Log($"SPROUT_GRADE_VERIFIED screen={Screen.width}x{Screen.height}");
                    else if (fishing)
                        Debug.Log($"SPROUT_FISH_VERIFIED screen={Screen.width}x{Screen.height}");
                    else if (bank)
                        Debug.Log($"SPROUT_BANK_VERIFIED screen={Screen.width}x{Screen.height}");
                    else if (grove)
                        Debug.Log($"SPROUT_GROVE_VERIFIED screen={Screen.width}x{Screen.height}");
                    else if (practicals)
                        Debug.Log($"SPROUT_PRACTICAL_STUDY_VERIFIED screen={Screen.width}x{Screen.height}");
                    else if (dayNight)
                        Debug.Log($"SPROUT_DAY_NIGHT_VERIFIED screen={Screen.width}x{Screen.height}");
                    else if (glaze)
                        Debug.Log($"SPROUT_GLAZE_STUDY_VERIFIED screen={Screen.width}x{Screen.height}");
                    else if (ambientOcclusion)
                        Debug.Log($"SPROUT_AO_STUDY_VERIFIED screen={Screen.width}x{Screen.height}");
                    else if (shore)
                        Debug.Log($"SPROUT_SHORE_STUDY_VERIFIED screen={Screen.width}x{Screen.height}");
                    else if (meadow)
                        Debug.Log($"SPROUT_MEADOW_STUDY_VERIFIED screen={Screen.width}x{Screen.height}");
                    else if (terrain)
                        Debug.Log($"SPROUT_TERRAIN_STUDY_VERIFIED screen={Screen.width}x{Screen.height}");
                    else if (mist)
                        Debug.Log($"SPROUT_MIST_STUDY_VERIFIED screen={Screen.width}x{Screen.height}");
                    else if (workshop)
                        Debug.Log($"SPROUT_WORKSHOP_STUDY_VERIFIED screen={Screen.width}x{Screen.height}");
                    else if (shelter)
                        Debug.Log($"SPROUT_SHELTER_STUDY_VERIFIED screen={Screen.width}x{Screen.height}");
                    else if (portraits)
                        Debug.Log($"SPROUT_PORTRAIT_STUDY_VERIFIED screen={Screen.width}x{Screen.height}");
                    else if (edges)
                        Debug.Log($"SPROUT_EDGE_STUDY_VERIFIED screen={Screen.width}x{Screen.height}");
                    else if (groundContact)
                        Debug.Log($"SPROUT_GROUND_STUDY_VERIFIED screen={Screen.width}x{Screen.height}");
                    else if (characterLines)
                        Debug.Log($"SPROUT_CHARACTER_LINE_STUDY_VERIFIED screen={Screen.width}x{Screen.height}");
                    else if (planetLook)
                        Debug.Log($"SPROUT_PLANET_LOOK_STUDY_VERIFIED screen={Screen.width}x{Screen.height}");
                    else
                        Debug.Log(rainHaze ? $"SPROUT_RAIN_HAZE_STUDY_VERIFIED screen={Screen.width}x{Screen.height}"
                            : $"SPROUT_LIGHT_STUDY_VERIFIED screen={Screen.width}x{Screen.height} modes={Modes.Length}");
                    Application.Quit(0);
                    break;
                }
                yield return study.Current;
            }
        }

        static void RevealLookControl(RectTransform control)
        {
            Canvas.ForceUpdateCanvases();
            var scroll = control.GetComponentInParent<ScrollRect>();
            if (!scroll) return;
            float travel = scroll.content.rect.height - scroll.viewport.rect.height;
            if (travel <= 0f) return;
            var center = scroll.content.InverseTransformPoint(control.TransformPoint(control.rect.center));
            float offset = scroll.content.rect.yMax - center.y - scroll.viewport.rect.height * .5f;
            scroll.StopMovement();
            scroll.verticalNormalizedPosition = 1f - Mathf.Clamp01(offset / travel);
            Canvas.ForceUpdateCanvases();
        }

        void PrepareStudy()
        {
            Require(Screen.width == 1600 && Screen.height == 900, "Use a 1600x900 player window");
            path = HarborGame.Arg("-harbor-stills") ?? Path.Combine(Application.temporaryCachePath, "harbor-light-study");
            Directory.CreateDirectory(path);
            game = GetComponent<HarborGame>();
            Require(game.IsMarketSlice, "Use the in-memory market farm for the lighting comparison");
            eye = game.World.View;
            sun = RenderSettings.sun;
            game.enabled = false;
            Time.timeScale = 0;
            Shader.SetGlobalFloat("_HarborCrownClock", Clock);
            Shader.SetGlobalFloat("_HarborStudyClock", Clock);
            Shader.SetGlobalFloat(HarborSceneLooks.BorderSeconds, Clock);
            game.Warp(new Vector3(-1.86f, 0, -.79f));
            game.Player.rotation = Quaternion.Euler(0, 154, 0);
            game.World.Target(-1, false);
            game.World.Orchard.SetMode(2);
        }

        IEnumerator Run()
        {
            PrepareStudy();
            Weather(false);
            Require(game.SelectSceneLook("storybook", false), "Missing the default art style");
            FrameFarm();

            HarborSceneLooks.SetLightTreatment(HarborLightTreatment.Original);
            game.Hud.Open(ScreenPanel.SceneLooks);
            foreach (var expected in new[] { HarborLightTreatment.Vibe, HarborLightTreatment.Spec, HarborLightTreatment.Original })
            {
                yield return null;
                var row = FindObjectsByType<Button>(FindObjectsSortMode.None).Single(button => button.name == "光影");
                row.onClick.Invoke();
                Require(HarborSceneLooks.LightTreatment == expected, "The light menu did not cycle to " + expected);
            }
            game.Hud.Close();
            yield return null;
            var canvas = GameObject.Find("Harbor HUD").GetComponent<Canvas>();
            canvas.enabled = false;

            VerifyTransitions();
            var target = RenderTexture.GetTemporary(Screen.width, Screen.height, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            var reader = new Texture2D(target.width, target.height, TextureFormat.RGBA32, false);
            try
            {
                Weather(false);
                game.SelectSceneLook("storybook", false);
                CaptureSeries("farm-clear", "clear", target, reader);
                Weather(true);
                CaptureSeries("farm-rain", "rain", target, reader);
                Weather(false);
                game.SelectSceneLook("wuthering", false);
                CaptureSeries("coast-clear", "clear", target, reader);
            }
            finally
            {
                RenderTexture.ReleaseTemporary(target);
                Destroy(reader);
            }
            File.WriteAllText(Path.Combine(path, "frames.csv"), photos.ToString());

            game.SelectSceneLook("storybook", false);
            var measure = MeasureFrames(Modes, HarborSceneLooks.SetLightTreatment);
            while (measure.MoveNext()) yield return measure.Current;
        }

        IEnumerator MeasureFrames<T>(IReadOnlyList<T> modes, Action<T> select, int blocks = 1, int startupFrames = 0)
        {
            QualitySettings.vSyncCount = 0;
            Application.targetFrameRate = -1;
            OnDemandRendering.renderFrameInterval = 1;
            var frameTiming = new FrameTiming[1];
            foreach (bool wet in new[] { false, true })
            {
                Weather(wet);
                string weather = wet ? "rain" : "clear";
                for (int frame = 0; frame < startupFrames; frame++)
                {
                    FrameTimingManager.CaptureFrameTimings();
                    yield return null;
                }
                for (int round = 0; round < modes.Count * blocks; round++)
                for (int order = 0; order < modes.Count; order++)
                {
                    int offset = round / modes.Count % 2 == 0 ? order : modes.Count - order;
                    var mode = modes[(round + offset) % modes.Count];
                    select(mode);
                    for (int i = 0; i < Warmup; i++)
                    {
                        FrameTimingManager.CaptureFrameTimings();
                        yield return null;
                    }
                    ulong last = FrameTimingManager.GetLatestTimings(1, frameTiming) > 0 ? frameTiming[0].frameStartTimestamp : 0;
                    var gpu = new List<double>(Samples);
                    var cpu = new List<double>(Samples);
                    for (int i = 0; i < Samples; i++)
                    {
                        FrameTimingManager.CaptureFrameTimings();
                        yield return null;
                        if (FrameTimingManager.GetLatestTimings(1, frameTiming) == 0) continue;
                        var timing = frameTiming[0];
                        if (timing.frameStartTimestamp <= last || !double.IsFinite(timing.gpuFrameTime) || timing.gpuFrameTime <= 0) continue;
                        last = timing.frameStartTimestamp;
                        gpu.Add(timing.gpuFrameTime);
                        cpu.Add(timing.cpuFrameTime);
                    }
                    timings.AppendLine(FormattableString.Invariant($"{weather},{round+1},{order+1},{mode},{gpu.Count},{Median(gpu):F4},{Median(cpu):F4}"));
                }
            }
            var pipeline = (UniversalRenderPipelineAsset)GraphicsSettings.currentRenderPipeline;
            File.WriteAllText(Path.Combine(path, "timings.csv"), timings.ToString());
            File.WriteAllText(Path.Combine(path, "device.txt"),
                FormattableString.Invariant($"{SystemInfo.graphicsDeviceName}\n{SystemInfo.graphicsDeviceType}\n{Screen.width}x{Screen.height}\nUnity {Application.unityVersion}\nrenderScale={pipeline.renderScale:F2} msaa={pipeline.msaaSampleCount} shadowMap={pipeline.mainLightShadowmapResolution}\n"));
        }

        void Weather(bool wet)
        {
            // Adjacent summer dates keep foliage, plots, orchard mode and store opening stable.
            game.State.day = wet ? 29 : 30;
            game.World.Refresh(game.State);
            Require(game.World.RainVisible == wet, "Unexpected weather on the lighting comparison date");
        }

        void FrameFarm()
        {
            var angle = new Vector3(6.4f, 12.5f, -15f).normalized;
            var focus = new Vector3(-.13f, .84f, .65f);
            FrameSubject(focus, angle, 4.95f);
        }

        void FrameSubject(Vector3 subject, Vector3 angle, float size)
        {
            angle = angle.normalized;
            eye.transform.SetPositionAndRotation(subject + angle * 20f, Quaternion.LookRotation(-angle));
            eye.orthographicSize = size;
        }

        void VerifyTransitions()
        {
            foreach (var look in HarborSceneLooks.All)
            foreach (var mode in Modes)
            {
                HarborSceneLooks.SetLightTreatment(mode);
                HarborSceneLooks.SetRain(false);
                game.SelectSceneLook(look.id, false);
                var before = LightingSnapshot();
                float clearShadow = sun.shadowStrength;
                HarborSceneLooks.SetRain(true);
                var inRain = LightingSnapshot();
                Require(sun.shadowStrength < clearShadow, $"{mode} erased the clear/rain distinction in {look.id}");
                if (mode == HarborLightTreatment.Spec)
                    Require(sun.shadowStrength <= .42f, "Spec rain shadows exceeded their limit");
                game.SelectSceneLook(look.id == "storybook" ? "wuthering" : "storybook", false);
                game.SelectSceneLook(look.id, false);
                Require(inRain.SequenceEqual(LightingSnapshot()), $"{mode} changed rain lighting after changing styles");
                HarborSceneLooks.SetRain(false);
                Require(before.SequenceEqual(LightingSnapshot()), $"{mode} did not restore clear lighting");
            }
            Debug.Log($"SPROUT_LIGHT_TRANSITIONS cases={Modes.Length * HarborSceneLooks.All.Count} menu=cycle");
        }

        Vector4[] LightingSnapshot() => new Vector4[]
        {
            sun.transform.forward, sun.color, RenderSettings.ambientLight,
            new(sun.intensity, sun.shadowStrength, 0, 0),
            Shader.GetGlobalVector("_HarborLookBand"), Shader.GetGlobalVector(HarborSceneLooks.AerialHaze),
            Shader.GetGlobalVector("_HarborLookSurfaceLight"), Shader.GetGlobalVector("_HarborLookFinish"),
            Shader.GetGlobalVector("_HarborLookSkyFill"), Shader.GetGlobalVector("_HarborLookGroundFill"),
            Shader.GetGlobalVector("_HarborLookDaylight"), Shader.GetGlobalVector("_HarborLookRim")
        };

        void CaptureSeries(string key, string weather, RenderTexture target, Texture2D reader)
        {
            int frame = Time.frameCount;
            var shadows = sun.shadows;
            Require(shadows != LightShadows.None, "The native scene has no directional shadow pass");
            Color32[] original = null;
            foreach (var mode in Modes)
            {
                HarborSceneLooks.SetLightTreatment(mode);
                var pixels = ReadFrame(target, reader, key + "-" + mode.ToString().ToLowerInvariant());
                int shadowPixels = 0, changed = 0;
                long luma = 0;
                sun.shadows = LightShadows.None;
                Color32[] unshadowed;
                try { unshadowed = ReadFrame(target, reader); }
                finally { sun.shadows = shadows; }
                original ??= pixels;
                for (int i = 0; i < pixels.Length; i++)
                {
                    int value = Luma(pixels[i]);
                    luma += value;
                    if (Math.Abs(value - Luma(original[i])) >= 800) changed++;
                    if (Luma(unshadowed[i]) - value >= 800) shadowPixels++;
                }

                var direction = sun.transform.forward;
                var yaw = Mathf.Atan2(direction.x, direction.z) * Mathf.Rad2Deg;
                var elevation = Mathf.Asin(-direction.y) * Mathf.Rad2Deg;
                var haze = Shader.GetGlobalVector(HarborSceneLooks.AerialHaze).z;
                photos.AppendLine(FormattableString.Invariant($"{key},{weather},{HarborSceneLooks.Current.id},{mode},{frame},{elevation:F2},{yaw:F2},{sun.intensity:F4},{sun.shadowStrength:F4},{haze:F4},{luma/(100.0*pixels.Length):F2},{changed},{shadowPixels}"));
            }
            HarborSceneLooks.SetLightTreatment(HarborLightTreatment.Original);
            Require(original.SequenceEqual(ReadFrame(target, reader)), "Different pixels after returning to original lighting in " + key);
            Require(Time.frameCount == frame, "The comparison advanced simulation between shots");
        }

        Color32[] ReadFrame(RenderTexture target, Texture2D reader, string file = null,
            bool useCameraStack = false, RenderTexture display = null)
        {
            // The single-camera request bypasses URP's volume update on this renderer.
            object request = useCameraStack
                ? new RenderPipeline.StandardRequest {destination = target}
                : new UniversalRenderPipeline.SingleCameraRequest {destination = target};
            Require(RenderPipeline.SupportsRenderRequest(eye, request), "The scene camera cannot render a fixed comparison frame");
            RenderPipeline.SubmitRenderRequest(eye, request);
            var previous = RenderTexture.active;
            bool srgbWrite = GL.sRGBWrite;
            try
            {
                if (display)
                {
                    GL.sRGBWrite = QualitySettings.activeColorSpace == ColorSpace.Linear;
                    Graphics.Blit(target, display);
                }
                RenderTexture.active = display ? display : target;
                reader.ReadPixels(new Rect(0, 0, target.width, target.height), 0, 0, false);
                reader.Apply(false);
                if (file != null) File.WriteAllBytes(Path.Combine(path, file + ".jpg"), reader.EncodeToJPG(93));
                return reader.GetPixels32();
            }
            finally
            {
                RenderTexture.active = previous;
                if (display) GL.sRGBWrite = srgbWrite;
            }
        }

        static int Luma(Color32 pixel) => 21 * pixel.r + 72 * pixel.g + 7 * pixel.b;

        static double Median(List<double> values)
        {
            if (values.Count == 0) return double.NaN;
            values.Sort();
            return (values[(values.Count-1)/2] + values[values.Count/2]) * .5;
        }

        static void Require(bool condition, string message)
        {
            if (!condition) throw new InvalidOperationException(message);
        }
    }
}
