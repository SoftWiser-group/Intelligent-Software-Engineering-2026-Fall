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
        readonly StringBuilder aoFrames = new(
            "view,sequence,step,frame,darkened_by_2,mean_darkening_8bit,aligned_ao_pixels,drift_by_1,mean_drift_8bit\n");

        IEnumerator RunAmbientOcclusionStudy()
        {
            PrepareStudy();
            Require(game.HasAmbientOcclusion, "The desktop renderer has no SSAO feature");
            HarborSceneLooks.SetRelief(true);
            HarborSceneLooks.SetLightTreatment(HarborLightTreatment.Spec);
            game.World.GroundContact.Select(GroundContactMode.Spec);
            game.SetEdgeStability(EdgeStabilityMode.Spec);
            game.World.Foreground.Enabled = false;
            game.SelectSceneLook("storybook", false);

            game.Hud.Open(ScreenPanel.SceneLooks);
            game.SetAmbientOcclusion(false);
            var hits = new List<RaycastResult>();
            var pointer = new PointerEventData(EventSystem.current) { button = PointerEventData.InputButton.Left };
            foreach (bool enabled in new[] { true, false })
            {
                yield return null;
                var row = GameObject.Find("环境遮蔽")?.GetComponent<Button>();
                Require(row && row.interactable, "Missing ambient occlusion control");
                var rect = (RectTransform)row.transform;
                RevealLookControl(rect);
                pointer.position = RectTransformUtility.WorldToScreenPoint(null, rect.TransformPoint(rect.rect.center));
                EventSystem.current.RaycastAll(pointer, hits);
                Require(hits.Count > 0 && hits[0].gameObject.GetComponentInParent<Button>() == row,
                    "The ambient occlusion control is clipped");
                ExecuteEvents.ExecuteHierarchy(hits[0].gameObject, pointer, ExecuteEvents.pointerClickHandler);
                Require(game.AmbientOcclusionEnabled == enabled && game.World.GroundContact.Mode == GroundContactMode.Spec,
                    "Ambient occlusion and the painted contact shadows must switch independently");
            }
            game.Hud.Close();
            GameObject.Find("Harbor HUD").GetComponent<Canvas>().enabled = false;

            var target = RenderTexture.GetTemporary(Screen.width, Screen.height, 24,
                RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            var reader = new Texture2D(target.width, target.height, TextureFormat.RGBA32, false);
            var direction = new Vector3(6.4f, 12.5f, -15f);
            try
            {
                Weather(false);
                var views = new[]
                {
                    (Name: "ranch-clear", Center: game.World.ChickenYard.ViewCenter, Size: 1.55f),
                    (Name: "cottage-clear", Center: new Vector3(-5.01f, .91f, 2.39f), Size: 2.16f)
                };
                foreach (var view in views)
                {
                    FrameSubject(view.Center, direction, view.Size);
                    for (int panPixels = 0; panPixels <= 1; panPixels++)
                    {
                        var sequence = SampleAmbientOcclusion(view.Name, target, reader, panPixels);
                        while (sequence.MoveNext()) yield return sequence.Current;
                    }
                }
            }
            finally
            {
                game.SetAmbientOcclusion(false);
                RenderTexture.ReleaseTemporary(target);
                Destroy(reader);
            }

            File.WriteAllText(Path.Combine(path, "ao-frames.csv"), aoFrames.ToString());
            FrameFarm();
            var measure = MeasureFrames(new[] { "Off", "On" }, mode => game.SetAmbientOcclusion(mode == "On"),
                blocks: 3, startupFrames: 65);
            while (measure.MoveNext()) yield return measure.Current;
        }

        IEnumerator SampleAmbientOcclusion(string view, RenderTexture target, Texture2D reader, int panPixels)
        {
            const int frameCount = 8;
            var origin = eye.transform.position;
            var pan = eye.transform.right * (panPixels * 2f * eye.orthographicSize / target.height);
            int width = target.width;
            Color32[] previousBase = null, previousLit = null;
            string sequence = panPixels == 0 ? "idle" : "pan";
            for (int step = 0; step < frameCount; step++)
            {
                yield return null;
                eye.transform.position = origin + pan * step;
                game.SetAmbientOcclusion(false);
                bool save = step == 0 && panPixels == 0;
                var baseline = ReadFrame(target, reader, save ? view + "-off" : null);
                game.SetAmbientOcclusion(true);
                var lit = ReadFrame(target, reader, save ? view + "-on" : null);
                game.SetAmbientOcclusion(false);
                if (save)
                {
                    var restored = ReadFrame(target, reader);
                    for (int i = 0; i < baseline.Length; i++)
                        Require(!ColorChanged(baseline[i], restored[i], 2), "Disabling SSAO left visible changes in the view");
                }

                int darkened = 0, compared = 0, drifted = 0;
                long sumDarkened = 0, sumDrift = 0;
                for (int i = 0; i < baseline.Length; i++)
                {
                    int delta = Luma(baseline[i]) - Luma(lit[i]);
                    if (delta >= 200) darkened++;
                    sumDarkened += Math.Max(0, delta);

                    // The side pan is an integer pixel translation in the orthographic camera.
                    // Compare the AO contribution at matching world points, omitting unstable base pixels.
                    if (previousBase == null || i % width >= width - panPixels) continue;
                    int prior = i + panPixels;
                    int baseLuma = Luma(previousBase[prior]);
                    if (Math.Abs(baseLuma - Luma(baseline[i])) > 100) continue;
                    int previousDelta = baseLuma - Luma(previousLit[prior]);
                    if (Math.Max(Math.Abs(delta), Math.Abs(previousDelta)) < 100) continue;
                    int drift = Math.Abs(delta - previousDelta);
                    compared++;
                    sumDrift += drift;
                    if (drift >= 100) drifted++;
                }

                double meanDarkening = sumDarkened / (100.0 * baseline.Length);
                double meanDrift = compared > 0 ? sumDrift / (100.0 * compared) : 0;
                aoFrames.AppendLine(FormattableString.Invariant(
                    $"{view},{sequence},{step},{Time.frameCount},{darkened},{meanDarkening:F5},{compared},{drifted},{meanDrift:F5}"));
                previousBase = baseline;
                previousLit = lit;
            }
            eye.transform.position = origin;
        }
    }
}
