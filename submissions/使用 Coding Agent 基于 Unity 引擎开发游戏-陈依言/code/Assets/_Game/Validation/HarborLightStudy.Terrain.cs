using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Text;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.Experimental.Rendering;
using UnityEngine.UI;

namespace SproutHarbor
{
    internal sealed partial class HarborLightStudy
    {
        static readonly GroundFinishMode[] TerrainModes = { GroundFinishMode.Off, GroundFinishMode.Vibe, GroundFinishMode.Spec };
        static readonly string[] TerrainRoles = { "other", "dirt", "stone", "soil" };
        static readonly int TerrainProbe = Shader.PropertyToID("_HarborTerrainProbe");
        static readonly int TerrainRelief = Shader.PropertyToID("_HarborTerrainRelief");
        readonly StringBuilder terrainPhotos = new("view,mode,role,pixels,changed_rgb4,brighter_y4,darker_y4,mean_abs_y,mean_delta_y\n");

        IEnumerator RunTerrainStudy()
        {
            PrepareStudy();
            HarborSceneLooks.SetLightTreatment(HarborLightTreatment.Spec);
            HarborSceneLooks.SetRelief(true);
            game.World.GroundContact.Select(GroundContactMode.Spec);
            game.World.ShelterLight.Select(ShelterLightMode.Spec);
            game.World.RiverMist.Mode = RiverMistMode.Off;
            game.SetCharacterFinish(CharacterFinishMode.Spec);
            game.SelectSceneLook("wuthering", false);
            game.SetGroundFinish(GroundFinishMode.Spec);
            game.SetWorkshopMaterials(false);
            var paint = Resources.Load<Material>("HarborArt/GroundPaint");
            var height = paint ? paint.GetTexture("_HarborTerrainHeight") as Texture2D : null;
            Require(height && height.width == 128 && height.height == 128 && height.mipmapCount > 1 &&
                !GraphicsFormatUtility.IsSRGBFormat(height.graphicsFormat), "The ground height map must be linear and mip-filtered");
            Debug.Log($"SPROUT_TERRAIN_TEXTURE size={height.width}x{height.height} levels={height.mipmapCount} format={height.format}");

            game.Hud.Open(ScreenPanel.SceneLooks);
            var raycasts = new List<RaycastResult>();
            var pointer = new PointerEventData(EventSystem.current) { button = PointerEventData.InputButton.Left };
            foreach (bool expected in new[] { true, false })
            {
                yield return null;
                var row = GameObject.Find("场景材质")?.GetComponent<Button>();
                Require(row && row.interactable, "Missing the environment material control");
                row.GetComponentInParent<ScrollRect>().verticalNormalizedPosition = 0;
                Canvas.ForceUpdateCanvases();
                var rect = (RectTransform)row.transform;
                pointer.position = RectTransformUtility.WorldToScreenPoint(null, rect.TransformPoint(rect.rect.center));
                EventSystem.current.RaycastAll(pointer, raycasts);
                Require(raycasts.Count > 0 && raycasts[0].gameObject.GetComponentInParent<Button>() == row,
                    "The material control is clipped");
                ExecuteEvents.ExecuteHierarchy(raycasts[0].gameObject, pointer, ExecuteEvents.pointerClickHandler);
                Require(Shader.GetGlobalFloat(TerrainRelief) == (expected ? (float)GroundFinishMode.Spec : 0f),
                    "The environment material control did not toggle terrain relief");
            }
            game.Hud.Close();
            GameObject.Find("Harbor HUD").GetComponent<Canvas>().enabled = false;
            game.SetWorkshopMaterials(true);

            int relief = Shader.PropertyToID("_HarborLightRelief");
            float savedRelief = Shader.GetGlobalFloat(relief);
            Shader.SetGlobalFloat(relief, 0);
            var target = RenderTexture.GetTemporary(Screen.width, Screen.height, 24,
                RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            var reader = new Texture2D(target.width, target.height, TextureFormat.RGBA32, false);
            try
            {
                game.Warp(new Vector3(-3.45f, 0, -.22f));
                FrameSubject(new Vector3(-4.97f, .10f, -.28f), new Vector3(.39f, .76f, -1f), 1.65f);
                Weather(false);
                yield return null;
                var firstLight = CaptureTerrain("lane-clear", target, reader, 1, 2);

                var rotation = sun.transform.rotation;
                sun.transform.rotation = Quaternion.AngleAxis(154f, Vector3.up) * rotation;
                try
                {
                    var turned = CaptureTerrain("lane-turned-key", target, reader, 1, 2);
                    int reversed = 0;
                    for (int i = 0; i < firstLight.original.Length; i++)
                    {
                        int a = Luma(firstLight.spec[i]) - Luma(firstLight.original[i]);
                        int b = Luma(turned.spec[i]) - Luma(turned.original[i]);
                        if ((a >= 200 && b <= -200) || (a <= -200 && b >= 200)) reversed++;
                    }
                    Require(reversed >= 150, "The same ground details did not respond when the key light turned");
                    Debug.Log($"SPROUT_TERRAIN_TURN angle=154 reversed_y2={reversed}");
                }
                finally { sun.transform.rotation = rotation; }

                Weather(true);
                yield return null;
                CaptureTerrain("lane-rain", target, reader, 1, 2);
                FrameSubject(new Vector3(8.85f, -.03f, 2.33f), new Vector3(1.04f, .51f, -.80f), 1.71f);
                yield return null;
                CaptureTerrain("bank-rain", target, reader, 2);

                for (int i = 0; i < game.State.plots.Length; i++)
                {
                    var plot = game.State.plots[i];
                    plot.tilled = true;
                    plot.wet = (i % 4) >= 2;
                }
                game.Warp(new Vector3(-1.92f, 0, -1.66f));
                Weather(false);
                FrameSubject(new Vector3(.12f, .10f, -.38f), new Vector3(.48f, .90f, -1f), 2.18f);
                yield return null;
                CaptureTerrain("soil-close", target, reader, 3);
                FrameTerrain();
                yield return null;
                CaptureTerrain("farm-play", target, reader, 3);
            }
            finally
            {
                game.SetGroundFinish(GroundFinishMode.Off);
                Shader.SetGlobalFloat(relief, savedRelief);
                RenderTexture.ReleaseTemporary(target);
                Destroy(reader);
            }

            File.WriteAllText(Path.Combine(path, "terrain-frames.csv"), terrainPhotos.ToString());
            game.SetEdgeStability(EdgeStabilityMode.Spec);
            game.World.CharacterLines.Select(CharacterLineMode.Spec);
            FrameTerrain();
            var measure = MeasureFrames(TerrainModes, game.SetGroundFinish, blocks: 2, startupFrames: 65);
            while (measure.MoveNext()) yield return measure.Current;
            game.SetGroundFinish(GroundFinishMode.Spec);
        }

        void FrameTerrain() =>
            FrameSubject(new Vector3(-.59f, .11f, .03f), new Vector3(6.4f, 12.5f, -15f), HarborWorld.DefaultZoom);

        (Color32[] original, Color32[] spec) CaptureTerrain(
            string view, RenderTexture target, Texture2D reader, params int[] required)
        {
            int frame = Time.frameCount;
            game.SetGroundFinish(GroundFinishMode.Off);
            var original = ReadFrame(target, reader, view + "-off");
            var ids = ReadPaintProbe(TerrainProbe, target, reader);
            var classifications = new byte[ids.Length];
            for (int i = 0; i < ids.Length; i++) classifications[i] = TerrainRole(ids[i]);
            game.SetGroundFinish(GroundFinishMode.Vibe);
            var vibe = ReadFrame(target, reader, view + "-vibe");
            game.SetGroundFinish(GroundFinishMode.Spec);
            var spec = ReadFrame(target, reader, view + "-spec");
            foreach (var pair in new[] { ("Vibe", original, vibe), ("Spec", original, spec), ("SpecVsVibe", vibe, spec) })
            {
                var counts = new int[TerrainRoles.Length];
                var changed = new int[counts.Length];
                var bright = new int[counts.Length];
                var dark = new int[counts.Length];
                var abs = new long[counts.Length];
                var sum = new long[counts.Length];
                for (int i = 0; i < original.Length; i++)
                {
                    int role = classifications[i];
                    var a = pair.Item2[i];
                    var b = pair.Item3[i];
                    int delta = Luma(b) - Luma(a);
                    counts[role]++;
                    if (ColorChanged(a, b, 4)) changed[role]++;
                    if (delta >= 400) bright[role]++;
                    if (delta <= -400) dark[role]++;
                    abs[role] += Math.Abs(delta);
                    sum[role] += delta;
                }
                Require(changed[0] == 0, $"An untagged surface changed in {view}/{pair.Item1}: {changed[0]}");
                if (pair.Item1 != "SpecVsVibe")
                    foreach (int role in required)
                        Require(counts[role] > 1000 && changed[role] > 65,
                            $"The {TerrainRoles[role]} relief did not show in {view}/{pair.Item1}: {changed[role]}/{counts[role]}");
                for (int i = 0; i < counts.Length; i++)
                {
                    if (counts[i] == 0) continue;
                    double scale = 100.0 * counts[i];
                    terrainPhotos.AppendLine(FormattableString.Invariant(
                        $"{view},{pair.Item1},{TerrainRoles[i]},{counts[i]},{changed[i]},{bright[i]},{dark[i]},{abs[i]/scale:F4},{sum[i]/scale:F4}"));
                }
                Debug.Log($"SPROUT_TERRAIN_FRAME view={view} mode={pair.Item1} dirt={changed[1]} stone={changed[2]} soil={changed[3]} other={changed[0]}");
            }

            game.SetGroundFinish(GroundFinishMode.Off);
            var restored = ReadFrame(target, reader);
            for (int i = 0; i < original.Length; i++)
                Require(!ColorChanged(original[i], restored[i], 1), "The terrain material toggle left a visible change");
            Require(Time.frameCount == frame, "The terrain comparison advanced simulation between shots");
            return (original, spec);
        }

        static byte TerrainRole(Color32 p)
        {
            if (p.r > 242 && p.g < 12 && p.b < 12) return 1;
            if (p.g > 242 && p.r < 12 && p.b < 12) return 2;
            if (p.b > 242 && p.r < 12 && p.g < 12) return 3;
            return 0;
        }
    }
}
