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
        enum MistTrial { Off, VibeFull, SpecFull, SpecQuarter }

        static readonly MistTrial[] MistTrials = { MistTrial.Off, MistTrial.VibeFull, MistTrial.SpecFull, MistTrial.SpecQuarter };
        readonly StringBuilder mistPhotos = new("view,mode,changed_rgb4,mean_abs_y,peak_rgb_delta\n");

        IEnumerator RunRiverMistStudy()
        {
            PrepareStudy();
            var mist = game.World.RiverMist;
            HarborSceneLooks.SetLightTreatment(HarborLightTreatment.Spec);
            HarborSceneLooks.SetRelief(true);
            game.World.GroundContact.Select(GroundContactMode.Spec);
            game.World.ShelterLight.Select(ShelterLightMode.Spec);
            game.SetCharacterFinish(CharacterFinishMode.Spec);
            game.SetWorkshopMaterials(true);
            game.SelectSceneLook("wuthering", false);
            mist.Mode = RiverMistMode.Off;

            game.Hud.Open(ScreenPanel.SceneLooks);
            var raycasts = new List<RaycastResult>();
            var pointer = new PointerEventData(EventSystem.current) { button = PointerEventData.InputButton.Left };
            foreach (var expected in new[] { RiverMistMode.Spec, RiverMistMode.Off })
            {
                yield return null;
                var row = GameObject.Find("河岸薄雾")?.GetComponent<Button>();
                Require(row && row.interactable, "Missing the riverside mist control");
                row.GetComponentInParent<ScrollRect>().verticalNormalizedPosition = 0;
                Canvas.ForceUpdateCanvases();
                var rect = (RectTransform)row.transform;
                pointer.position = RectTransformUtility.WorldToScreenPoint(null, rect.TransformPoint(rect.rect.center));
                EventSystem.current.RaycastAll(pointer, raycasts);
                Require(raycasts.Count > 0 && raycasts[0].gameObject.GetComponentInParent<Button>() == row,
                    "The riverside mist control is clipped");
                ExecuteEvents.ExecuteHierarchy(raycasts[0].gameObject, pointer, ExecuteEvents.pointerClickHandler);
                Require(mist.Mode == expected, "The riverside mist control did not change the mode");
            }
            game.Hud.Close();
            GameObject.Find("Harbor HUD").GetComponent<Canvas>().enabled = false;

            int relief = Shader.PropertyToID("_HarborLightRelief");
            float savedRelief = Shader.GetGlobalFloat(relief);
            // Freeze the lighting inputs used for exact same-frame comparisons.
            Shader.SetGlobalFloat(relief, 0);
            var target = RenderTexture.GetTemporary(Screen.width, Screen.height, 24,
                RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            var reader = new Texture2D(target.width, target.height, TextureFormat.RGBA32, false);
            try
            {
                game.Warp(new Vector3(6.31f, 0, 1.59f));
                game.Player.rotation = Quaternion.Euler(0, 140, 0);
                FrameRiverMist();
                Weather(false);
                yield return null;
                var clear = CaptureMist("bank-clear", target, reader, covered: true);
                Weather(true);
                yield return null;
                var rain = CaptureMist("bank-rain", target, reader, covered: true);
                Require(rain.meanAbs > clear.meanAbs * 1.14, "The river is not visibly mistier during rain");

                FrameSubject(new Vector3(4.61f, .32f, 6.82f), new Vector3(.47f, .69f, -1), 3.25f);
                yield return null;
                CaptureMist("trees-rain", target, reader, covered: true);

                FrameRiverMist();
                CheckMistRetraction(target, reader);
                CheckMistShadow(target, reader);

                game.Warp(new Vector3(-4.92f, 0, 1.32f));
                FrameSubject(new Vector3(-5.03f, .79f, 1.67f), new Vector3(0, 1.23f, -1f), 1.39f);
                yield return null;
                CaptureMist("door-rain", target, reader, covered: false);
            }
            finally
            {
                mist.IgnoreSunShadows = false;
                SelectMist(MistTrial.Off);
                Shader.SetGlobalFloat(relief, savedRelief);
                RenderTexture.ReleaseTemporary(target);
                Destroy(reader);
            }
            File.WriteAllText(Path.Combine(path, "mist-frames.csv"), mistPhotos.ToString());

            game.SetEdgeStability(EdgeStabilityMode.Spec);
            game.World.CharacterLines.Select(CharacterLineMode.Spec);
            game.Warp(new Vector3(6.31f, 0, 1.59f));
            FrameRiverMist();
            var measure = MeasureFrames(MistTrials, SelectMist, startupFrames: 65);
            while (measure.MoveNext()) yield return measure.Current;
            SelectMist(MistTrial.Off);
        }

        void FrameRiverMist()
        {
            FrameSubject(new Vector3(8.68f, .28f, 2.6f), new Vector3(.46f, .82f, -1f), 3.51f);
        }

        void SelectMist(MistTrial trial)
        {
            var mist = game.World.RiverMist;
            mist.FullResolutionReference = trial == MistTrial.SpecFull;
            mist.Mode = trial switch
            {
                MistTrial.Off => RiverMistMode.Off,
                MistTrial.VibeFull => RiverMistMode.Vibe,
                _ => RiverMistMode.Spec
            };
        }

        (int changed, double meanAbs) CaptureMist(string view, RenderTexture target, Texture2D reader, bool covered)
        {
            int frame = Time.frameCount;
            SelectMist(MistTrial.Off);
            var original = ReadFrame(target, reader, covered ? view + "-off" : null);
            Color32[] full = null;
            (int changed, double meanAbs) result = default;
            foreach (var trial in new[] { MistTrial.VibeFull, MistTrial.SpecFull, MistTrial.SpecQuarter })
            {
                SelectMist(trial);
                var pixels = ReadFrame(target, reader, covered ? view + "-" + trial.ToString().ToLowerInvariant() : null);
                int expectedWidth = trial == MistTrial.SpecQuarter ? 400 : 1600;
                int expectedHeight = trial == MistTrial.SpecQuarter ? 225 : 900;
                Require(game.World.RiverMist.LastGrid == new Vector2Int(expectedWidth, expectedHeight),
                    "River mist used the wrong integration size");
                var grade = MistDifference(view, trial.ToString(), original, pixels);
                Require(covered ? grade.changed > 2000 : grade.changed == 0,
                    $"Unexpected river mist coverage {view}/{trial}, changed={grade.changed}");
                if (trial == MistTrial.SpecFull) full = pixels;
                if (trial != MistTrial.SpecQuarter) continue;
                result = grade;
                var resolve = MistDifference(view, "SpecQuarterVsFull", full, pixels);
                Require(resolve.meanAbs < .45, $"Mist reconstruction diverged from full-size raster in {view}");
            }
            SelectMist(MistTrial.Off);
            var restored = ReadFrame(target, reader);
            Require(MistDifference(view, "Restored", original, restored).changed == 0 && Time.frameCount == frame,
                "Switching river mist left residue or advanced the comparison frame");
            return result;
        }

        void CheckMistRetraction(RenderTexture target, Texture2D reader)
        {
            var cameraPosition = eye.transform.position;
            SelectMist(MistTrial.Off);
            var off = ReadFrame(target, reader);
            SelectMist(MistTrial.SpecQuarter);
            var on = ReadFrame(target, reader);
            try
            {
                eye.transform.position -= eye.transform.forward * 4f;
                SelectMist(MistTrial.Off);
                var movedOff = ReadFrame(target, reader);
                SelectMist(MistTrial.SpecQuarter);
                var movedOn = ReadFrame(target, reader);
                long sum = 0;
                for (int i = 0; i < on.Length; i++)
                    sum += Math.Abs((Luma(on[i]) - Luma(off[i])) - (Luma(movedOn[i]) - Luma(movedOff[i])));
                double drift = sum / (100.0 * on.Length);
                Require(drift < .30, "River mist follows the orthographic camera rather than the river");
                Debug.Log(FormattableString.Invariant($"SPROUT_MIST_DOLLY retreat=4 mean_delta_drift={drift:F4}"));
            }
            finally
            {
                eye.transform.position = cameraPosition;
                SelectMist(MistTrial.Off);
            }
        }

        void CheckMistShadow(RenderTexture target, Texture2D reader)
        {
            var mist = game.World.RiverMist;
            Vector3 sample = new(10.42f, .24f, 2.13f);
            Vector3 toSun = -sun.transform.forward;
            var plate = GameObject.CreatePrimitive(PrimitiveType.Cube);
            plate.name = "River mist shadow probe";
            plate.transform.position = sample + toSun * ((2.55f - sample.y) / Mathf.Max(.15f, toSun.y));
            plate.transform.localScale = new Vector3(3.1f, .11f, 3.3f);
            var renderer = plate.GetComponent<Renderer>();
            renderer.sharedMaterial = Resources.Load<Material>("HarborArt/Painted");
            renderer.shadowCastingMode = ShadowCastingMode.ShadowsOnly;
            try
            {
                SelectMist(MistTrial.SpecQuarter);
                var cast = ReadFrame(target, reader, "river-mist-shadowed");
                mist.IgnoreSunShadows = true;
                var bypass = ReadFrame(target, reader, "river-mist-unshadowed");
                int brighter = 0, darker = 0;
                for (int i = 0; i < cast.Length; i++)
                {
                    int delta = Luma(bypass[i]) - Luma(cast[i]);
                    if (delta > 200) brighter++;
                    if (delta < -200) darker++;
                }
                Require(brighter > 200 && darker == 0, "The sun visibility test did not light the mist");
                Debug.Log($"SPROUT_MIST_SHADOW brighter_y2={brighter} darker_y2={darker}");
            }
            finally
            {
                mist.IgnoreSunShadows = false;
                plate.SetActive(false);
                Destroy(plate);
                SelectMist(MistTrial.Off);
            }
        }

        (int changed, double meanAbs) MistDifference(string view, string trial, Color32[] original, Color32[] pixels)
        {
            int changed = 0, peak = 0;
            long total = 0;
            for (int i = 0; i < pixels.Length; i++)
            {
                var a = original[i];
                var b = pixels[i];
                if (ColorChanged(a, b, 4)) changed++;
                peak = Mathf.Max(peak, Mathf.Max(Math.Abs(a.r - b.r), Mathf.Max(Math.Abs(a.g - b.g), Math.Abs(a.b - b.b))));
                total += Math.Abs(Luma(b) - Luma(a));
            }
            double meanAbs = total / (100.0 * pixels.Length);
            mistPhotos.AppendLine(FormattableString.Invariant($"{view},{trial},{changed},{meanAbs:F4},{peak}"));
            Debug.Log(FormattableString.Invariant($"SPROUT_MIST_FRAME view={view} mode={trial} changed={changed} mean_y={meanAbs:F4} peak={peak}"));
            return (changed, meanAbs);
        }
    }
}
