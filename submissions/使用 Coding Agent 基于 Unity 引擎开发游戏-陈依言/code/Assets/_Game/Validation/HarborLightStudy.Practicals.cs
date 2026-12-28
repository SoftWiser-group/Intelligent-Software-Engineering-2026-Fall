using System;
using System.Collections;
using System.IO;
using System.Linq;
using System.Text;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.UI;

namespace SproutHarbor
{
    internal sealed partial class HarborLightStudy
    {
        static readonly HarborPracticalMode[] PracticalModes =
            { HarborPracticalMode.Off, HarborPracticalMode.Vibe, HarborPracticalMode.Spec };

        IEnumerator RunPracticalStudy()
        {
            PrepareStudy();
            HarborLighting.Apply(true);
            game.SelectSceneLook("storybook", false);
            HarborSceneLooks.SetLightTreatment(HarborLightTreatment.Spec);
            HarborSceneLooks.SetRelief(true);
            game.SetWorkshopMaterials(true);
            game.World.GroundContact.Select(GroundContactMode.Spec);
            game.World.ShelterLight.Select(ShelterLightMode.Spec);
            game.SetEdgeStability(EdgeStabilityMode.Spec);
            var practicals = game.World.PracticalLights;
            practicals.Mode = HarborPracticalMode.Spec;
            game.Hud.Open(ScreenPanel.SceneLooks);
            GameObject.Find("夜间灯光").GetComponent<Button>().onClick.Invoke();
            Require(!game.NightLightsEnabled, "The graphics menu did not turn off the fixtures");
            GameObject.Find("夜间灯光").GetComponent<Button>().onClick.Invoke();
            Require(practicals.Mode == HarborPracticalMode.Vibe, "The graphics menu did not restore the shipped fixture treatment");
            game.Hud.Close();
            GameObject.Find("Harbor HUD").GetComponent<Canvas>().enabled = false;

            var lights = game.GetComponentsInChildren<Light>().Where(light => light.type == LightType.Spot).ToArray();
            Require(lights.Length == 2, $"Expected the two working lanterns, found {lights.Length}");
            var target = RenderTexture.GetTemporary(Screen.width, Screen.height, 24,
                RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            var reader = new Texture2D(target.width, target.height, TextureFormat.RGBA32, false);
            var frames = new StringBuilder("view,mode,rgb_changed_by_4,luma_gain_4,mean_luma_gain,peak_luma_gain\n");

            try
            {
                Weather(false);
                game.Warp(new Vector3(-4.46f, 0, .62f));
                game.Player.rotation = Quaternion.Euler(0, 166, 0);
                FrameFarm();
                HarborSceneLooks.SetFarmTime(12.5f * 60f);
                practicals.Mode = HarborPracticalMode.Spec;
                Require(lights.All(light => !light.enabled), "A lantern is active in daylight");
                var daytime = ReadFrame(target, reader, "farm-day");
                practicals.Mode = HarborPracticalMode.Off;
                var unlitDaytime = ReadFrame(target, reader);
                Require(CountChanged(daytime, unlitDaytime, 4) == 0, "Switching lights changed the daytime image");

                var haze = Shader.GetGlobalVector(HarborSceneLooks.AerialHaze);
                Shader.SetGlobalVector(HarborSceneLooks.AerialHaze, new Vector4(haze.x, haze.y, 0, 0));
                var beforeHaze = ReadFrame(target, reader, "farm-day-no-distance-haze");
                Shader.SetGlobalVector(HarborSceneLooks.AerialHaze, haze);
                int hazePixels = CountChanged(daytime, beforeHaze, 4);
                Require(hazePixels > 500, $"The distant color grading did not reach the farm view: {hazePixels}");
                Debug.Log($"SPROUT_PRACTICAL_DAY haze_pixels={hazePixels}");

                HarborSceneLooks.SetFarmTime(22 * 60);
                CapturePracticals("farm-clear", frames, target, reader);
                FrameSubject(new(-3.85f, .85f, 1.68f), new(.65f, .88f, -1.45f), 2.80f);
                CapturePracticals("porch-clear", frames, target, reader);
                Require(lights.All(light => light.enabled && light.shadows == LightShadows.Soft),
                    "Spec did not enable the shadow-casting fixtures");

                var porch = lights.First(light => light.transform.position.x < 0);
                VerifyLampShadow(porch, target, reader);

                game.Warp(new Vector3(5.46f, 0, 1.33f));
                game.Player.rotation = Quaternion.Euler(0, 150, 0);
                FrameSubject(new(4.87f, .83f, 2.25f), new(.65f, .88f, -1.45f), 2.7f);
                CapturePracticals("market-clear", frames, target, reader);

                Weather(true);
                FrameFarm();
                yield return null;
                CapturePracticals("farm-rain", frames, target, reader);
            }
            finally
            {
                practicals.Mode = HarborPracticalMode.Vibe;
                RenderTexture.ReleaseTemporary(target);
                Destroy(reader);
            }
            File.WriteAllText(Path.Combine(path, "practical-frames.csv"), frames.ToString());

            var measurement = MeasureFrames(PracticalModes, mode => practicals.Mode = mode, blocks: 2, startupFrames: 75);
            while (measurement.MoveNext()) yield return measurement.Current;
        }

        void CapturePracticals(string view, StringBuilder frames, RenderTexture target, Texture2D reader)
        {
            var practicals = game.World.PracticalLights;
            practicals.Mode = HarborPracticalMode.Off;
            var prior = ReadFrame(target, reader, view + "-off");
            Color32[] first = null;

            foreach (var mode in PracticalModes.Skip(1))
            {
                practicals.Mode = mode;
                var pixels = ReadFrame(target, reader, $"{view}-{mode.ToString().ToLowerInvariant()}");
                int brighter = 0, peak = 0;
                long sum = 0;
                for (int i = 0; i < pixels.Length; i++)
                {
                    int gain = Luma(pixels[i]) - Luma(prior[i]);
                    if (gain >= 400) brighter++;
                    peak = Math.Max(gain, peak);
                    sum += gain;
                }
                int changed = CountChanged(prior, pixels, 4);
                Require(brighter > 500, $"The {mode} fixtures did not visibly light {view}: {brighter}");
                var row = FormattableString.Invariant($"{view},{mode},{changed},{brighter},{sum / (100.0 * pixels.Length):F4},{peak / 100.0:F2}");
                frames.AppendLine(row);
                Debug.Log("SPROUT_PRACTICAL_FRAME " + row);
                if (first == null) first = pixels;
                else Require(CountChanged(first, pixels, 4) > 500, $"Both candidates look identical in {view}");
            }
        }

        void VerifyLampShadow(Light porch, RenderTexture target, Texture2D reader)
        {
            var caster = GameObject.CreatePrimitive(PrimitiveType.Cube);
            caster.name = "Night shadow verification";
            caster.transform.position = porch.transform.position + porch.transform.forward * .70f;
            caster.transform.localScale = new Vector3(.46f, .18f, .46f);
            var renderer = caster.GetComponent<MeshRenderer>();
            renderer.sharedMaterial = Resources.Load<Material>("HarborArt/Painted");
            renderer.shadowCastingMode = ShadowCastingMode.ShadowsOnly;
            float moonShadows = sun.shadowStrength;
            sun.shadowStrength = 0;
            try
            {
                caster.SetActive(false);
                var open = ReadFrame(target, reader);
                caster.SetActive(true);
                var blocked = ReadFrame(target, reader);
                int shadowed = 0;
                for (int i = 0; i < blocked.Length; i++)
                    if (Luma(open[i]) - Luma(blocked[i]) >= 400) shadowed++;
                Require(shadowed > 150, $"The cottage lamp did not cast a visible URP shadow: {shadowed}");
                Debug.Log($"SPROUT_PRACTICAL_SHADOW pixels={shadowed}");
            }
            finally
            {
                sun.shadowStrength = moonShadows;
                caster.SetActive(false);
                Destroy(caster);
            }
        }

        static int CountChanged(Color32[] a, Color32[] b, int threshold)
        {
            int changed = 0;
            for (int i = 0; i < a.Length; i++)
                if (ColorChanged(a[i], b[i], threshold)) changed++;
            return changed;
        }
    }
}
