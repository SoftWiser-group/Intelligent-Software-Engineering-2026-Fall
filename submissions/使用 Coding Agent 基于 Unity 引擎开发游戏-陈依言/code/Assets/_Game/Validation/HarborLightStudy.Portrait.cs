using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Text;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.Rendering;
using UnityEngine.UI;

namespace SproutHarbor
{
    internal sealed partial class HarborLightStudy
    {
        static readonly CharacterFinishMode[] FinishModes = { CharacterFinishMode.Original, CharacterFinishMode.Vibe, CharacterFinishMode.Spec };
        static readonly string[] PortraitNames = { "unmarked", "skin", "fiber", "cloth", "oil" };
        static readonly int PortraitProbe = Shader.PropertyToID("_HarborPortraitProbe");
        static readonly int SurfaceRelief = Shader.PropertyToID("_HarborLightRelief");
        readonly StringBuilder portraitMeasurements = new("view,mode,material,pixels,changed_rgb3,darker_luma3,brighter_luma3,mean_y,p10_y,p50_y,p90_y\n");

        sealed class PortraitRegion
        {
            internal readonly int[] levels = new int[256];
            internal int count, changed, darkened, brightened;
            internal long totalLuma;
        }

        IEnumerator RunPortraitStudy()
        {
            PrepareStudy();
            var world = game.World;
            HarborSceneLooks.SetLightTreatment(HarborLightTreatment.Spec);
            HarborSceneLooks.SetRelief(true);
            world.GroundContact.Select(GroundContactMode.Spec);
            game.SetCharacterFinish(CharacterFinishMode.Original);
            var pointer = new PointerEventData(EventSystem.current) { button = PointerEventData.InputButton.Left };
            var clicks = new List<RaycastResult>();
            game.Hud.Open(ScreenPanel.SceneLooks);
            foreach (var expected in new[] { CharacterFinishMode.Spec, CharacterFinishMode.Original })
            {
                yield return null;
                var row = GameObject.Find("角色材质")?.GetComponent<Button>();
                Require(row && row.interactable, "Missing character material control");
                var scroll = row.GetComponentInParent<ScrollRect>();
                if (scroll) scroll.verticalNormalizedPosition = 0;
                Canvas.ForceUpdateCanvases();
                var rect = (RectTransform)row.transform;
                pointer.position = RectTransformUtility.WorldToScreenPoint(null, rect.TransformPoint(rect.rect.center));
                EventSystem.current.RaycastAll(pointer, clicks);
                Require(clicks.Count > 0 && clicks[0].gameObject.GetComponentInParent<Button>() == row,
                    "The character material control is clipped");
                ExecuteEvents.ExecuteHierarchy(clicks[0].gameObject, pointer, ExecuteEvents.pointerClickHandler);
                Require(game.CharacterFinish == expected, "The shader did not follow the character material control");
            }
            game.Hud.Close();
            GameObject.Find("Harbor HUD").GetComponent<Canvas>().enabled = false;

            var target = RenderTexture.GetTemporary(Screen.width, Screen.height, 24,
                RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            var reader = new Texture2D(target.width, target.height, TextureFormat.RGBA32, false);
            float relief = Shader.GetGlobalFloat(SurfaceRelief);
            // The URP AO pattern changes on successive render requests. Keep the baked contact
            // field and weather light, and isolate the forward shading for pixel comparisons.
            Shader.SetGlobalFloat(SurfaceRelief, 0);
            try
            {
                var angle = new Vector3(.35f, .22f, -1f);
                var towardCamera = Vector3.ProjectOnPlane(angle, Vector3.up).normalized;
                Weather(false);
                game.Warp(new Vector3(-1.93f, 0, -.81f));
                game.Player.rotation = Quaternion.LookRotation(towardCamera);
                FrameSubject(game.Player.position + Vector3.up * 1.07f, angle, .84f);
                yield return null;

                var oldRotation = sun.transform.rotation;
                var oldDirection = Shader.GetGlobalVector("_HarborLookSunDirection");
                var key = (towardCamera + Vector3.up * .62f - eye.transform.right * .62f).normalized;
                var backlight = (-towardCamera + Vector3.up * .62f + eye.transform.right * .62f).normalized;
                try
                {
                    sun.transform.rotation = Quaternion.LookRotation(-key);
                    Shader.SetGlobalVector("_HarborLookSunDirection", key);
                    CapturePortrait("farmer-clear", target, reader, 1, 2, 3);

                    sun.transform.rotation = Quaternion.LookRotation(-backlight);
                    Shader.SetGlobalVector("_HarborLookSunDirection", backlight);
                    CapturePortrait("farmer-backlit", target, reader, 1, 2, 3);
                }
                finally
                {
                    sun.transform.rotation = oldRotation;
                    Shader.SetGlobalVector("_HarborLookSunDirection", oldDirection);
                }

                Weather(true);
                yield return null;
                CapturePortrait("farmer-rain", target, reader, 1, 2, 3, 4);
                game.Player.rotation *= Quaternion.Euler(0, 55, 0);
                yield return null;
                CapturePortrait("farmer-rain-turn", target, reader, 1, 2, 3, 4);
                if (HarborGame.Flag("-harbor-portrait-farmer-only"))
                {
                    File.WriteAllText(Path.Combine(path, "portrait-frames.csv"), portraitMeasurements.ToString());
                    yield break;
                }

                world.Aru.rotation = Quaternion.LookRotation(towardCamera);
                FrameSubject(world.Aru.position + Vector3.up * .80f, angle, .91f);
                yield return null;
                CapturePortrait("aru-rain", target, reader, 2, 3);

                Shader.SetGlobalFloat(SurfaceRelief, relief);
                world.CharacterLines.Select(CharacterLineMode.Spec);
                game.SetEdgeStability(EdgeStabilityMode.Spec);
                game.Warp(new Vector3(-1.86f, 0, -.79f));
                game.SelectSceneLook("storybook", false);
                FrameFarm();
                Weather(false);
                yield return null;
                ReadFrame(target, reader, "farm-daylight");
                Weather(true);
                yield return null;
                ReadFrame(target, reader, "farm-overcast");

                game.SelectSceneLook("wuthering", false);
                FrameSubject(new Vector3(4.66f, .85f, 2.47f), new Vector3(.65f, .67f, -1f), 2.13f);
                yield return null;
                ReadFrame(target, reader, "stall-overcast");
                Weather(false);
                yield return null;
                ReadFrame(target, reader, "stall-daylight");
            }
            finally
            {
                Shader.SetGlobalFloat(PortraitProbe, 0);
                Shader.SetGlobalFloat(SurfaceRelief, relief);
                RenderTexture.ReleaseTemporary(target);
                Destroy(reader);
            }

            File.WriteAllText(Path.Combine(path, "portrait-frames.csv"), portraitMeasurements.ToString());
            game.Warp(new Vector3(-1.86f, 0, -.79f));
            FrameFarm();
            var measure = MeasureFrames(FinishModes, game.SetCharacterFinish, blocks: 2, startupFrames: 80);
            while (measure.MoveNext()) yield return measure.Current;
        }

        void CapturePortrait(string view, RenderTexture target, Texture2D reader, params int[] required)
        {
            int frame = Time.frameCount;
            game.SetCharacterFinish(CharacterFinishMode.Original);
            var original = ReadFrame(target, reader, view + "-original");
            var probe = ReadPaintProbe(PortraitProbe, target, reader);
            var roles = new byte[probe.Length];
            for (int i = 0; i < roles.Length; i++) roles[i] = PortraitRole(probe[i]);

            foreach (var mode in FinishModes)
            {
                game.SetCharacterFinish(mode);
                var pixels = mode == CharacterFinishMode.Original ? original :
                    ReadFrame(target, reader, view + "-" + mode.ToString().ToLowerInvariant());
                var regions = new PortraitRegion[PortraitNames.Length];
                for (int k = 0; k < regions.Length; k++) regions[k] = new PortraitRegion();
                for (int i = 0; i < pixels.Length; i++)
                {
                    var region = regions[roles[i]];
                    region.count++;
                    int value = Luma(pixels[i]);
                    int delta = value - Luma(original[i]);
                    region.totalLuma += value;
                    region.levels[value / 100]++;
                    if (delta <= -300) region.darkened++;
                    if (delta >= 300) region.brightened++;
                    if (ColorChanged(original[i], pixels[i], 3)) region.changed++;
                }

                foreach (int role in required)
                    Require(regions[role].count > 350, $"Missing {PortraitNames[role]} region in {view}");
                if (regions[0].changed != 0)
                {
                    int first = -1;
                    for (int i = 0; i < roles.Length; ++i)
                    {
                        if (roles[i] != 0 || !ColorChanged(original[i], pixels[i], 3)) continue;
                        first = i;
                        break;
                    }
                    reader.SetPixels32(probe);
                    reader.Apply(false);
                    File.WriteAllBytes(Path.Combine(path, view + "-probe.jpg"), reader.EncodeToJPG(97));
                    throw new InvalidOperationException(
                        $"The finish changed {regions[0].changed} unmarked interior pixels in {view} ({mode}), first=({first % target.width},{first / target.width}), probe={probe[first]}, before={original[first]}, after={pixels[first]}");
                }
                int changed = 0;
                for (int role = 0; role < regions.Length; role++)
                {
                    var region = regions[role];
                    if (role != 0) changed += region.changed;
                    if (region.count == 0) continue;
                    double mean = region.totalLuma / (100.0 * region.count);
                    portraitMeasurements.AppendLine(FormattableString.Invariant(
                        $"{view},{mode},{PortraitNames[role]},{region.count},{region.changed},{region.darkened},{region.brightened},{mean:F4},{Percentile(region,.10f)},{Percentile(region,.50f)},{Percentile(region,.90f)}"));
                }
                Debug.Log($"SPROUT_PORTRAIT_FRAME view={view} mode={mode} skin={regions[1].changed}/{regions[1].count} fiber={regions[2].changed}/{regions[2].count} cloth={regions[3].changed}/{regions[3].count} oil={regions[4].changed}/{regions[4].count} unmarked={regions[0].changed}");
                if (mode != CharacterFinishMode.Original)
                    Require(changed > 750, "The portrait palette was imperceptible in " + view);
            }

            game.SetCharacterFinish(CharacterFinishMode.Original);
            var restored = ReadFrame(target, reader);
            for (int i = 0; i < original.Length; i++)
                Require(!ColorChanged(original[i], restored[i], 3), "Visible residue after returning to the original materials");
            Require(Time.frameCount == frame, "Portrait frames were captured at different times");
        }

        Color32[] ReadPaintProbe(int id, RenderTexture target, Texture2D reader, float value = 1)
        {
            var overlays = new List<Renderer>();
            try
            {
                // Transparent rain and contact shadows blend the ID colors.
                foreach (var renderer in game.GetComponentsInChildren<Renderer>())
                {
                    if (!renderer.enabled || renderer.forceRenderingOff ||
                        !Array.Exists(renderer.sharedMaterials, material => material && material.renderQueue >= (int)RenderQueue.Transparent)) continue;
                    overlays.Add(renderer);
                    renderer.forceRenderingOff = true;
                }
                Shader.SetGlobalFloat(id, value);
                return ReadFrame(target, reader);
            }
            finally
            {
                Shader.SetGlobalFloat(id, 0);
                foreach (var renderer in overlays) renderer.forceRenderingOff = false;
            }
        }

        static byte PortraitRole(Color32 sample)
        {
            bool red = sample.r > 235, green = sample.g > 235, blue = sample.b > 235;
            if (red && green && sample.b < 20) return 4;
            if (red && sample.g < 20 && sample.b < 20) return 1;
            if (green && sample.r < 20 && sample.b < 20) return 2;
            if (blue && sample.r < 20 && sample.g < 20) return 3;
            return 0;
        }

        static int Percentile(PortraitRegion region, float fraction)
        {
            int limit = Mathf.CeilToInt(region.count * fraction);
            int total = 0;
            for (int level = 0; level < region.levels.Length; level++)
            {
                total += region.levels[level];
                if (total >= limit) return level;
            }
            return 255;
        }
    }
}
