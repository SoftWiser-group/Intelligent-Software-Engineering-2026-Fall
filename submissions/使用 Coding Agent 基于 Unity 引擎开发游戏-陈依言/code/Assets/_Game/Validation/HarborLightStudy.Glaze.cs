using System;
using System.Collections;
using System.IO;
using System.Text;
using UnityEngine;
using UnityEngine.Rendering.Universal;

namespace SproutHarbor
{
    internal sealed partial class HarborLightStudy
    {
        static readonly GlazeFinishMode[] GlazeModes =
            { GlazeFinishMode.Off, GlazeFinishMode.Vibe, GlazeFinishMode.Spec };
        readonly StringBuilder glazeFrames = new(
            "view,mode,coat_pixels,changed_rgb4,outside_rgb4,lighter_y4,darker_y4,mean_y_delta,peak_y_gain,near_white_added\n");

        IEnumerator RunGlazeStudy()
        {
            PrepareStudy();
            game.SelectSceneLook("storybook", false);
            HarborSceneLooks.SetLightTreatment(HarborLightTreatment.Spec);
            HarborSceneLooks.SetRelief(true);
            game.World.GroundContact.Select(GroundContactMode.Spec);
            game.World.ShelterLight.Select(ShelterLightMode.Spec);
            game.World.Foreground.Enabled = false;
            game.SetWorkshopMaterials(true);
            game.World.SelectServing(null);
            game.World.ShowCookedDish(true);
            game.World.ShowKitchenSteam(false);
            game.Hud.Close();
            GameObject.Find("Harbor HUD").GetComponent<Canvas>().enabled = false;

            var data = eye.GetUniversalAdditionalCameraData();
            bool post = data.renderPostProcessing;
            data.renderPostProcessing = false;
            var target = RenderTexture.GetTemporary(Screen.width, Screen.height, 24,
                RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            var reader = new Texture2D(target.width, target.height, TextureFormat.RGBA32, false);
            var center = game.World.Kitchen + new Vector3(.06f, .91f, -.14f);
            var angle = new Vector3(.64f, .62f, -1.1f);
            try
            {
                Weather(false);
                FrameSubject(center, angle, .74f);
                yield return null;
                CaptureGlaze("kitchen-clear", target, reader);
                FrameSubject(center, new Vector3(-.79f, .67f, -.96f), .73f);
                yield return null;
                CaptureGlaze("kitchen-side", target, reader);
                Weather(true);
                FrameSubject(center, angle, .74f);
                yield return null;
                CaptureGlaze("kitchen-rain", target, reader);
                game.SelectSceneLook("wuthering", false);
                Weather(false);
                FrameSubject(center, angle, .74f);
                yield return null;
                CaptureGlaze("kitchen-coast", target, reader);
            }
            finally
            {
                data.renderPostProcessing = post;
                RenderTexture.ReleaseTemporary(target);
                Destroy(reader);
                game.SetGlazeFinish(GlazeFinishMode.Spec);
            }

            File.WriteAllText(Path.Combine(path, "glaze-frames.csv"), glazeFrames.ToString());
            game.SelectSceneLook("storybook", false);
            game.SetEdgeStability(EdgeStabilityMode.Spec);
            FrameSubject(game.World.Kitchen + new Vector3(.06f, .79f, -.18f), angle, 1.60f);
            var measurement = MeasureFrames(GlazeModes, game.SetGlazeFinish, blocks: 2, startupFrames: 75);
            while (measurement.MoveNext()) yield return measurement.Current;
        }

        void CaptureGlaze(string view, RenderTexture target, Texture2D reader)
        {
            game.SetGlazeFinish(GlazeFinishMode.Off);
            var original = ReadFrame(target, reader, view + "-off");
            var probe = ReadPaintProbe(WorkshopProbe, target, reader, 2);
            var mask = new bool[probe.Length];
            int glazed = 0;
            for (int i = 0; i < probe.Length; i++)
            {
                mask[i] = probe[i].r > 196 && probe[i].g < 24 && probe[i].b < 24;
                if (mask[i]) glazed++;
            }
            Require(glazed > 1500, $"The glazed surfaces did not reach the camera in {view}: {glazed}");

            foreach (var mode in GlazeModes)
            {
                if (mode == GlazeFinishMode.Off) continue;
                game.SetGlazeFinish(mode);
                var pixels = ReadFrame(target, reader, $"{view}-{mode.ToString().ToLowerInvariant()}");
                int changed = 0, outside = 0, lighter = 0, darker = 0, peak = 0, nearWhite = 0;
                long sumDelta = 0;
                for (int i = 0; i < pixels.Length; i++)
                {
                    bool changedColor = ColorChanged(original[i], pixels[i], 4);
                    if (!mask[i])
                    {
                        if (changedColor) outside++;
                        continue;
                    }
                    if (changedColor) changed++;
                    int value = Luma(pixels[i]);
                    int prior = Luma(original[i]);
                    int delta = value - prior;
                    if (delta >= 400) lighter++;
                    if (delta <= -400) darker++;
                    if (value >= 24500 && prior < 24500) nearWhite++;
                    sumDelta += delta;
                    peak = Math.Max(peak, delta);
                }
                Require(outside == 0 && changed > 250,
                    $"Glaze coverage mismatch in {view}/{mode}: {changed} coated, {outside} outside");
                var row = FormattableString.Invariant(
                    $"{view},{mode},{glazed},{changed},{outside},{lighter},{darker},{sumDelta / (100.0 * glazed):F4},{peak / 100.0:F2},{nearWhite}");
                glazeFrames.AppendLine(row);
                Debug.Log("SPROUT_GLAZE_FRAME " + row);
            }

            game.SetGlazeFinish(GlazeFinishMode.Off);
            var restored = ReadFrame(target, reader);
            for (int i = 0; i < original.Length; i++)
                Require(!ColorChanged(restored[i], original[i], 2), "Glaze did not restore the original frame");
        }
    }
}
