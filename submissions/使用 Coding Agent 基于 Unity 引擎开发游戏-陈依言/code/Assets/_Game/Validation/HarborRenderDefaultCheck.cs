using System.Collections;
using System.Collections.Generic;
using System.IO;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.UI;

namespace SproutHarbor
{
    internal static class HarborRenderDefaultCheck
    {
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void StartCheck()
        {
            if (!HarborGame.Flag("-harbor-render-defaults-check")) return;
            var game = UnityEngine.Object.FindFirstObjectByType<HarborGame>();
            if (game && game.World != null) game.StartCoroutine(Check(game));
            else Fail("The garden did not initialize");
        }

        static bool CheckFeatures(HarborGame game, string expectedLook, string phase)
        {
            var world = game.World;
            var camera = world.View.GetUniversalAdditionalCameraData();
            var pipeline = GraphicsSettings.currentRenderPipeline as UniversalRenderPipelineAsset;
            var grade = world.View.GetComponent<Volume>();
            var look = HarborSceneLooks.Current;
            var features = new (string name, bool active)[]
            {
                ("PC and native render scale", QualitySettings.names[QualitySettings.GetQualityLevel()] == "PC" &&
                    pipeline && pipeline.renderScale == 1f),
                ("4096 shadow atlas and soft shadow cascades", pipeline && pipeline.mainLightShadowmapResolution == 4096 &&
                    pipeline.shadowCascadeCount == 4 && pipeline.supportsSoftShadows),
                ("advanced scene look", look.id == expectedLook && HarborLighting.Stylized),
                ("color grade and post processing", grade && grade.enabled && camera.renderPostProcessing),
                ("detailed brass and glass", look.metalReflection > 0 && look.glassReflection > 0),
                ("high SMAA", camera.antialiasing == AntialiasingMode.SubpixelMorphologicalAntiAliasing &&
                    camera.antialiasingQuality == AntialiasingQuality.High),
                ("main light treatment", HarborSceneLooks.LightTreatment == HarborLightTreatment.Spec),
                ("foreground and character lines and finish", world.Foreground.Enabled &&
                    world.CharacterLines.Mode == CharacterLineMode.Spec && game.CharacterFinish == CharacterFinishMode.Spec),
                ("ground and environment occlusion", world.GroundContact.Mode == GroundContactMode.Spec &&
                    game.AmbientOcclusionEnabled),
                ("night lamps and shade", world.PracticalLights.Mode == HarborPracticalMode.Vibe &&
                    world.ShelterLight.Mode == ShelterLightMode.Spec),
                ("winter accumulation", world.WinterSurface.Mode == WinterSurfaceMode.Spec &&
                    world.WinterSurface.RoofVisible == world.WinterSurface.Covered),
                ("selective night glow", world.NightGlow.Mode == HarborGlowMode.Spec &&
                    world.NightGlow.Sources.Count >= 3),
                ("river mist and reflections", world.RiverMist.Mode == RiverMistMode.Spec &&
                    world.ShoreReflection.Mode == ShoreReflectionMode.Spec),
                ("detailed trees, ground and grass", world.Orchard.Mode == HarborOrchard.DefaultMode &&
                    world.Orchard.Grove == GroveMode.Sprays && world.Bank.Mode == BankMode.Spec &&
                    game.WorkshopMaterials && world.MeadowGrass.Mode == MeadowGrassMode.Layered)
            };
            foreach (var feature in features)
            {
                if (feature.active) continue;
                Fail(phase + ": " + feature.name);
                return false;
            }
            return true;
        }

