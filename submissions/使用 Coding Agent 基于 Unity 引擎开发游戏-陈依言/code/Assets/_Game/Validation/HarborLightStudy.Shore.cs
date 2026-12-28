using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Text;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.UI;

namespace SproutHarbor
{
    internal sealed partial class HarborLightStudy
    {
        static readonly ShoreReflectionMode[] ShoreModes =
            { ShoreReflectionMode.Off, ShoreReflectionMode.Vibe, ShoreReflectionMode.Spec };
        static readonly int ShoreMaskProbe = Shader.PropertyToID("_HarborShoreWaterProbe");
        readonly StringBuilder shoreFrames = new("view,comparison,water_changed_rgb4,land_changed_rgb4,mean_abs_y\n");

        IEnumerator RunShoreStudy()
        {
            PrepareStudy();
            HarborSceneLooks.SetLightTreatment(HarborLightTreatment.Spec);
            HarborSceneLooks.SetRelief(true);
            game.World.GroundContact.Select(GroundContactMode.Spec);
            game.World.ShelterLight.Select(ShelterLightMode.Spec);
            game.World.RiverMist.Mode = RiverMistMode.Off;
            game.World.MeadowGrass.Select(MeadowGrassMode.Spec);
            game.SetCharacterFinish(CharacterFinishMode.Spec);
            game.SetWorkshopMaterials(true);
            game.SelectSceneLook("wuthering", false);
            var reflection = game.World.ShoreReflection;
            reflection.Select(ShoreReflectionMode.Off);

            game.Hud.Open(ScreenPanel.SceneLooks);
            var raycasts = new List<RaycastResult>();
            var pointer = new PointerEventData(EventSystem.current) { button = PointerEventData.InputButton.Left };
            foreach (var expected in new[] { ShoreReflectionMode.Spec, ShoreReflectionMode.Off })
            {
                yield return null;
                var row = GameObject.Find("岸景倒影")?.GetComponent<Button>();
                Require(row && row.interactable, "Missing the shore reflection switch");
                row.GetComponentInParent<ScrollRect>().verticalNormalizedPosition = 0;
                Canvas.ForceUpdateCanvases();
                var rect = (RectTransform)row.transform;
                pointer.position = RectTransformUtility.WorldToScreenPoint(null, rect.TransformPoint(rect.rect.center));
                EventSystem.current.RaycastAll(pointer, raycasts);
                Require(raycasts.Count > 0 && raycasts[0].gameObject.GetComponentInParent<Button>() == row,
                    "The shore reflection switch is clipped");
                ExecuteEvents.ExecuteHierarchy(raycasts[0].gameObject, pointer, ExecuteEvents.pointerClickHandler);
                Require(reflection.Mode == expected, "The shore reflection switch did not change the mode");
            }
            game.Hud.Close();
            GameObject.Find("Harbor HUD").GetComponent<Canvas>().enabled = false;

            int relief = Shader.PropertyToID("_HarborLightRelief");
            float savedRelief = Shader.GetGlobalFloat(relief);
            Shader.SetGlobalFloat(relief, 0);
            var target = RenderTexture.GetTemporary(Screen.width, Screen.height, 24,
                RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            var reader = new Texture2D(target.width, target.height, TextureFormat.RGBA32, false);
            try
            {
                game.Warp(new Vector3(7.18f, 0, .86f));
                FrameShore();
                Weather(false);
                yield return null;
                CaptureShore("bank-clear", target, reader);
                CheckShoreGeometry();

                FrameSubject(new Vector3(8.87f, .38f, 2.70f), new Vector3(1.06f, .59f, -.40f), 3.48f);
                yield return null;
                CaptureShore("market-clear", target, reader);
                CheckShoreAwning(target, reader);

                FrameShore();
                Weather(true);
                yield return null;
                CaptureShore("bank-rain", target, reader);

                FrameSubject(new Vector3(9.0f, .39f, 5.02f), new Vector3(.66f, .67f, -.98f), 3.18f);
                yield return null;
                CaptureShore("tree-rain", target, reader);

                FrameSubject(new Vector3(-5.08f, .82f, 1.67f), new Vector3(0, 1.09f, -1), 1.37f);
                reflection.Select(ShoreReflectionMode.Spec);
                int captures = reflection.Captures;
                Require(!reflection.Refresh(true) && reflection.Captures == captures,
                    "The reflection camera was submitted with the river outside the view");
                Debug.Log($"SPROUT_SHORE_OFFSCREEN captures={reflection.Captures-captures}");
            }
            finally
            {
                reflection.Select(ShoreReflectionMode.Off);
                Shader.SetGlobalFloat(relief, savedRelief);
                RenderTexture.ReleaseTemporary(target);
                Destroy(reader);
            }

            File.WriteAllText(Path.Combine(path, "shore-frames.csv"), shoreFrames.ToString());
            game.SetEdgeStability(EdgeStabilityMode.Spec);
            game.World.CharacterLines.Select(CharacterLineMode.Spec);
            FrameShore();
            int beforeTiming = reflection.Captures;
            var measure = MeasureFrames(ShoreModes, reflection.Select, blocks: 2, startupFrames: 65);
            while (measure.MoveNext()) yield return measure.Current;
            Require(reflection.Captures > beforeTiming + 40, "The measured frame sequence did not update shore reflections");
            Debug.Log($"SPROUT_SHORE_TIMING captures={reflection.Captures-beforeTiming}");
            reflection.Select(ShoreReflectionMode.Off);
        }

        void FrameShore() =>
            FrameSubject(new Vector3(8.87f, .30f, 2.58f), new Vector3(.91f, .69f, -1f), 3.66f);

        void CaptureShore(string view, RenderTexture target, Texture2D reader)
        {
            var reflection = game.World.ShoreReflection;
            int frame = Time.frameCount;
            reflection.Select(ShoreReflectionMode.Off);
            var original = ReadFrame(target, reader, view + "-off");
            var waterMask = ReadShoreMask(target, reader);

            reflection.Select(ShoreReflectionMode.Vibe);
            Require(reflection.Refresh(true), $"The mirror camera was unavailable in {view}");
            Require(reflection.Target.width == 400 && reflection.Target.height == 225, "Unexpected shore texture size");
            int captures = reflection.Captures;
            Require(reflection.Refresh(false) && reflection.Captures == captures, "The same frame submitted the mirror twice");
            var vibe = ReadFrame(target, reader, view + "-vibe");

            reflection.Select(ShoreReflectionMode.Spec);
            Require(reflection.Refresh(false) && reflection.Target.width == 600 && reflection.Target.height == 338,
                "The fine shore reflection did not update its texture");
            var spec = ReadFrame(target, reader, view + "-spec");
            Require(ShoreDifference(view, "Vibe", original, vibe, waterMask) > 4500 &&
                    ShoreDifference(view, "Spec", original, spec, waterMask) > 4500,
                $"The reflected shore was not visible in {view}");
            ShoreDifference(view, "SpecVsVibe", vibe, spec, waterMask);

            reflection.Select(ShoreReflectionMode.Off);
            Require(ShoreDifference(view, "Restored", original, ReadFrame(target, reader), waterMask) == 0 &&
                    Time.frameCount == frame,
                $"Shore switching did not restore {view} within the same frame");
        }


        bool[] ReadShoreMask(RenderTexture target, Texture2D reader)
        {
            var camera = eye.GetUniversalAdditionalCameraData();
            bool postProcessing = camera.renderPostProcessing;
            camera.renderPostProcessing = false;
            try
            {
                // The flat water ID is compared before the current look's color grading.
                var ids = ReadPaintProbe(ShoreMaskProbe, target, reader);
                var mask = new bool[ids.Length];
                int waterPixels = 0;
                for (int i = 0; i < ids.Length; i++)
                {
                    mask[i] = ids[i].r > 245 && ids[i].g < 12 && ids[i].b > 245;
                    if (mask[i]) waterPixels++;
                }
                Require(waterPixels > 1000 && waterPixels < ids.Length - 1000,
                    $"The shore ID frame did not contain distinct water and land: water={waterPixels}");
                return mask;
            }
            finally { camera.renderPostProcessing = postProcessing; }
        }

        void CheckShoreAwning(RenderTexture target, Texture2D reader)
        {
            var reflection = game.World.ShoreReflection;
            reflection.Select(ShoreReflectionMode.Off);
            var water = ReadShoreMask(target, reader);

            var roof = Array.FindAll(game.World.Awning.GetComponentsInChildren<MeshRenderer>(),
                item => item.gameObject.layer == reflection.SourceLayer);
            Require(roof.Length > 0, "The market awning was not assigned to the shoreline capture");
            reflection.Select(ShoreReflectionMode.Spec);
            Require(reflection.Refresh(true), "The market reflection was unavailable");
            var complete = ReadFrame(target, reader);
            try
            {
                // Keep the awning in the main camera while excluding it from the mirror.
                foreach (var item in roof) item.gameObject.layer = 0;
                Require(reflection.Refresh(true), "The market reflection could not be refreshed");
                var missing = ReadFrame(target, reader);
                int changed = ShoreDifference("market-clear", "AwningRemovedFromCapture", complete, missing, water);
                Require(changed > 600, $"The actual market awning did not appear in the reflection: {changed}");
                Debug.Log($"SPROUT_SHORE_AWNING meshes={roof.Length} water_changed={changed} land_changed=0");
            }
            finally
            {
                foreach (var item in roof) item.gameObject.layer = reflection.SourceLayer;
                reflection.Select(ShoreReflectionMode.Off);
            }
        }

        int ShoreDifference(string view, string comparison, Color32[] a, Color32[] b, bool[] water)
        {
            int waterChanged = 0, landChanged = 0;
            long total = 0;
            for (int i = 0; i < a.Length; i++)
            {
                bool changed = ColorChanged(a[i], b[i], 4);
                if (!water[i])
                {
                    if (changed) landChanged++;
                    continue;
                }
                if (changed) waterChanged++;
                total += Math.Abs(Luma(b[i]) - Luma(a[i]));
            }
            double mean = total / (100.0 * a.Length);
            Require(landChanged == 0, $"Reflection changed opaque land pixels in {view}/{comparison}: {landChanged}");
            shoreFrames.AppendLine(FormattableString.Invariant($"{view},{comparison},{waterChanged},{landChanged},{mean:F4}"));
            Debug.Log(FormattableString.Invariant($"SPROUT_SHORE_FRAME view={view} mode={comparison} water={waterChanged} land={landChanged} mean_y={mean:F4}"));
            return waterChanged;
        }

        void CheckShoreGeometry()
        {
            var reflection = game.World.ShoreReflection;
            reflection.Select(ShoreReflectionMode.Spec);
            Require(reflection.Refresh(true), "Could not refresh the reflection geometry probe");
            var target = reflection.Target;
            var reader = new Texture2D(target.width, target.height, TextureFormat.RGBA32, false);
            var marker = GameObject.CreatePrimitive(PrimitiveType.Cube);
            marker.name = "Reflection alignment probe";
            marker.SetActive(false);
            var renderer = marker.GetComponent<Renderer>();
            renderer.sharedMaterial = game.World.Tint("ff19ec");
            renderer.shadowCastingMode = ShadowCastingMode.Off;
            reflection.Mark(renderer);
            marker.transform.localScale = new Vector3(.54f, .49f, .53f);
            try
            {
                var basePixels = ReadShoreTarget(target, reader);
                int opaque = 0, empty = 0;
                foreach (var pixel in basePixels)
                {
                    if (pixel.a > 245) opaque++;
                    if (pixel.a < 8) empty++;
                }
                Require(opaque > 1000 && empty > 1000, $"The reflection lost geometry or transparent clear: {opaque}/{empty}");

                var waterPoint = new Vector3(11.33f, -.38f, 1.76f);
                var above = waterPoint + Vector3.Reflect(eye.transform.forward, Vector3.up) * 1.73f;
                marker.transform.position = above;
                marker.SetActive(true);
                Require(reflection.Refresh(true), "Reflection refresh failed for the above-water marker");
                var aligned = ProbeCenter(basePixels, ReadShoreTarget(target, reader), target.width);
                marker.transform.position = above + eye.transform.right * .87f;
                Require(reflection.Refresh(true), "Reflection refresh failed for the displaced marker");
                var moved = ProbeCenter(basePixels, ReadShoreTarget(target, reader), target.width);

                marker.transform.position = new Vector3(above.x, waterPoint.y - .62f, above.z);
                Require(reflection.Refresh(true), "Reflection refresh failed for the submerged marker");
                var submerged = ProbeCenter(basePixels, ReadShoreTarget(target, reader), target.width);
                float shift = moved.x - aligned.x;
                Require(aligned.count >= 80 && moved.count >= 80 && Mathf.Abs(shift) > 13f && submerged.count == 0,
                    $"Reflection did not follow geometry and clip below water: above={aligned.count}, moved={moved.count}, shift={shift:F2}, submerged={submerged.count}");
                Debug.Log(FormattableString.Invariant(
                    $"SPROUT_SHORE_GEOMETRY opaque={opaque} clear={empty} above={aligned.count} moved={moved.count} shift_px={shift:F2} submerged={submerged.count} grid={target.width}x{target.height}"));
            }
            finally
            {
                marker.SetActive(false);
                Destroy(marker);
                Destroy(reader);
                reflection.Select(ShoreReflectionMode.Off);
            }
        }

        static Color32[] ReadShoreTarget(RenderTexture target, Texture2D reader)
        {
            var previous = RenderTexture.active;
            try
            {
                RenderTexture.active = target;
                reader.ReadPixels(new Rect(0, 0, target.width, target.height), 0, 0, false);
                reader.Apply(false);
                return reader.GetPixels32();
            }
            finally { RenderTexture.active = previous; }
        }

        static (int count, float x) ProbeCenter(Color32[] original, Color32[] sample, int width)
        {
            int count = 0;
            long x = 0;
            for (int i = 0; i < original.Length; i++)
            {
                var p = sample[i];
                if (p.a < 50 || p.r < p.g + 50 || p.b < p.g + 35 || !ColorChanged(original[i], p, 18)) continue;
                count++;
                x += i % width;
            }
            return (count, x / Mathf.Max(1f, count));
        }
    }
}
