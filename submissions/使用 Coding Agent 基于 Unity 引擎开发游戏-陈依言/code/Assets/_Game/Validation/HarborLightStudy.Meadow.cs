using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Text;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace SproutHarbor
{
    internal sealed partial class HarborLightStudy
    {
        static readonly MeadowGrassMode[] MeadowModes = { MeadowGrassMode.Off, MeadowGrassMode.Vibe, MeadowGrassMode.Spec };
        readonly StringBuilder meadowFrames = new("view,comparison,changed_rgb4,mean_abs_y\n");

        IEnumerator RunMeadowStudy()
        {
            PrepareStudy();
            HarborSceneLooks.SetLightTreatment(HarborLightTreatment.Spec);
            HarborSceneLooks.SetRelief(true);
            game.World.GroundContact.Select(GroundContactMode.Spec);
            game.World.ShelterLight.Select(ShelterLightMode.Spec);
            game.World.RiverMist.Mode = RiverMistMode.Off;
            game.SetCharacterFinish(CharacterFinishMode.Spec);
            game.SetWorkshopMaterials(true);
            game.SelectSceneLook("wuthering", false);
            var grass = game.World.MeadowGrass;
            grass.Select(MeadowGrassMode.Off);

            game.Hud.Open(ScreenPanel.SceneLooks);
            var raycasts = new List<RaycastResult>();
            var pointer = new PointerEventData(EventSystem.current) { button = PointerEventData.InputButton.Left };
            foreach (var expected in new[] { MeadowGrassMode.Layered, MeadowGrassMode.Off })
            {
                yield return null;
                var row = GameObject.Find("草丛")?.GetComponent<Button>();
                Require(row && row.interactable, "Missing the meadow grass control");
                var rect = (RectTransform)row.transform;
                RevealLookControl(rect);
                pointer.position = RectTransformUtility.WorldToScreenPoint(null, rect.TransformPoint(rect.rect.center));
                EventSystem.current.RaycastAll(pointer, raycasts);
                Require(raycasts.Count > 0 && raycasts[0].gameObject.GetComponentInParent<Button>() == row,
                    "The meadow grass control is clipped");
                ExecuteEvents.ExecuteHierarchy(raycasts[0].gameObject, pointer, ExecuteEvents.pointerClickHandler);
                Require(grass.Mode == expected, "The meadow grass control did not change the mode");
            }
            game.Hud.Close();
            GameObject.Find("Harbor HUD").GetComponent<Canvas>().enabled = false;

            Require(grass.BatchCount == 3 && grass.BladeCount > 1000 &&
                grass.TriangleCount < 22500, "Unexpected meadow mesh size");
            Debug.Log($"SPROUT_MEADOW_MESH batches={grass.BatchCount} blades={grass.BladeCount} vertices={grass.VertexCount} triangles={grass.TriangleCount}");
            int relief = Shader.PropertyToID("_HarborLightRelief");
            float savedRelief = Shader.GetGlobalFloat(relief);
            Shader.SetGlobalFloat(relief, 0);
            var target = RenderTexture.GetTemporary(Screen.width, Screen.height, 24,
                RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            var reader = new Texture2D(target.width, target.height, TextureFormat.RGBA32, false);
            try
            {
                Weather(false);
                game.Warp(new Vector3(-4.46f, 0, -.26f));
                FrameSubject(new Vector3(-5.19f, .19f, .62f), new Vector3(.36f, .84f, -1f), 2.36f);
                yield return null;
                CaptureMeadow("cottage-clear", target, reader, 1500);

                Weather(true);
                game.Warp(new Vector3(6.54f, 0, 1.43f));
                FrameSubject(new Vector3(7.73f, .17f, 2.14f), new Vector3(.61f, .79f, -1f), 2.37f);
                yield return null;
                CaptureMeadow("bank-rain", target, reader, 1200);
                CheckMeadowWind(target, reader);

                Weather(false);
                game.Warp(new Vector3(.48f, 0, -2.91f));
                FrameSubject(new Vector3(.12f, .09f, -3.67f), new Vector3(.30f, .91f, -1f), 2.83f);
                yield return null;
                CaptureMeadow("field-clear", target, reader, 1000);
                FrameMeadowFarm();
                yield return null;
                CaptureMeadow("farm-play", target, reader, 650);
            }
            finally
            {
                grass.Select(MeadowGrassMode.Off);
                Shader.SetGlobalFloat(relief, savedRelief);
                RenderTexture.ReleaseTemporary(target);
                Destroy(reader);
            }

            File.WriteAllText(Path.Combine(path, "meadow-frames.csv"), meadowFrames.ToString());
            game.SetEdgeStability(EdgeStabilityMode.Spec);
            game.World.CharacterLines.Select(CharacterLineMode.Spec);
            FrameMeadowFarm();
            var measure = MeasureFrames(MeadowModes, grass.Select, blocks: 2, startupFrames: 65);
            while (measure.MoveNext()) yield return measure.Current;
            grass.Select(MeadowGrassMode.Spec);
        }

        IEnumerator RunMeadowLayout()
        {
            PrepareStudy();
            game.SelectSceneLook("storybook", false);
            HarborSceneLooks.SetLightTreatment(HarborLightTreatment.Spec);
            HarborSceneLooks.SetRelief(true);
            HarborSceneLooks.SetFarmTime(12.5f * 60f);
            game.World.GroundContact.Select(GroundContactMode.Spec);
            game.World.ShelterLight.Select(ShelterLightMode.Spec);
            game.World.ShoreReflection.Select(ShoreReflectionMode.Spec);
            game.SetCharacterFinish(CharacterFinishMode.Spec);
            game.SetWorkshopMaterials(true);
            game.SetEdgeStability(EdgeStabilityMode.Spec);
            game.World.CharacterLines.Select(CharacterLineMode.Spec);
            game.Hud.Close();
            GameObject.Find("Harbor HUD").GetComponent<Canvas>().enabled = false;

            var grass = game.World.MeadowGrass;
            grass.Select(MeadowGrassMode.Spec);
            int oldBatches = grass.VisibleBatches, oldTriangles = grass.VisibleTriangles;
            grass.Select(MeadowGrassMode.Layered);
            Require(grass.VisibleBatches <= 5 && grass.VisibleTriangles > oldTriangles && grass.VisibleTriangles < 65000,
                "The planting layout exceeded its mesh budget");
            Debug.Log($"SPROUT_MEADOW_LAYOUT_MESHES oldBatches={oldBatches} newBatches={grass.VisibleBatches} " +
                $"oldTriangles={oldTriangles} newTriangles={grass.VisibleTriangles}");

            bool ambientOcclusion = game.AmbientOcclusionEnabled;
            game.SetAmbientOcclusion(false);
            var target = RenderTexture.GetTemporary(Screen.width, Screen.height, 24,
                RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            var reader = new Texture2D(target.width, target.height, TextureFormat.RGBA32, false);
            var angle = new Vector3(6.4f, 12.5f, -15f);
            try
            {
                Weather(false);
                game.Warp(new Vector3(.15f, 0, -.43f));
                FrameSubject(new Vector3(-.22f, .84f, .35f), angle, HarborWorld.DefaultZoom);
                yield return null;
                CompareMeadowLayout("farm-clear", target, reader);

                game.SelectSceneLook("wuthering", false);
                Weather(true);
                game.Warp(new Vector3(6.28f, 0, .52f));
                FrameSubject(new Vector3(6.24f, .58f, .86f), angle, 3.4f);
                yield return null;
                CompareMeadowLayout("market-rain", target, reader);
            }
            finally
            {
                game.SetAmbientOcclusion(ambientOcclusion);
                RenderTexture.ReleaseTemporary(target);
                Destroy(reader);
            }

            game.SelectSceneLook("storybook", false);
            FrameSubject(new Vector3(-.22f, .84f, .35f), angle, HarborWorld.DefaultZoom);
            var measure = MeasureFrames(new[] { MeadowGrassMode.Spec, MeadowGrassMode.Layered }, grass.Select,
                blocks: 2, startupFrames: 64);
            while (measure.MoveNext()) yield return measure.Current;
        }

        void CompareMeadowLayout(string view, RenderTexture target, Texture2D reader)
        {
            var grass = game.World.MeadowGrass;
            game.World.ShoreReflection.Refresh(true);
            int frame = Time.frameCount;
            grass.Select(MeadowGrassMode.Spec);
            var before = ReadFrame(target, reader, view + "-before", useCameraStack: true);
            grass.Select(MeadowGrassMode.Layered);
            var after = ReadFrame(target, reader, view + "-after", useCameraStack: true);
            grass.Select(MeadowGrassMode.Spec);
            int restored = CountChanged(before, ReadFrame(target, reader, useCameraStack: true), 6);
            int changed = CountChanged(before, after, 6);
            Require(Time.frameCount == frame && changed > 5000 && restored < 100,
                $"Planting comparison did not isolate the new layout in {view}: changed={changed}, repeat={restored}");
            Debug.Log($"SPROUT_MEADOW_LAYOUT view={view} changed_rgb6={changed} repeat_rgb6={restored}");
        }

        void FrameMeadowFarm() =>
            FrameSubject(new Vector3(-1.01f, .21f, -1.01f), new Vector3(6.4f, 12.5f, -15f), HarborWorld.DefaultZoom);

        void CaptureMeadow(string view, RenderTexture target, Texture2D reader, int minimum)
        {
            var grass = game.World.MeadowGrass;
            int frame = Time.frameCount;
            grass.Select(MeadowGrassMode.Off);
            var before = ReadFrame(target, reader, view + "-off");
            grass.Select(MeadowGrassMode.Vibe);
            var vibe = ReadFrame(target, reader, view + "-vibe");
            grass.Select(MeadowGrassMode.Spec);
            var spec = ReadFrame(target, reader, view + "-spec");
            Require(MeadowDifference(view, "Vibe", before, vibe) > minimum &&
                    MeadowDifference(view, "Spec", before, spec) > minimum,
                $"Grass was not visible or bound to its shader in {view}");
            Require(MeadowDifference(view, "SpecVsVibe", vibe, spec) > 150,
                $"The two blade profiles rendered the same silhouette in {view}");
            grass.Select(MeadowGrassMode.Off);
            var restored = ReadFrame(target, reader);
            Require(MeadowDifference(view, "Restored", before, restored) == 0 && Time.frameCount == frame,
                $"Grass switching left visible residue or advanced time in {view}");
        }

        void CheckMeadowWind(RenderTexture target, Texture2D reader)
        {
            var grass = game.World.MeadowGrass;
            var color = eye.backgroundColor;
            int layers = eye.cullingMask;
            float savedClock = Shader.GetGlobalFloat(HarborSceneLooks.BorderSeconds);
            const int studyLayer = 31;
            const float halfHeight = .439f;
            var center = new Vector3(7.73f, .129f, 2.57f);
            try
            {
                grass.SetPreviewLayer(studyLayer);
                grass.Select(MeadowGrassMode.Spec);
                eye.cullingMask = 1 << studyLayer;
                eye.backgroundColor = Color.black;
                FrameSubject(center, new Vector3(.45f, 0, -1f), halfHeight);
                Shader.SetGlobalFloat(HarborSceneLooks.BorderSeconds, .9f);
                var first = ReadFrame(target, reader, "wind-a-spec");
                Shader.SetGlobalFloat(HarborSceneLooks.BorderSeconds, 2.58f);
                var other = ReadFrame(target, reader, "wind-b-spec");
                int animated = MeadowDifference("wind-isolated", "TwoPhases", first, other);
                Shader.SetGlobalFloat(HarborSceneLooks.BorderSeconds, .9f);
                var repeat = ReadFrame(target, reader);
                Require(MeadowDifference("wind-isolated", "PhaseRestored", first, repeat) == 0,
                    "Grass wind did not return to the same authored phase");
                int rootRow = Mathf.FloorToInt((.004f - center.y) / (2 * halfHeight) * target.height + target.height * .5f);
                int rootVisible = 0, rootChanged = 0;
                for (int y = rootRow - 1; y <= rootRow + 1; y++)
                    for (int x = 0; x < target.width; x++)
                    {
                        int i = y * target.width + x;
                        if (Luma(first[i]) > 400) rootVisible++;
                        if (ColorChanged(first[i], other[i], 4)) rootChanged++;
                    }
                Require(animated > 3000 && rootVisible > 40 && rootChanged < rootVisible * .12f,
                    $"Grass wind had no visible sway or disturbed its roots: motion={animated} roots={rootVisible} changed={rootChanged}");
                Debug.Log($"SPROUT_MEADOW_WIND changed={animated} root_visible={rootVisible} root_changed={rootChanged}");
            }
            finally
            {
                grass.SetPreviewLayer(0);
                grass.Select(MeadowGrassMode.Off);
                eye.backgroundColor = color;
                eye.cullingMask = layers;
                Shader.SetGlobalFloat(HarborSceneLooks.BorderSeconds, savedClock);
            }
        }

        int MeadowDifference(string view, string comparison, Color32[] before, Color32[] after)
        {
            int changed = 0;
            long difference = 0;
            for (int i = 0; i < before.Length; i++)
            {
                if (ColorChanged(before[i], after[i], 4)) changed++;
                difference += Math.Abs(Luma(before[i]) - Luma(after[i]));
            }
            double mean = difference / (100.0 * before.Length);
            meadowFrames.AppendLine(FormattableString.Invariant($"{view},{comparison},{changed},{mean:F4}"));
            Debug.Log(FormattableString.Invariant($"SPROUT_MEADOW_FRAME view={view} mode={comparison} changed={changed} mean_y={mean:F4}"));
            return changed;
        }
    }
}