        static IEnumerator Check(HarborGame game)
        {
            if (!CheckFeatures(game, "storybook", "startup")) yield break;
            if (HarborGame.Flag("-harbor-winter-preview") &&
                (game.State.day != FarmCalendar.FirstDayOfWinter + 2 || !game.World.WinterSurface.Covered))
            {
                Fail("Winter preview did not open on the snow-covered third day");
                yield break;
            }
            string folder = HarborGame.Arg("-harbor-stills");
            var rendered = new WaitForEndOfFrame();
            yield return rendered;
            if (Screen.width != 1600 || Screen.height != 900)
            {
                Fail("Use a 1600x900 player window");
                yield break;
            }
            if (folder != null)
            {
                Directory.CreateDirectory(folder);
                if (!SavePicture(game.World.View, folder, "Default-Farm")) yield break;
            }

            game.SelectSceneLook("wuthering", remember: false);
            game.ToggleAmbientOcclusion();
            game.ToggleCharacterLines();
            game.ToggleGroundContact();
            game.ToggleCharacterFinish();
            game.ToggleShelterLight();
            game.ToggleWorkshopMaterials();
            game.ToggleRiverMist();
            game.ToggleMeadowGrass();
            game.ToggleShoreReflection();
            game.ToggleNightLights();
            game.ToggleNightGlow();
            game.ToggleWinterSurface();
            game.CycleEdgeStability();
            game.CycleLightTreatment();
            game.ToggleForegroundFade();
            var world = game.World;
            world.Orchard.SetMode(0);
            HarborLighting.Apply(false);

            game.OpenLookMenu();
            var reset = GameObject.Find("恢复精细画质");
            if (!reset || !reset.TryGetComponent<Button>(out var button) || !button.IsInteractable())
            {
                Fail("The detailed rendering button is unavailable");
                yield break;
            }
            button.onClick.Invoke();
            if (!CheckFeatures(game, "wuthering", "restored")) yield break;
            Debug.Log("SPROUT_RENDER_RESTORE_VERIFIED look=wuthering aa=High features=true");
            game.SelectSceneLook("storybook", remember: false);
            game.Hud.Close();

            var camera = world.View.GetUniversalAdditionalCameraData();
            var pipeline = (UniversalRenderPipelineAsset)GraphicsSettings.currentRenderPipeline;
            world.SetZoom(3.80f);
            game.Warp(new Vector3(6.51f, 0, .62f));
            Application.targetFrameRate = -1;
            var timings = new FrameTiming[1];
            var gpuTimes = new List<double>(64);
            ulong lastTimestamp = 0;
            for (int i = 0; i < 96; i++)
            {
                FrameTimingManager.CaptureFrameTimings();
                yield return rendered;
                if (i < 32 || FrameTimingManager.GetLatestTimings(1, timings) == 0) continue;
                var timing = timings[0];
                if (timing.frameStartTimestamp <= lastTimestamp ||
                    !double.IsFinite(timing.gpuFrameTime) || timing.gpuFrameTime <= 0) continue;
                lastTimestamp = timing.frameStartTimestamp;
                gpuTimes.Add(timing.gpuFrameTime);
            }

            var mirror = world.ShoreReflection.Target;
            if (!mirror || mirror.width != 600 || mirror.height != 338 || world.ShoreReflection.Captures == 0)
            {
                Fail("The main camera did not produce the fine shore reflection");
                yield break;
            }

            if (folder != null && !SavePicture(world.View, folder, "Default-Bank")) yield break;
            gpuTimes.Sort();
            double gpuMedian = gpuTimes.Count > 0 ? gpuTimes[gpuTimes.Count / 2] : double.NaN;
            string gpu = gpuMedian.ToString("F2", System.Globalization.CultureInfo.InvariantCulture);
            Debug.Log($"SPROUT_RENDER_DEFAULTS_VERIFIED look={HarborSceneLooks.Current.id} aa={camera.antialiasingQuality} " +
                $"shadow={pipeline.mainLightShadowmapResolution} mirror={mirror.width}x{mirror.height} gpuFrames={gpuTimes.Count} gpuMs={gpu} " +
                $"screen={Screen.width}x{Screen.height} device={SystemInfo.graphicsDeviceName}");
            Application.Quit(0);
        }

        static bool SavePicture(Camera eye, string folder, string name)
        {
            int width = Screen.width, height = Screen.height;
            var target = RenderTexture.GetTemporary(width, height, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            var previous = RenderTexture.active;
            var image = new Texture2D(width, height, TextureFormat.RGBA32, false);
            try
            {
                var request = new RenderPipeline.StandardRequest { destination = target };
                if (!RenderPipeline.SupportsRenderRequest(eye, request))
                {
                    Fail("The game camera could not render " + name);
                    return false;
                }
                RenderPipeline.SubmitRenderRequest(eye, request);
                RenderTexture.active = target;
                image.ReadPixels(new Rect(0, 0, width, height), 0, 0, false);
                File.WriteAllBytes(Path.Combine(folder, name + ".jpg"), image.EncodeToJPG(92));
                return true;
            }
            finally
            {
                RenderTexture.active = previous;
                RenderTexture.ReleaseTemporary(target);
                UnityEngine.Object.Destroy(image);
            }
        }

        static void Fail(string feature)
        {
            Debug.LogError("SPROUT_RENDER_DEFAULTS_FAIL " + feature);
            Application.Quit(2);
        }
    }
}
