using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace SproutHarbor
{
    internal sealed partial class HarborLightStudy
    {
        static readonly string[] PlanetLooks = { "storybook", "planet-vibe", "planet-spec" };
        readonly StringBuilder planetPhotos =
            new("view,weather,look,frame,sun_intensity,shadow_strength,mean_luma,changed_rgb8,bright_rgb250,cast_shadow_px,tint_rgb2\n");

        IEnumerator RunPlanetLookStudy()
        {
            PrepareStudy();
            HarborSceneLooks.SetLightTreatment(HarborLightTreatment.Original);
            Weather(false);
            FrameFarm();

            game.Hud.Open(ScreenPanel.SceneLooks);
            var results = new List<RaycastResult>();
            var pointer = new PointerEventData(EventSystem.current) { button = PointerEventData.InputButton.Left };
            foreach (string look in PlanetLooks)
            {
                yield return null;
                var row = GameObject.Find("画风-" + look)?.GetComponent<Button>();
                Require(row && row.interactable, "Missing selectable look row " + look);
                Canvas.ForceUpdateCanvases();
                var rect = (RectTransform)row.transform;
                pointer.position = RectTransformUtility.WorldToScreenPoint(null, rect.TransformPoint(rect.rect.center));
                EventSystem.current.RaycastAll(pointer, results);
                Require(results.Count > 0 && results[0].gameObject.GetComponentInParent<Button>() == row,
                    "The menu clipped or covered " + look);
                ExecuteEvents.ExecuteHierarchy(results[0].gameObject, pointer, ExecuteEvents.pointerClickHandler);
                Require(HarborSceneLooks.Current.id == look, "The look row selected the wrong profile");
            }
            game.Hud.Close();
            Canvas canvas = GameObject.Find("Harbor HUD").GetComponent<Canvas>();
            canvas.enabled = false;

            var target = RenderTexture.GetTemporary(Screen.width, Screen.height, 24,
                RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            var reader = new Texture2D(target.width, target.height, TextureFormat.RGBA32, false);
            try
            {
                yield return null;
                CapturePlanetLooks("farm", "clear", target, reader);
                var roots = (HarborWorld.Center(4) + HarborWorld.Center(5)) * .5f;
                FrameSubject(roots + new Vector3(-.23f, .69f, -.05f), new Vector3(.72f, .78f, -.82f), 1.90f);
                CapturePlanetLooks("crops", "clear", target, reader);
                FrameFarm();
                Weather(true);
                yield return null;
                CapturePlanetLooks("farm", "rain", target, reader);
            }
            finally
            {
                RenderTexture.ReleaseTemporary(target);
                Destroy(reader);
            }
            File.WriteAllText(Path.Combine(path, "frames.csv"), planetPhotos.ToString());

            var measure = MeasureFrames(PlanetLooks, SelectPlanetLook);
            while (measure.MoveNext()) yield return measure.Current;
        }

        void SelectPlanetLook(string look)
        {
            Require(game.SelectSceneLook(look, false), "Unavailable scene look " + look);
            var profile = HarborSceneLooks.Current;
            float intensity = profile.sunIntensity * (game.World.RainVisible ? .72f : 1f);
            float shadows = profile.shadowStrength * (game.World.RainVisible ? .46f : 1f);
            Require(Mathf.Abs(sun.intensity - intensity) < .0001f && Mathf.Abs(sun.shadowStrength - shadows) < .0001f,
                "Unexpected weather light for " + look);
        }

        void CapturePlanetLooks(string view, string weather, RenderTexture target, Texture2D reader)
        {
            int frame = Time.frameCount;
            var shadows = sun.shadows;
            Require(shadows != LightShadows.None, "The comparison needs the main shadow pass");
            Color32[] original = null;
            foreach (string look in PlanetLooks)
            {
                SelectPlanetLook(look);
                var pixels = ReadFrame(target, reader, view + "-" + weather + "-" + look);
                int tintPixels = CountTintPixels(pixels, target, reader);
                Color32[] unshadowed;
                sun.shadows = LightShadows.None;
                try { unshadowed = ReadFrame(target, reader); }
                finally { sun.shadows = shadows; }

                original ??= pixels;
                int changed = 0, bright = 0, shadowPixels = 0;
                long luma = 0;
                for (int i = 0; i < pixels.Length; i++)
                {
                    var a = pixels[i];
                    var b = original[i];
                    int lightness = Luma(a);
                    luma += lightness;
                    if (ColorChanged(a, b, 8)) changed++;
                    if (a.r >= 250 && a.g >= 250 && a.b >= 250) bright++;
                    if (Luma(unshadowed[i]) - lightness >= 800) shadowPixels++;
                }
                planetPhotos.AppendLine(FormattableString.Invariant(
                    $"{view},{weather},{look},{frame},{sun.intensity:F4},{sun.shadowStrength:F4},{luma/(100.0*pixels.Length):F2},{changed},{bright},{shadowPixels},{tintPixels}"));
            }
            SelectPlanetLook(PlanetLooks[0]);
            Require(Time.frameCount == frame && original.SequenceEqual(ReadFrame(target, reader)),
                "The baseline changed after cycling looks in " + view + " " + weather);
        }

        int CountTintPixels(Color32[] pixels, RenderTexture target, Texture2D reader)
        {
            var property = HarborSceneLooks.DaylightPigmentTint;
            float enabled = Shader.GetGlobalFloat(property);
            if (enabled <= .5f) return 0;
            Shader.SetGlobalFloat(property, 0);
            Color32[] without;
            try { without = ReadFrame(target, reader); }
            finally { Shader.SetGlobalFloat(property, enabled); }
            Require(pixels.SequenceEqual(ReadFrame(target, reader)), "The pigment tint did not restore its original pixels");

            int count = 0;
            for (int i = 0; i < pixels.Length; i++)
                if (ColorChanged(pixels[i], without[i], 2)) count++;
            return count;
        }

        static bool ColorChanged(Color32 a, Color32 b, int minimum) =>
            Mathf.Abs(a.r - b.r) >= minimum || Mathf.Abs(a.g - b.g) >= minimum || Mathf.Abs(a.b - b.b) >= minimum;
    }
}
