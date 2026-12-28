using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Text;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.Rendering.Universal;
using UnityEngine.UI;

namespace SproutHarbor
{
    internal sealed partial class HarborLightStudy
    {
        static readonly EdgeStabilityMode[] EdgeModes = { EdgeStabilityMode.Off, EdgeStabilityMode.Vibe, EdgeStabilityMode.Spec };
        static readonly Vector2[] CoverageOffsets = { new(-.25f,-.25f), new(.25f,-.25f), new(-.25f,.25f), new(.25f,.25f) };
        const int MotionFrames = 6;
        readonly StringBuilder edgeScores = new("view,mode,samples,edge_pixels,flat_pixels,motion_edge_pixels,mean_edge_error,mean_motion_error,mean_flat_delta,changed_rgb4\n");
        readonly float[] linearLight = MakeLinearLight();

        sealed class EdgeScore
        {
            internal readonly float[] previousError;
            internal int changed;
            internal double error, motion, flatDelta;
            internal EdgeScore(int pixels) => previousError = new float[pixels];
        }

        IEnumerator RunEdgeStudy()
        {
            PrepareStudy();
            HarborSceneLooks.SetLightTreatment(HarborLightTreatment.Spec);
            game.World.GroundContact.Select(GroundContactMode.Spec);
            game.World.CharacterLines.Select(CharacterLineMode.Spec);
            game.World.Foreground.Enabled = false;
            var data = eye.GetUniversalAdditionalCameraData();
            game.SetEdgeStability(EdgeStabilityMode.Off);
            bool originalPost = data.renderPostProcessing;
            Weather(false);
            FrameFarm();

            var clicks = new List<RaycastResult>();
            var pointer = new PointerEventData(EventSystem.current) { button = PointerEventData.InputButton.Left };
            game.Hud.Open(ScreenPanel.SceneLooks);
            foreach (var expected in new[] { EdgeStabilityMode.Spec, EdgeStabilityMode.Vibe, EdgeStabilityMode.Off })
            {
                yield return null;
                var row = GameObject.Find("抗锯齿")?.GetComponent<Button>();
                Require(row && row.interactable, "Missing antialiasing control");
                var scroll = row.GetComponentInParent<ScrollRect>();
                if (scroll) scroll.verticalNormalizedPosition = 0;
                Canvas.ForceUpdateCanvases();
                var rect = (RectTransform)row.transform;
                pointer.position = RectTransformUtility.WorldToScreenPoint(null, rect.TransformPoint(rect.rect.center));
                EventSystem.current.RaycastAll(pointer, clicks);
                Require(clicks.Count > 0 && clicks[0].gameObject.GetComponentInParent<Button>() == row,
                    "The antialiasing control is clipped");
                ExecuteEvents.ExecuteHierarchy(clicks[0].gameObject, pointer, ExecuteEvents.pointerClickHandler);
                Require(game.EdgeStability == expected && data.renderPostProcessing == (expected != EdgeStabilityMode.Off || originalPost),
                    "The live camera did not follow the antialiasing selection");
                if (expected != EdgeStabilityMode.Off)
                    Require(data.antialiasing == AntialiasingMode.SubpixelMorphologicalAntiAliasing, "Unexpected study algorithm");
            }

            game.Hud.Open(ScreenPanel.Bag);
            var canvas = GameObject.Find("Harbor HUD").GetComponent<Canvas>();
            Require(canvas.renderMode == RenderMode.ScreenSpaceOverlay, "HUD must be composed after the camera");
            Color32[] overlayOriginal = null;
            var corners = new Vector3[4];
            Canvas.ForceUpdateCanvases();
            var card = GameObject.Find("随身竹篮").GetComponent<RectTransform>();
            card.GetWorldCorners(corners);
            int x0 = (int)Mathf.Lerp(corners[0].x, corners[2].x, .14f);
            int x1 = (int)Mathf.Lerp(corners[0].x, corners[2].x, .83f);
            int y0 = (int)Mathf.Lerp(corners[0].y, corners[2].y, .84f);
            int y1 = (int)Mathf.Lerp(corners[0].y, corners[2].y, .95f);
            Require(x0 >= 0 && y0 >= 0 && x1 < Screen.width && y1 < Screen.height && y1 > y0 && x1 > x0,
                "HUD header check is outside the window");
            foreach (var mode in EdgeModes)
            {
                game.SetEdgeStability(mode);
                yield return new WaitForEndOfFrame();
                var overlay = ScreenCapture.CaptureScreenshotAsTexture();
                var pixels = overlay.GetPixels32();
                Destroy(overlay);
                overlayOriginal ??= pixels;
                int drift = 0;
                for (int y = y0; y < y1; y++)
                for (int x = x0; x < x1; x++)
                    if (ColorChanged(pixels[y * Screen.width + x], overlayOriginal[y * Screen.width + x], 2)) drift++;
                Debug.Log($"SPROUT_EDGE_UI mode={mode} compared={(x1 - x0) * (y1 - y0)} changed={drift}");
                Require(drift == 0, "The camera changed the inventory header pixels");
            }

            game.Hud.Close();
            canvas.enabled = false;
            var target = RenderTexture.GetTemporary(Screen.width, Screen.height, 24,
                RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            var reader = new Texture2D(target.width, target.height, TextureFormat.RGBA32, false);
            try
            {
                // Isolate edge coverage from the optional light relief. The live benchmark includes it.
                HarborSceneLooks.SetRelief(false);
                var angle = new Vector3(6.4f, 12.5f, -15f);
                FrameFarm();
                CaptureEdgeView("farm-clear", target, reader);
                FrameSubject(game.World.ChickenYard.ViewCenter, angle, 1.86f);
                CaptureEdgeView("coop-clear", target, reader);
                Weather(true);
                game.SelectSceneLook("wuthering", false);
                game.Warp(new Vector3(3.78f, 0, 1.2f));
                game.Player.rotation = Quaternion.Euler(0, 136, 0);
                FrameSubject(new Vector3(4.48f, .79f, 1.76f), angle, 2.05f);
                yield return null;
                CaptureEdgeView("market-rain", target, reader);

                // Publish a current production-light view of motion-selected edges with both treatments.
                HarborSceneLooks.SetRelief(true);
                game.SelectSceneLook("storybook", false);
                FrameSubject(game.World.ChickenYard.ViewCenter, angle, 1.86f);
                yield return null;
                foreach (var mode in EdgeModes)
                {
                    game.SetEdgeStability(mode);
                    ReadFrame(target, reader, "coop-rain-live-" + mode.ToString().ToLowerInvariant());
                }
            }
            finally
            {
                RenderTexture.ReleaseTemporary(target);
                Destroy(reader);
            }

            File.WriteAllText(Path.Combine(path, "edge-frames.csv"), edgeScores.ToString());
            game.Warp(new Vector3(-1.86f, 0, -.79f));
            FrameFarm();
            var measure = MeasureFrames(EdgeModes, game.SetEdgeStability, blocks: 2, startupFrames: 80);
            while (measure.MoveNext()) yield return measure.Current;
        }

        void CaptureEdgeView(string view, RenderTexture target, Texture2D reader)
        {
            int width = target.width, height = target.height, count = width * height;
            var scores = new EdgeScore[EdgeModes.Length];
            for (int i = 0; i < scores.Length; i++) scores[i] = new EdgeScore(count);
            var reference = new float[count];
            var previousEdges = new bool[count];
            var anchor = eye.transform.position;
            float size = eye.orthographicSize;
            int edgePixels = 0, flatPixels = 0, motionPixels = 0;
            int fixedFrame = Time.frameCount;
            try
            {
                for (int sample = 0; sample < MotionFrames; sample++)
                {
                    eye.orthographicSize = size * (1f + .00030f * sample);
                    float metres = 2f * eye.orthographicSize / height;
                    Vector3 right = eye.transform.right * metres;
                    Vector3 up = eye.transform.up * metres;
                    Vector3 center = anchor + sample * (.23f * right + .11f * up);

                    game.SetEdgeStability(EdgeStabilityMode.Off);
                    Array.Clear(reference, 0, count);
                    foreach (var offset in CoverageOffsets)
                    {
                        eye.transform.position = center + right * offset.x + up * offset.y;
                        var tap = ReadFrame(target, reader);
                        for (int i = 0; i < count; i++) reference[i] += PixelLight(tap[i]) * .25f;
                    }
                    eye.transform.position = center;
                    var frames = new Color32[EdgeModes.Length][];
                    for (int mode = 0; mode < EdgeModes.Length; mode++)
                    {
                        game.SetEdgeStability(EdgeModes[mode]);
                        string name = sample == MotionFrames / 2
                            ? view + "-" + EdgeModes[mode].ToString().ToLowerInvariant() : null;
                        frames[mode] = ReadFrame(target, reader, name);
                    }

                    for (int y = 3; y < height - 3; y++)
                    for (int x = 3; x < width - 3; x++)
                    {
                        int i = y * width + x;
                        var leftRight = Mathf.Abs(reference[i - 1] - reference[i + 1]);
                        var topBottom = Mathf.Abs(reference[i - width] - reference[i + width]);
                        float gradient = Mathf.Max(leftRight, topBottom);
                        bool isEdge = gradient > .043f;
                        bool isFlat = gradient < .005f && Mathf.Abs(reference[i] - reference[i - 1]) < .003f &&
                            Mathf.Abs(reference[i] - reference[i - width]) < .003f;
                        bool compareMotion = sample > 0 && (previousEdges[i] || isEdge);
                        if (isEdge) edgePixels++;
                        if (isFlat) flatPixels++;
                        if (compareMotion) motionPixels++;
                        previousEdges[i] = isEdge;

                        float original = PixelLight(frames[0][i]);
                        for (int mode = 0; mode < scores.Length; mode++)
                        {
                            var score = scores[mode];
                            float light = PixelLight(frames[mode][i]);
                            float error = light - reference[i];
                            if (isEdge) score.error += Mathf.Abs(error);
                            if (isFlat) score.flatDelta += Mathf.Abs(light - original);
                            if (compareMotion) score.motion += Mathf.Abs(error - score.previousError[i]);
                            if (mode != 0 && ColorChanged(frames[0][i], frames[mode][i], 4)) score.changed++;
                            score.previousError[i] = error;
                        }
                    }

                    if (sample == 0)
                    {
                        game.SetEdgeStability(EdgeStabilityMode.Off);
                        var restored = ReadFrame(target, reader);
                        for (int i = 0; i < count; i++)
                            Require(!ColorChanged(restored[i], frames[0][i], 4),
                                "Returning to original camera rendering left visible pixel differences");
                    }
                }
            }
            finally
            {
                eye.orthographicSize = size;
                eye.transform.position = anchor;
            }
            Require(edgePixels > 1000 && motionPixels > 1000 && flatPixels > 1000 && Time.frameCount == fixedFrame,
                "Missing paired edge motion samples");

            for (int mode = 0; mode < scores.Length; mode++)
            {
                var score = scores[mode];
                double error = 255.0 * score.error / edgePixels;
                double motion = 255.0 * score.motion / motionPixels;
                double flat = 255.0 * score.flatDelta / flatPixels;
                Debug.Log(FormattableString.Invariant(
                    $"SPROUT_EDGE_FRAME view={view} mode={EdgeModes[mode]} edge={error:F4} motion={motion:F4} flat={flat:F4} changed4={score.changed}"));
                edgeScores.AppendLine(FormattableString.Invariant(
                    $"{view},{EdgeModes[mode]},{MotionFrames},{edgePixels},{flatPixels},{motionPixels},{error:F4},{motion:F4},{flat:F4},{score.changed}"));
                if (mode != 0)
                {
                    Require(score.changed > 150, "The antialiasing path had no visible effect");
                    Require(flat < .5, "Antialiasing unexpectedly recolored flat surfaces in " + view);
                }
            }
        }

        static float[] MakeLinearLight()
        {
            var values = new float[256];
            for (int i = 0; i < values.Length; i++) values[i] = Mathf.GammaToLinearSpace(i / 255f);
            return values;
        }

        float PixelLight(Color32 p) => .2126f * linearLight[p.r] + .7152f * linearLight[p.g] + .0722f * linearLight[p.b];
    }
}
